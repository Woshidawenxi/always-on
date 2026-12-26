# Always On · macOS 编程 Agent 的任务队列插件

**这是 Mac 安装包。** Windows 请下载 [0.3.1](https://github.com/Woshidawenxi/always-on/releases/download/v0.3.1/always-on-0.3.1.zip)。本包不升级 Windows，也不迁移旧队列。

在 Agent 对话中派单、查看进度和结果。Always On 的本地服务负责队列、浮窗和心跳。

## 安装

1. 选一个 Mac 包。简体中文用 `Always-On-macOS-0.3.1-zh-CN.zip`，英文用 `Always-On-macOS-0.3.1-en.zip`。解压到独立目录，保留现有数据和绑定。
2. 准备 Python 3.11+、pip 和 venv。在解压后的 Always-On 目录运行 `./start.command`。首次安装 Codex 插件可直接运行 `./start.command --codex-plugin`。已有服务时先确认使用原服务，避免重复启动。
3. 其他宿主从 Host-plugins 选择对应文件，按宿主方式安装。WorkBuddy 需要 CodeBuddy CLI。只需登录你使用的工具。
4. 在对话中说「检查 Always On 可用的 CLI」，选定 Agent，再明确派单。新队列默认暂停，开启后依次处理就绪任务。保留服务运行，模型调用可能消耗额度。

## 六种接入

Codex、Claude Code、WorkBuddy / CodeBuddy、Antigravity、Kimi Code、DeepSeek Harness。六条命令调用路径均经过模拟测试。各服务的真实运行取决于登录、权限和额度。

## 本地心跳和通知

启动时检查一次，服务运行且电脑清醒时每 60 分钟在本机只读检查。检查本身不调模型、不派单、不发消息。微信、飞书、Gmail 默认关闭，可逐路授权。Gmail 后台需要额外的 OAuth 配置。只在明确授权后运行已派单任务。

许可为 PolyForm Noncommercial 1.0.0。详见 LICENSE、NOTICE 和第三方素材声明。

## 中断与恢复

要逐步续跑，请用同一任务 ID 和有序的 `steps` 提交独立指令。每步是一次新调用，默认各用一个临时目录。重启后会跳过已保存的步骤。结果不明确时，先核查原进程和实际产物，再跳过、重试或取消。
准备工作区、执行任务和交接就绪任务时会临时阻止 Mac 自动闲置睡眠。队列暂停并结束当前调用，或只剩待确认任务时会解除保护。屏幕仍可熄灭。合盖、手动睡眠和断电仍会中断工作。设置环境变量 `ALWAYS_ON_ALLOW_IDLE_SLEEP=1` 可关闭这项保护。

## 独立任务工作区

可以在对话中说「请用 Codex 检查这个可信 Git 仓库的测试覆盖情况，路径为 /Users/me/src/demo，使用独立工作区」。需要本机 Git 2.31 或更高版本。助手可能读取仓库内容并发给模型，原有权限不变。请把队列数据放在仓库外。

每个任务从入队时的提交开始，分配独立目录和分支。原仓库未提交的文件不会带入。续跑和后续步骤沿用本任务目录。Git 元数据共享，工作区隔离不能限制工具访问其他路径。点「查看独立工作区」检查改动。任务完成或取消后可手动清理干净的目录，保留分支。不会自动合并或推送。
