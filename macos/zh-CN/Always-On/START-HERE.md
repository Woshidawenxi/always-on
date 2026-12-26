# Always On · macOS 编程 Agent 的任务队列插件

**这是 Mac 安装包。** Windows 请下载 [0.3.0](https://github.com/Woshidawenxi/always-on/releases/download/v0.3.0/always-on-0.3.0.zip)。本包不升级 Windows，也不迁移旧队列。

在 Agent 对话中派单、查看进度和结果。Always On 的本地服务负责队列、浮窗和心跳。

## 安装

1. 选一个 Mac 包。简体中文用 `Always-On-macOS-0.3.0-zh-CN.zip`，英文用 `Always-On-macOS-0.3.0-en.zip`。解压到独立目录，保留现有数据和绑定。
2. 准备 Python 3.11+、pip 和 venv。在解压后的 Always-On 目录运行 `./start.command`。首次安装 Codex 插件可直接运行 `./start.command --codex-plugin`。已有服务时先确认使用原服务，避免重复启动。
3. 其他宿主从 Host-plugins 选择对应文件，按宿主方式安装。WorkBuddy 需要 CodeBuddy CLI。只需登录你使用的工具。
4. 在对话中说「检查 Always On 可用的 CLI」，选定 Agent，再明确派单。新队列默认暂停，开启后依次处理就绪任务。保留服务运行，模型调用可能消耗额度。

## 六种接入

Codex、Claude Code、WorkBuddy / CodeBuddy、Antigravity、Kimi Code、DeepSeek Harness。六条命令调用路径均经过模拟测试。各服务的真实运行取决于登录、权限和额度。

## 本地心跳和通知

启动时检查一次，服务运行且电脑清醒时每 60 分钟在本机只读检查。检查本身不调模型、不派单、不发消息。微信、飞书、Gmail 默认关闭，可逐路授权。Gmail 后台需要额外的 OAuth 配置。只在明确授权后运行已派单任务。

许可为 PolyForm Noncommercial 1.0.0。详见 LICENSE、NOTICE 和第三方素材声明。

## 中断与恢复

要逐步续跑，请用同一任务 ID 和有序的 `steps` 提交独立指令。每步是一次新调用，不共享会话或临时文件。重启后会跳过已保存的步骤。结果不明确时，先核查原进程和实际产物，再跳过、重试或取消。
仅在助手执行时临时阻止 Mac 自动闲置睡眠，屏幕仍可熄灭。合盖、手动睡眠和断电仍会中断工作。设置环境变量 `ALWAYS_ON_ALLOW_IDLE_SLEEP=1` 可关闭这项保护。
