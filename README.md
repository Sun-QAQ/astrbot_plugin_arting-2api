# astrbot_plugin_arting-2api

通过arting-2api调用Arting.ai进行图片生成的AstrBot插件。

## 功能特点

- 🎨 支持通过arting-2api调用Arting.ai生成高质量图像
- 🔄 支持多种API模式：OpenAI图像接口、聊天接口、SD-WebUI兼容接口
- 🤖 集成LLM智能提示词生成功能
- ⚙️ 丰富的配置选项，支持全局提示词、参数调节等
- 📊 实时状态监控和详细的错误处理
- 🚀 异步处理，支持并发控制
- 📱 支持多种聊天平台

## 安装要求

- Python 3.8+
- AstrBot框架
- arting-2api服务（需要单独部署）
- 可选：LLM提供商（用于智能提示词生成）

## 快速开始

### 1. 部署arting-2api服务

首先需要部署arting-2api服务，参考官方文档：

```bash
git clone https://github.com/KoishiChat/Arting-2api.git
cd Arting-2api
# 配置.env文件
docker-compose up -d
```

### 2. 安装插件

将插件目录放入AstrBot的plugins目录中。

### 3. 配置插件

在AstrBot配置中添加插件配置：

```json
{
  "api_url": "http://127.0.0.1:8090",
  "api_key": "1",
  "api_mode": "openai",
  "verbose": true,
  "session_timeout_time": 300,
  "max_concurrent_tasks": 5,
  "enable_generate_prompt": true,
  "positive_prompt_global": "masterpiece, best quality",
  "negative_prompt_global": "low quality, worst quality",
  "default_params": {
    "width": 1024,
    "height": 1024,
    "steps": 25,
    "cfg_scale": 7.0,
    "batch_size": 1
  }
}
```

## 使用方法

### 基础命令

```
/arting check                    # 检查服务状态
/arting gen <提示词>             # 生成图像
/arting img <提示词>             # 生成图像（别名）
/arting status                   # 显示详细状态
/arting help                     # 显示帮助信息
```

### 配置命令

```
/arting mode <模式>              # 切换API模式 (openai/chat/sdwebui)
/arting verbose                  # 切换详细输出模式
/arting llm_mode                 # 切换LLM提示词生成功能
/arting show_prompt              # 切换显示正向提示词功能
/arting timeout <秒数>           # 设置超时时间
/arting concurrent <数量>        # 设置最大并发任务数
/arting set_positive <提示词>    # 设置全局正向提示词
/arting set_negative <提示词>    # 设置全局负面提示词
/arting conf                     # 查看当前配置
```

### 提示词格式

- 使用`~`代替空格，例如：`一只~可爱~的小~猫`

## API模式说明

### OpenAI模式 (推荐)
- 使用OpenAI DALL-E兼容的图像生成接口
- 支持标准的图像生成参数
- 最稳定和兼容的模式

### 聊天模式
- 通过聊天接口生成图像
- 返回Markdown格式的图像链接
- 适合对话式应用

### SD-WebUI模式
- 兼容Stable Diffusion WebUI的API格式
- 返回base64编码的图像数据
- 支持更多SD特有的参数

## 配置参数详解

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| api_url | string | http://127.0.0.1:8090 | arting-2api服务地址 |
| api_key | string | "1" | API密钥 |
| api_mode | string | "openai" | API调用模式 |
| verbose | bool | true | 是否显示详细输出 |
| session_timeout_time | int | 300 | 会话超时时间（秒） |
| max_concurrent_tasks | int | 5 | 最大并发任务数 |
| enable_generate_prompt | bool | true | 启用LLM提示词生成 |
| positive_prompt_global | string | "" | 全局正向提示词 |
| negative_prompt_global | string | "" | 全局负面提示词 |

## 注意事项

1. **服务依赖**：需要先部署并运行arting-2api服务
2. **网络连接**：确保AstrBot可以访问arting-2api服务地址
3. **并发控制**：arting-2api是免费服务，建议控制并发请求频率
4. **超时设置**：arting-2api处理可能需要较长时间，建议设置足够的超时时间
5. **提示词格式**：注意使用`~`代替空格的特殊格式要求

## 故障排除

### 常见问题

1. **连接失败**
   - 检查arting-2api服务是否正常运行
   - 确认API地址配置正确
   - 检查网络连接和防火墙设置

2. **生成超时**
   - 增加session_timeout_time设置
   - 检查arting-2api服务性能
   - 减少并发任务数量

3. **提示词问题**
   - 确认使用`~`代替空格
   - 检查全局提示词设置
   - 启用LLM提示词生成功能

### 日志查看

插件会记录详细的错误日志，可以通过AstrBot的日志系统查看：

```bash
# 查看插件日志
tail -f logs/astrbot.log | grep arting
```

## 开发和贡献

欢迎提交Issue和Pull Request来改进这个插件。

### 项目结构

```
astrbot_plugin_arting-2api/
├── __init__.py              # 包初始化
├── main.py                  # 主插件文件
├── config_manager.py        # 配置管理
├── api_client.py            # API客户端
├── image_processor.py       # 图像处理
├── command_handlers.py      # 命令处理
├── llm_tools.py            # LLM工具
├── _conf_schema.json       # 配置架构
├── metadata.yaml           # 插件元数据
├── requirements.txt        # 依赖列表
└── README.md              # 说明文档
```

## 许可证

本项目采用MIT许可证。

## 致谢

- [arting-2api](https://github.com/KoishiChat/Arting-2api) - 提供Arting.ai API适配
- [astrbot_plugin_SDGen_SunQAQ](https://github.com/Sun-QAQ/astrbot_plugin_SDGen_SunQAQ) - 提供插件架构参考