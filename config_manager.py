"""配置管理模块"""

import os


class ConfigManager:
    """arting-2api配置管理器"""

    def __init__(self, config):
        self.config = config

    def validate_config(self):
        """配置验证"""
        self.config["api_url"] = self.config["api_url"].strip()
        if not self.config["api_url"].startswith(("http://", "https://")):
            raise ValueError("API地址必须以http://或https://开头")

        if self.config["api_url"].endswith("/"):
            self.config["api_url"] = self.config["api_url"].rstrip("/")
            self.config.save_config()

        # 验证API模式
        valid_modes = ["openai", "chat", "sdwebui"]
        if self.config.get("api_mode") not in valid_modes:
            raise ValueError(f"API模式必须是: {', '.join(valid_modes)}")

    def get_generation_params(self) -> str:
        """获取当前图像生成的参数"""
        positive_prompt_global = self.config.get("positive_prompt_global", "")
        negative_prompt_global = self.config.get("negative_prompt_global", "")

        params = self.config.get("default_params", {})
        width = params.get("width", 1024)
        height = params.get("height", 1024)
        steps = params.get("steps", 25)
        cfg_scale = params.get("cfg_scale", 7.0)
        batch_size = params.get("batch_size", 1)

        api_mode = self.config.get("api_mode", "openai")
        api_url = self.config.get("api_url", "未设置")

        return (
            f"- API服务地址: {api_url}\n"
            f"- API调用模式: {api_mode}\n"
            f"- 全局正面提示词: {positive_prompt_global}\n"
            f"- 全局负面提示词: {negative_prompt_global}\n"
            f"- 图片尺寸: {width}x{height}\n"
            f"- 步数: {steps}\n"
            f"- CFG比例: {cfg_scale}\n"
            f"- 批数量: {batch_size}"
        )

    def get_session_timeout(self):
        """获取会话超时时间"""
        return self.config.get("session_timeout_time", 300)

    def get_api_url(self):
        """获取API URL"""
        return self.config["api_url"]

    def get_api_key(self):
        """获取API密钥"""
        return self.config.get("api_key", "1")

    def get_api_mode(self):
        """获取API调用模式"""
        return self.config.get("api_mode", "openai")

    def get_verbose_mode(self):
        """获取详细输出模式"""
        return self.config.get("verbose", True)

    def get_show_positive_prompt(self):
        """获取显示正向提示词状态"""
        return self.config.get("enable_show_positive_prompt", False)

    def get_generate_prompt_enabled(self):
        """获取生成提示词功能状态"""
        return self.config.get("enable_generate_prompt", False)

    def get_positive_prompt_global(self):
        """获取全局正面提示词"""
        return self.config.get("positive_prompt_global", "")

    def get_negative_prompt_global(self):
        """获取全局负面提示词"""
        return self.config.get("negative_prompt_global", "")

    def get_default_params(self):
        """获取默认参数"""
        return self.config["default_params"]

    def get_prompt_guidelines(self):
        """获取提示词指导原则"""
        return self.config.get("prompt_guidelines", "")

    def get_replace_space_char(self):
        """获取空格替换字符"""
        return self.config.get("replace_space", "~")

    def get_max_concurrent_tasks(self):
        """获取最大并发任务数"""
        return self.config.get("max_concurrent_tasks", 5)

    def update_config(self, key: str, value):
        """更新配置并保存"""
        self.config[key] = value
        self.config.save_config()

    def update_default_param(self, param: str, value):
        """更新默认参数并保存"""
        self.config["default_params"][param] = value
        self.config.save_config()