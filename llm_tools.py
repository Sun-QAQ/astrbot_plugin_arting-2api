"""LLM工具模块，提供提示词生成和LLM工具接口"""

import re
import logging

logger = logging.getLogger(__name__)


class LLMTools:
    """arting-2api LLM工具类"""

    def __init__(self, context, config_manager):
        self.context = context
        self.config_manager = config_manager

    async def generate_prompt(self, user_prompt: str) -> str:
        """使用LLM生成arting-2api提示词"""
        provider = self.context.get_using_provider()
        if not provider:
            logger.warning("没有可用的LLM提供商")
            return user_prompt  # 返回原始提示词

        try:
            prompt_guidelines = self.config_manager.get_prompt_guidelines()
            api_mode = self.config_manager.get_api_mode()

            # 根据API模式调整提示词生成策略
            if api_mode == "openai":
                mode_instruction = "适用于OpenAI DALL-E风格的图像生成"
            elif api_mode == "chat":
                mode_instruction = "适用于AI聊天生成的图像"
            else:  # sdwebui
                mode_instruction = "适用于Stable Diffusion WebUI"

            prompt_generate_text = (
                "请根据以下描述生成用于AI图像生成的英文提示词，"
                f"{mode_instruction}，"
                "请返回一条逗号分隔的英文prompt字符串，"
                "其中应包含主体、风格、光照、色彩、构图等方面的描述，"
                "提示词应该详细但简洁，避免冗余，"
                "若描述中未说明风格，则风格尽量偏动漫或高质量艺术风格，"
                "避免解释性文本，不需要'prompt:'等内容，不需要双引号包裹，"
                "直接返回prompt，不要加任何额外说明。"
                f"\n附加限制：{prompt_guidelines}\n"
                "用户描述："
            )

            response = await provider.text_chat(f"{prompt_generate_text} {user_prompt}", session_id=None)
            if response and response.completion_text:
                # 清理可能的格式字符
                generated_prompt = re.sub(r"🀄[\s\S]*🀄", "", response.completion_text).strip()
                generated_prompt = re.sub(r"```.*?```", "", generated_prompt, flags=re.DOTALL).strip()
                generated_prompt = generated_prompt.strip('"\'')

                if generated_prompt:
                    logger.debug(f"LLM generated prompt: {generated_prompt}")
                    return generated_prompt

        except Exception as e:
            logger.error(f"生成提示词失败: {e}")

        # 失败时返回原始提示词
        return user_prompt

    async def llm_tool_generate_image(self, event, prompt: str):
        """LLM工具：根据提示词生成图像"""
        # 这个方法将在主类中被调用，所以需要实际的图像处理器实例
        # 暂时pass，将在主类中注入实际的方法
        pass

    def get_prompt_generation_status(self) -> bool:
        """获取提示词生成功能状态"""
        return self.config_manager.get_generate_prompt_enabled() and self.context.get_using_provider() is not None