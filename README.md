# 语镜 · QQ 人物画像工作台

语镜是一款面向 QQ 聊天记录的行为分析与 AI 人物画像生成工具。系统通过 NapCat Framework 和 qq-chat-exporter 导出聊天数据，再使用 Python 完成文本清洗、统计分析和大语言模型画像生成，最后提供 PyQt5 图形界面用于查看画像、模拟聊天和测试回复风格。

项目目标不是简单总结聊天内容，而是把真实对话中的语言习惯、兴趣偏好、互动节奏和表达风格转化为可复用的人物画像，服务于数字分身、AI 角色扮演、社交行为复盘和智能回复辅助等场景。

## 核心功能

- QQ 服务连接：自动连接或启动本地 NapCat / qq-chat-exporter 服务。
- 聊天记录导出：支持导出好友私聊记录和群聊记录。
- 群成员分析：群聊场景下可选择具体成员生成画像。
- 行为统计分析：统计消息长度、活跃时间段、关键词、表情使用和回复节奏。
- AI 人物画像：结合统计指标与 LLM 生成结构化人物画像。
- 画像管理：生成的人设文件保存在 `role/` 目录，可在首页继续使用或删除。
- 模拟聊天：读取已保存画像，模拟目标人物的回复风格。
- 快捷回复：支持读取剪贴板消息、生成回复并写回剪贴板。

## 技术路线

```text
QQ 登录
  ↓
NapCat Framework / qq-chat-exporter
  ↓
导出 JSON 聊天记录
  ↓
Python 文本清洗与统计分析
  ↓
Ollama 本地模型或 DeepSeek API
  ↓
人物画像生成与模拟回复
  ↓
PyQt5 GUI 展示与交互
```

## 项目结构

```text
.
├── 语镜GUI/                    # PyQt5 图形界面
│   ├── main.py                 # GUI 主入口
│   ├── threads.py              # 后台连接、导出、分析、聊天线程
│   ├── pages/                  # 首页、连接、选择、分析、结果、聊天页面
│   └── widgets/                # 步骤导航、统计卡片等组件
├── qq_exporter.py              # NapCat / qq-chat-exporter 控制与导出封装
├── persona_analyzer.py         # 聊天数据加载、清洗、统计与画像生成
├── llm_client.py               # LLM 调用封装，支持 Ollama / DeepSeek
├── ollama回复.py                # 命令行模拟回复工具
├── run.py                      # 命令行一键分析入口
├── role/                       # 已生成的人物画像文件
├── resources/                  # GUI 资源文件
└── NapCat-Framework-QCE-v*/    # NapCat Framework 与 qq-chat-exporter 插件
```

## 环境要求

- Windows 10 / Windows 11
- Python 3.10+
- 已解压的 `NapCat-Framework-QCE-v*` 目录，目录内需要存在 `napiLoader.bat`
- 可选其一的大语言模型后端：
  - Ollama 本地模型，例如 `llama3.2:3b`
  - DeepSeek API，需配置 `DEEPSEEK_API_KEY`

Python 依赖：

```bash
pip install PyQt5 requests jieba emoji ollama openai
```

如果使用 Ollama，需要先安装 Ollama 并拉取模型：

```bash
ollama pull llama3.2:3b
```

如果使用 DeepSeek，需要设置环境变量：

```powershell
$env:DEEPSEEK_API_KEY="你的 API Key"
```

也可以在 GUI 首页输入 DeepSeek API Key。

## 启动方式

推荐使用 GUI：

```bash
python -m 语镜GUI.main
```

也可以使用命令行交互流程：

```bash
python run.py
```

命令行模拟回复：

```bash
python ollama回复.py
python ollama回复.py 人设名称
python ollama回复.py 人设名称 "对方发来的消息"
python ollama回复.py 人设名称 --clipboard
```

## 使用流程

1. 启动 GUI：运行 `python -m 语镜GUI.main`。
2. 连接 QQ 服务：如果本地服务未运行，程序会尝试自动启动 NapCat。
3. 登录 QQ：首次启动时可能需要手机扫码或手动登录。
4. 选择分析对象：可选择好友私聊，也可选择群聊中的具体成员。
5. 导出与分析：系统导出 JSON 聊天记录，并进行统计分析。
6. 生成画像：调用 LLM 生成人物画像，并保存到 `role/` 目录。
7. 模拟聊天：使用已保存画像测试回复风格，也可复制到剪贴板辅助回复。

## 输出文件

- `friend_*.json`：导出的好友聊天记录。
- `group_*.json`：导出的群聊聊天记录。
- `role/人设_*.txt`：生成的人物画像文件。

## 常见问题

### 连接不上 QQ 服务

请确认：

- `NapCat-Framework-QCE-v*` 已经解压，不是只保留 `.zip` 压缩包。
- 目录中存在 `napiLoader.bat`。
- QQ 已成功登录。
- 本地 `http://localhost:40653` 服务没有被防火墙拦截。

### 提示 QQ 未登录

NapCat 已启动但 QQ 还没有完成登录。请在弹出的 QQ 窗口中扫码或手动登录，然后重新连接。

### 导出的 JSON 没有消息

可能是该会话没有本地历史记录，或者 QQ 没有同步历史消息。可以先在 QQ 中打开该会话并加载历史记录，再重新导出。

### LLM 请求失败

如果使用 Ollama，请确认 Ollama 服务已启动且模型已拉取。如果使用 DeepSeek，请确认 `DEEPSEEK_API_KEY` 正确配置。

## 隐私说明

本项目会处理真实聊天记录，请只分析自己有权处理的数据。提交演示或源码前，建议删除以下敏感内容：

- 真实聊天记录 JSON
- API Key 和环境变量
- QQ 账号、联系人、群号等个人信息
- 生成的人设文件中不希望公开的隐私内容

## 适用场景

- 数字分身与虚拟角色构建
- AI 角色扮演与语气迁移
- 社交行为分析与自我复盘
- 智能回复辅助
- 聊天数据可视化与人物画像研究

## 后续优化方向

- 支持微信、Telegram 等更多聊天平台。
- 引入情感分析和关系网络图谱。
- 增加更丰富的可视化报告。
- 支持多画像对比和画像版本管理。
- 增强本地隐私保护与数据脱敏能力。
