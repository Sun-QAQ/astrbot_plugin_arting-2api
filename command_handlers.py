"""命令处理模块，处理各种arting命令"""

import logging

from .config_manager import ConfigManager
from .image_processor import ImageProcessor

logger = logging.getLogger(__name__)


class CommandHandlers:
    """arting-2api命令处理器"""

    def __init__(self, config_manager: ConfigManager, image_processor: ImageProcessor):
        self.config_manager = config_manager
        self.image_processor = image_processor

    # 基础命令处理
    async def handle_check(self, event):
        """处理检查命令"""
        try:
            available, status = await self.image_processor.api_client.check_availability()
            if available:
                api_mode = self.config_manager.get_api_mode()
                api_url = self.config_manager.get_api_url()
                yield event.plain_result(f"✅ arting-2api服务连接正常\nAPI模式: {api_mode}\n服务地址: {api_url}")
            else:
                yield event.plain_result("❌ arting-2api服务无连接，请检查配置和服务状态")
        except Exception as e:
            logger.error(f"❌ 检查可用性错误: {e}")
            yield event.plain_result("❌ 检查可用性错误，请检查日志")

    async def handle_gen(self, event, prompt: str):
        """处理图像生成命令"""
        async for result in self.image_processor.generate_image_with_semaphore(event, prompt):
            yield result

    async def handle_mode(self, event, mode: str):
        """处理API模式切换命令"""
        try:
            valid_modes = ["openai", "chat", "sdwebui"]
            if mode not in valid_modes:
                yield event.plain_result(f"⚠️ 无效的模式，支持的模式: {', '.join(valid_modes)}")
                return

            self.config_manager.update_config("api_mode", mode)
            mode_desc = {
                "openai": "OpenAI图像生成接口",
                "chat": "聊天接口",
                "sdwebui": "SD-WebUI兼容接口"
            }
            yield event.plain_result(f"📢 API模式已切换为: {mode} ({mode_desc.get(mode, mode)})")
        except Exception as e:
            logger.error(f"切换API模式失败: {e}")
            yield event.plain_result("❌ 切换API模式失败，请检查日志")

    async def handle_verbose(self, event):
        """处理详细模式切换命令"""
        try:
            current_verbose = self.config_manager.get_verbose_mode()
            new_verbose = not current_verbose
            self.config_manager.update_config("verbose", new_verbose)
            status = "开启" if new_verbose else "关闭"
            yield event.plain_result(f"📢 详细输出模式已{status}")
        except Exception as e:
            logger.error(f"切换详细输出模式失败: {e}")
            yield event.plain_result("❌ 切换详细模式失败，请检查日志")

    async def handle_llm_mode(self, event):
        """处理LLM模式切换命令"""
        try:
            current_setting = self.config_manager.get_generate_prompt_enabled()
            new_setting = not current_setting
            self.config_manager.update_config("enable_generate_prompt", new_setting)
            status = "开启" if new_setting else "关闭"
            yield event.plain_result(f"📢 提示词生成功能已{status}")
        except Exception as e:
            logger.error(f"切换生成提示词功能失败: {e}")
            yield event.plain_result("❌ 切换生成提示词功能失败，请检查日志")

    async def handle_show_prompt(self, event):
        """处理显示提示词切换命令"""
        try:
            current_setting = self.config_manager.get_show_positive_prompt()
            new_setting = not current_setting
            self.config_manager.update_config("enable_show_positive_prompt", new_setting)
            status = "开启" if new_setting else "关闭"
            yield event.plain_result(f"📢 显示正向提示词功能已{status}")
        except Exception as e:
            logger.error(f"切换显示正向提示词功能失败: {e}")
            yield event.plain_result("❌ 切换显示正向提示词功能失败，请检查日志")

    async def handle_timeout(self, event, time: int):
        """处理超时设置命令"""
        try:
            if time < 60 or time > 600:
                yield event.plain_result("⚠️ 超时时间需设置在 60 到 600 秒范围内")
                return
            self.config_manager.update_config("session_timeout_time", time)
            yield event.plain_result(f"⏲️ 会话超时时间已设置为 {time} 秒")
        except Exception as e:
            logger.error(f"设置会话超时时间失败: {e}")
            yield event.plain_result("❌ 设置会话超时时间失败，请检查日志")

    async def handle_concurrent(self, event, count: int):
        """处理并发任务数设置命令"""
        try:
            if count < 1 or count > 20:
                yield event.plain_result("⚠️ 并发任务数需设置在 1 到 20 范围内")
                return
            self.config_manager.update_config("max_concurrent_tasks", count)
            yield event.plain_result(f"🔢 最大并发任务数已设置为 {count}")
        except Exception as e:
            logger.error(f"设置并发任务数失败: {e}")
            yield event.plain_result("❌ 设置并发任务数失败，请检查日志")

    async def handle_conf(self, event):
        """处理配置显示命令"""
        try:
            config_info = self.config_manager.get_generation_params()
            yield event.plain_result(f"📋 当前配置:\n{config_info}")
        except Exception as e:
            logger.error(f"获取配置信息失败: {e}")
            yield event.plain_result("❌ 获取配置信息失败，请检查日志")

    async def handle_set_positive(self, event, prompt: str):
        """处理设置全局正向提示词命令"""
        try:
            if not prompt.strip():
                yield event.plain_result("⚠️ 正向提示词不能为空")
                return

            self.config_manager.update_config("positive_prompt_global", prompt.strip())
            yield event.plain_result(f"✏️ 全局正向提示词已更新为:\n{prompt}")
        except Exception as e:
            logger.error(f"设置全局正向提示词失败: {e}")
            yield event.plain_result("❌ 设置全局正向提示词失败，请检查日志")

    async def handle_set_negative(self, event, prompt: str):
        """处理设置全局负面提示词命令"""
        try:
            if not prompt.strip():
                yield event.plain_result("⚠️ 负面提示词不能为空")
                return

            self.config_manager.update_config("negative_prompt_global", prompt.strip())
            yield event.plain_result(f"✏️ 全局负面提示词已更新为:\n{prompt}")
        except Exception as e:
            logger.error(f"设置全局负面提示词失败: {e}")
            yield event.plain_result("❌ 设置全局负面提示词失败，请检查日志")

    async def handle_help(self, event):
        """处理帮助命令"""
        help_text = """
🎨 arting-2api 插件使用指南

基础命令:
/arting check - 检查服务状态
/arting gen <提示词> - 生成图像
/arting help - 显示此帮助信息

配置命令:
/arting mode <模式> - 切换API模式 (openai/chat/sdwebui)
/arting verbose - 切换详细输出模式
/arting llm_mode - 切换LLM提示词生成功能
/arting show_prompt - 切换显示正向提示词功能
/arting timeout <秒数> - 设置超时时间 (60-600秒)
/arting concurrent <数量> - 设置最大并发任务数 (1-20)
/arting set_positive <提示词> - 设置全局正向提示词
/arting set_negative <提示词> - 设置全局负面提示词
/arting conf - 查看当前配置

API模式说明:
• openai: 使用OpenAI图像生成接口 (推荐)
• chat: 使用聊天接口生成图片
• sdwebui: 使用SD-WebUI兼容接口

注意事项:
• 提示词中的空格请使用"~"代替
• arting-2api为免费服务，请控制请求频率
• 建议并发任务数设置为3-5
        """.strip()

        yield event.plain_result(help_text)