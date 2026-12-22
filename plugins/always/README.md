# Always On

在可信的仓库根目录启动。macOS 用 `./start.command --codex-plugin`，Windows 用 `.\desktop.cmd --codex-plugin`。安装程序按系统准备运行环境、注册 Codex 插件、绑定本地队列并启动浮窗。再次启动省略参数。其他宿主使用各自的插件包连接同一桌面服务。

在对话里说「检查 Always On 能用哪些工具」。选定 CLI 后再登录。WorkBuddy 执行任务需要 CodeBuddy CLI。明确指定任务和 Agent，开启队列，按任务编号取回结果。隐藏浮窗会保留服务，暂停时不再领取新任务。选择模型可能消耗额度。

The shared checkout provides the worker. The host plugin connects to it. Start the desktop launcher with Python 3.11+ and keep it running. Each submitted prompt runs in a temporary directory. Pick an agent in conversation and check the result before accepting delivery. Chat archives, cross-project memory and production synchronization are outside this plugin.
