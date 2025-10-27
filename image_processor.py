"""图像处理模块，负责通过arting-2api生成图像相关功能"""

import asyncio
import base64
import logging
import io
import tempfile
import os
from typing import Optional

from .api_client import ArtingApiClient
from .config_manager import ConfigManager

logger = logging.getLogger(__name__)


class ImageProcessor:
    """arting-2api图像处理器"""

    def __init__(self, api_client: ArtingApiClient, config_manager: ConfigManager):
        self.api_client = api_client
        self.config_manager = config_manager
        self.active_tasks = 0
        self.max_concurrent_tasks = config_manager.get_max_concurrent_tasks()
        self.task_semaphore = asyncio.Semaphore(self.max_concurrent_tasks)

        # 临时目录
        self.temp_dir = tempfile.gettempdir()
        os.makedirs(self.temp_dir, exist_ok=True)

    def set_max_concurrent_tasks(self, max_tasks: int):
        """设置最大并发任务数"""
        self.max_concurrent_tasks = max_tasks
        self.task_semaphore = asyncio.Semaphore(max_tasks)

    async def generate_image_with_semaphore(self, event, prompt: str):
        """使用信号量控制并发的图像生成"""
        async with self.task_semaphore:
            self.active_tasks += 1
            try:
                async for result in self._generate_image(event, prompt):
                    yield result
            finally:
                self.active_tasks -= 1

    async def _generate_image(self, event, prompt: str):
        """核心图像生成逻辑"""
        try:
            # 检查服务可用性
            available, status = await self.api_client.check_availability()
            if not available:
                yield event.plain_result("⚠️ arting-2api服务无连接，目前无法生成图片！")
                return

            verbose = self.config_manager.get_verbose_mode()
            if verbose:
                yield event.plain_result("🎨 正在通过arting-2api生成图像，这可能需要一段时间...")

            # 处理提示词
            final_prompt = await self._process_prompt(prompt)

            # 输出正向提示词（如果启用）
            if self.config_manager.get_show_positive_prompt():
                yield event.plain_result(f"✏️ 正向提示词：{final_prompt}")

            if verbose:
                yield event.plain_result("🚀 开始调用arting-2api生成图像...")

            # 生成图像
            response = await self.api_client.generate_text_to_image(final_prompt)

            # 解析响应获取图像URL
            api_mode = self.config_manager.get_api_mode()
            image_urls = self.api_client.parse_generation_response(response, api_mode)

            if not image_urls:
                raise ValueError("API返回数据异常：生成图像失败")

            if verbose:
                yield event.plain_result(f"📸 成功生成 {len(image_urls)} 张图像")

            # 处理图像结果
            async for result in self._process_generated_images(event, image_urls, verbose):
                yield result

            if verbose:
                yield event.plain_result("✅ 图像处理完成")

        except ValueError as e:
            logger.error(f"API返回数据异常: {e}")
            yield event.plain_result("❌ 图像生成失败: API返回数据异常")

        except ConnectionError as e:
            logger.error(f"网络连接失败: {e}")
            yield event.plain_result("⚠️ 生成失败! 请检查网络连接和arting-2api服务是否运行正常")

        except TimeoutError as e:
            logger.error(f"请求超时: {e}")
            yield event.plain_result("⚠️ 请求超时，arting-2api处理可能需要更长时间，请稍后再试")

        except Exception as e:
            logger.error(f"生成图像时发生其他错误: {e}")
            yield event.plain_result("❌ 图像生成失败: 发生其他错误，请检查日志")

    async def _process_prompt(self, prompt: str) -> str:
        """处理提示词，包括生成和格式化"""
        if self.config_manager.get_generate_prompt_enabled():
            generated_prompt = await self._generate_prompt_with_llm(prompt)
            logger.debug(f"LLM generated prompt: {generated_prompt}")

            # 添加全局正面提示词
            positive_prompt = self._combine_with_global_positive_prompt(generated_prompt)
            return positive_prompt
        else:
            # 使用用户提供的提示词
            user_prompt = self._trans_prompt(prompt)
            positive_prompt = self._combine_with_global_positive_prompt(user_prompt)
            return positive_prompt

    def _trans_prompt(self, prompt: str) -> str:
        """将提示词中的空格替换字符替换为空格"""
        replace_space = self.config_manager.get_replace_space_char()
        return prompt.replace(replace_space, " ")

    def _combine_with_global_positive_prompt(self, prompt: str) -> str:
        """将提示词与全局正面提示词组合"""
        global_positive = self.config_manager.get_positive_prompt_global()

        if not global_positive.strip():
            return prompt

        # 对于arting-2api，我们建议将全局提示词放在前面
        if not prompt.startswith(global_positive):
            if global_positive.endswith(','):
                return f"{global_positive} {prompt}"
            else:
                return f"{global_positive}, {prompt}"
        else:
            return prompt

    async def _generate_prompt_with_llm(self, prompt: str) -> str:
        """使用LLM生成提示词"""
        # 这个方法将在主类中被LLM工具的实际方法替换
        return ""

    async def _process_generated_images(self, event, image_sources: list, verbose: bool):
        """处理生成的图像"""
        api_mode = self.config_manager.get_api_mode()

        if verbose:
            yield event.plain_result("🖼️ 正在处理生成的图像...")

        if len(image_sources) == 1:
            # 单张图像处理
            image = await self._process_single_image(image_sources[0], api_mode)
            yield image
        else:
            # 多张图像处理
            chain = []
            for idx, image_source in enumerate(image_sources):
                if verbose:
                    yield event.plain_result(f"📷 处理第 {idx + 1} 张图像...")
                image = await self._process_single_image(image_source, api_mode)
                chain.append(image)
            yield event.chain_result(chain)

    async def _process_single_image(self, image_source: str, api_mode: str):
        """处理单张图像"""
        try:
            if api_mode == "sdwebui":
                # SD-WebUI模式返回base64数据
                image_bytes = base64.b64decode(image_source)
                return self._create_image_message(image_bytes)
            else:
                # OpenAI和Chat模式返回URL，需要下载
                image_bytes = await self.api_client.download_image(image_source)
                return self._create_image_message(image_bytes)

        except Exception as e:
            logger.error(f"处理图像失败: {e}")
            raise

    def _create_image_message(self, image_bytes: bytes) -> object:
        """创建图像消息"""
        from astrbot.api.platform import Platform
        return Platform.image(image_bytes)

    async def _save_image_temp(self, image_bytes: bytes, filename: Optional[str] = None) -> str:
        """保存图像到临时文件"""
        if not filename:
            import uuid
            filename = f"arting_{uuid.uuid4().hex[:8]}.jpg"

        temp_path = os.path.join(self.temp_dir, filename)
        with open(temp_path, 'wb') as f:
            f.write(image_bytes)

        return temp_path

    def get_active_tasks_count(self) -> int:
        """获取当前活跃任务数"""
        return self.active_tasks

    def get_max_concurrent_tasks(self) -> int:
        """获取最大并发任务数"""
        return self.max_concurrent_tasks