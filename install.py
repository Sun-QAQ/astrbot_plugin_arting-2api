#!/usr/bin/env python3
"""
arting-2api插件安装脚本
"""

import os
import sys
import json
import shutil
from pathlib import Path

def main():
    """主安装函数"""
    print("🎨 astrbot_plugin_arting-2api 安装程序")
    print("=" * 50)

    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ 错误：需要Python 3.8或更高版本")
        sys.exit(1)

    print(f"✅ Python版本检查通过: {sys.version}")

    # 安装依赖
    print("\n📦 安装依赖包...")
    try:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ 依赖安装完成")
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        sys.exit(1)

    # 创建示例配置文件
    print("\n⚙️ 创建配置示例...")
    config_example = {
        "api_url": "http://127.0.0.1:8090",
        "api_key": "1",
        "api_mode": "openai",
        "verbose": True,
        "session_timeout_time": 300,
        "max_concurrent_tasks": 5,
        "enable_generate_prompt": True,
        "enable_show_positive_prompt": False,
        "positive_prompt_global": "masterpiece, best quality",
        "negative_prompt_global": "low quality, worst quality, blurry, watermark",
        "default_params": {
            "width": 1024,
            "height": 1024,
            "steps": 25,
            "cfg_scale": 7.0,
            "batch_size": 1
        },
        "prompt_guidelines": "生成安全、合适的图像内容，避免不当描述",
        "replace_space": "~"
    }

    try:
        with open("config_example.json", "w", encoding="utf-8") as f:
            json.dump(config_example, f, indent=2, ensure_ascii=False)
        print("✅ 配置示例已创建: config_example.json")
    except Exception as e:
        print(f"⚠️ 创建配置示例失败: {e}")

    # 显示安装后说明
    print("\n📋 安装完成！")
    print("=" * 50)
    print("🚀 使用步骤：")
    print("1. 确保arting-2api服务已启动")
    print("2. 将插件目录放入AstrBot的plugins文件夹")
    print("3. 参考config_example.json配置插件")
    print("4. 重启AstrBot")
    print()
    print("📖 更多信息请查看README.md")
    print("💡 提示：使用 /arting help 查看完整命令列表")

if __name__ == "__main__":
    main()