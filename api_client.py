"""API客户端模块，负责与arting-2api通信"""

import asyncio
import base64
import logging
from typing import Dict, Any, List, Optional

import aiohttp
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ArtingApiClient:
    """arting-2api API客户端"""

    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.session = None
        self._lock = asyncio.Lock()

    async def ensure_session(self):
        """确保会话连接"""
        async with self._lock:
            if self.session is None or self.session.closed:
                timeout = self.config_manager.get_session_timeout()
                self.session = aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=timeout)
                )

    async def close_session(self):
        """关闭会话"""
        if self.session and not self.session.closed:
            await self.session.close()

    async def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        api_key = self.config_manager.get_api_key()
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "astrbot_plugin_arting-2api/1.0.0"
        }
        if api_key and api_key != "1":
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    async def _call_api(self, endpoint: str, payload: dict) -> dict:
        """通用API调用函数"""
        await self.ensure_session()
        try:
            url = f"{self.config_manager.get_api_url()}{endpoint}"
            headers = await self._get_headers()

            async with self.session.post(url, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    raise ConnectionError(f"API错误 ({resp.status}): {error_text}")
                return await resp.json()
        except aiohttp.ClientError as e:
            raise ConnectionError(f"连接失败: {str(e)}")

    async def check_availability(self) -> tuple[bool, int]:
        """检查服务可用性"""
        try:
            await self.ensure_session()
            # 使用不同模式的端点检查服务可用性
            api_mode = self.config_manager.get_api_mode()

            if api_mode == "openai":
                url = f"{self.config_manager.get_api_url()}/v1/images/generations"
            elif api_mode == "chat":
                url = f"{self.config_manager.get_api_url()}/v1/chat/completions"
            else:  # sdwebui
                url = f"{self.config_manager.get_api_url()}/sdapi/v1/txt2img"

            # 使用HEAD请求检查服务可用性，如果失败则尝试GET
            try:
                async with self.session.head(url) as resp:
                    if resp.status in [200, 404, 405]:  # 404/405说明服务存在但端点可能不支持HEAD
                        return True, 0
                    else:
                        logger.debug(f"⚠️ arting-2api服务返回异常状态码: {resp.status}")
                        return False, resp.status
            except:
                # HEAD失败，尝试GET
                async with self.session.get(url) as resp:
                    if resp.status in [200, 404, 405]:
                        return True, 0
                    else:
                        return False, resp.status

        except Exception as e:
            logger.debug(f"❌ 测试连接arting-2api失败，报错：{e}")
            return False, 0

    async def generate_image_openai(self, prompt: str, n: int = 1, size: str = "1024x1024") -> dict:
        """使用OpenAI兼容接口生成图像"""
        payload = {
            "prompt": prompt,
            "n": n,
            "size": size,
            "response_format": "url"
        }
        return await self._call_api("/v1/images/generations", payload)

    async def generate_image_chat(self, prompt: str) -> dict:
        """使用聊天接口生成图像"""
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {
                    "role": "user",
                    "content": f"请生成以下描述的图像: {prompt}"
                }
            ]
        }
        return await self._call_api("/v1/chat/completions", payload)

    async def generate_image_sdwebui(self, prompt: str, negative_prompt: str = "",
                                   width: int = 1024, height: int = 1024,
                                   steps: int = 25, cfg_scale: float = 7.0,
                                   batch_size: int = 1) -> dict:
        """使用SD-WebUI兼容接口生成图像"""
        payload = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": width,
            "height": height,
            "steps": steps,
            "cfg_scale": cfg_scale,
            "batch_size": batch_size
        }
        return await self._call_api("/sdapi/v1/txt2img", payload)

    async def generate_text_to_image(self, prompt: str) -> dict:
        """统一的文本到图像生成接口"""
        api_mode = self.config_manager.get_api_mode()
        params = self.config_manager.get_default_params()

        # 添加全局提示词
        positive_global = self.config_manager.get_positive_prompt_global()
        negative_global = self.config_manager.get_negative_prompt_global()

        if positive_global and not prompt.startswith(positive_global):
            final_prompt = f"{positive_global}, {prompt}"
        else:
            final_prompt = prompt

        try:
            if api_mode == "openai":
                width = params.get("width", 1024)
                height = params.get("height", 1024)
                size = f"{width}x{height}"
                batch_size = params.get("batch_size", 1)
                return await self.generate_image_openai(final_prompt, batch_size, size)

            elif api_mode == "chat":
                return await self.generate_image_chat(final_prompt)

            else:  # sdwebui
                return await self.generate_image_sdwebui(
                    final_prompt,
                    negative_global,
                    params.get("width", 1024),
                    params.get("height", 1024),
                    params.get("steps", 25),
                    params.get("cfg_scale", 7.0),
                    params.get("batch_size", 1)
                )
        except Exception as e:
            logger.error(f"生成图像失败: {e}")
            raise

    def parse_generation_response(self, response: dict, api_mode: str) -> List[str]:
        """解析生成响应，返回图片URL列表"""
        try:
            if api_mode == "openai":
                # OpenAI格式: {"data": [{"url": "..."}]}
                return [item["url"] for item in response.get("data", [])]

            elif api_mode == "chat":
                # 聊天格式: {"choices": [{"message": {"content": "![image](url)"}}]}
                content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
                # 从markdown格式中提取URL
                import re
                urls = re.findall(r'!\[.*?\]\((.*?)\)', content)
                return urls

            else:  # sdwebui
                # SD-WebUI格式: {"images": ["base64_data"]}
                images_b64 = response.get("images", [])
                # 如果是base64数据，需要转换为文件或URL
                # 这里返回base64数据，由调用方处理
                return images_b64

        except Exception as e:
            logger.error(f"解析响应失败: {e}")
            return []

    async def download_image(self, image_url: str) -> bytes:
        """下载图片数据"""
        await self.ensure_session()
        try:
            async with self.session.get(image_url) as resp:
                if resp.status == 200:
                    return await resp.read()
                else:
                    raise ConnectionError(f"下载图片失败 (状态码: {resp.status})")
        except Exception as e:
            logger.error(f"下载图片异常: {e}")
            raise