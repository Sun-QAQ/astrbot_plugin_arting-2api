import os
import logging
import asyncio

from astrbot.api.all import *

from .config_manager import ConfigManager
from .api_client import ArtingApiClient
from .image_processor import ImageProcessor
from .command_handlers import CommandHandlers
from .llm_tools import LLMTools

logger = logging.getLogger(__name__)
TEMP_PATH = os.path.abspath("data/temp")


@register("Arting2API", "Claude Code", "arting-2api图像生成器", "1.0.0")
class Arting2ApiGenerator(Star):
    """arting-2api图像生成插件主类"""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        os.makedirs(TEMP_PATH, exist_ok=True)

        # 初始化各个模块
        self.config_manager = ConfigManager(config)
        self.api_client = ArtingApiClient(self.config_manager)
        self.image_processor = ImageProcessor(self.api_client, self.config_manager)
        self.command_handlers = CommandHandlers(self.config_manager, self.image_processor)
        self.llm_tools = LLMTools(context, self.config_manager)

        # 设置最大并发任务数
        max_tasks = config.get("max_concurrent_tasks", 5)
        self.image_processor.set_max_concurrent_tasks(max_tasks)

        # 配置验证
        try:
            self.config_manager.validate_config()
        except Exception as e:
            logger.error(f"配置验证失败: {e}")
            # 继续运行，但可能会在后续操作中失败

        # 为图像处理器注入LLM提示词生成功能
        self.image_processor._generate_prompt_with_llm = self.llm_tools.generate_prompt

        # 为LLM工具注入图像生成功能
        self.llm_tools.llm_tool_generate_image = self._llm_tool_generate_image

        logger.info("arting-2api插件初始化完成")

    async def terminate(self):
        """插件终止时清理资源"""
        if self.api_client:
            await self.api_client.close_session()
        logger.info("arting-2api插件已终止")

    # 基础命令组
    @command_group("arting")
    def arting(self):
        pass

    # 基础功能命令
    @arting.command("check")
    async def check(self, event: AstrMessageEvent):
        """服务状态检查"""
        async for result in self.command_handlers.handle_check(event):
            yield result

    @arting.command("gen")
    async def generate_image(self, event: AstrMessageEvent, prompt: str):
        """生成图像指令"""
        async for result in self.command_handlers.handle_gen(event, prompt):
            yield result

    @arting.command("mode")
    async def set_api_mode(self, event: AstrMessageEvent, mode: str):
        """设置API调用模式"""
        async for result in self.command_handlers.handle_mode(event, mode):
            yield result

    @arting.command("verbose")
    async def set_verbose(self, event: AstrMessageEvent):
        """切换详细输出模式"""
        async for result in self.command_handlers.handle_verbose(event):
            yield result

    @arting.command("llm_mode")
    async def set_generate_prompt(self, event: AstrMessageEvent):
        """切换生成提示词功能"""
        async for result in self.command_handlers.handle_llm_mode(event):
            yield result

    @arting.command("show_prompt")
    async def set_show_prompt(self, event: AstrMessageEvent):
        """切换显示正向提示词功能"""
        async for result in self.command_handlers.handle_show_prompt(event):
            yield result

    @arting.command("timeout")
    async def set_timeout(self, event: AstrMessageEvent, time: int):
        """设置会话超时时间"""
        async for result in self.command_handlers.handle_timeout(event, time):
            yield result

    @arting.command("concurrent")
    async def set_concurrent(self, event: AstrMessageEvent, count: int):
        """设置最大并发任务数"""
        async for result in self.command_handlers.handle_concurrent(event, count):
            yield result
        # 同步更新图像处理器的并发数
        self.image_processor.set_max_concurrent_tasks(count)

    @arting.command("conf")
    async def show_conf(self, event: AstrMessageEvent):
        """显示当前配置"""
        async for result in self.command_handlers.handle_conf(event):
            yield result

    @arting.command("set_positive")
    async def set_positive_prompt(self, event: AstrMessageEvent, prompt: str):
        """设置全局正向提示词"""
        async for result in self.command_handlers.handle_set_positive(event, prompt):
            yield result

    @arting.command("set_negative")
    async def set_negative_prompt(self, event: AstrMessageEvent, prompt: str):
        """设置全局负面提示词"""
        async for result in self.command_handlers.handle_set_negative(event, prompt):
            yield result

    @arting.command("help")
    async def show_help(self, event: AstrMessageEvent):
        """显示帮助信息"""
        async for result in self.command_handlers.handle_help(event):
            yield result

    # LLM工具接口
    @llm_tool("generate_image_arting")
    async def _llm_tool_generate_image(self, event: AstrMessageEvent, prompt: str):
        """LLM工具：根据提示词生成图像"""
        try:
            async for result in self.image_processor.generate_image_with_semaphore(event, prompt):
                yield result
        except Exception as e:
            logger.error(f"调用 generate_image_arting 时出错: {e}")
            yield event.plain_result("❌ 图像生成失败，请检查日志")

    # 别名命令，支持更多便捷操作
    @arting.command("img")
    async def generate_image_alias(self, event: AstrMessageEvent, prompt: str):
        """生成图像别名命令"""
        async for result in self.generate_image(event, prompt):
            yield result

    @arting.command("status")
    async def status(self, event: AstrMessageEvent):
        """显示详细状态信息"""
        try:
            # 获取当前活跃任务数和最大并发数
            active_tasks = self.image_processor.get_active_tasks_count()
            max_tasks = self.image_processor.get_max_concurrent_tasks()

            # 检查服务可用性
            available, status_code = await self.api_client.check_availability()

            # 获取配置信息
            api_mode = self.config_manager.get_api_mode()
            api_url = self.config_manager.get_api_url()
            verbose = self.config_manager.get_verbose_mode()
            llm_enabled = self.llm_tools.get_prompt_generation_status()

            status_text = f"""📊 arting-2api插件状态:

🔗 服务状态: {'✅ 正常' if available else '❌ 离线'}
🌐 API地址: {api_url}
🔄 API模式: {api_mode}
📈 任务状态: {active_tasks}/{max_tasks}
📝 详细模式: {'开启' if verbose else '关闭'}
🤖 LLM增强: {'开启' if llm_enabled else '关闭'}

使用 '/arting help' 查看完整命令列表。""".strip()

            yield event.plain_result(status_text)

        except Exception as e:
            logger.error(f"获取状态信息失败: {e}")
            yield event.plain_result("❌ 获取状态信息失败，请检查日志")