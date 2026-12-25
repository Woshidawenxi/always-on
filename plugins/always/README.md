# Always On · WorkBuddy

## macOS · 0.3.0-rc.5

[Mac 简体中文](https://github.com/Woshidawenxi/always-on/releases/download/macos-v0.3.0-rc.5/Always-On-macOS-0.3.0-rc.5-zh-CN.zip) · [Mac English](https://github.com/Woshidawenxi/always-on/releases/download/macos-v0.3.0-rc.5/Always-On-macOS-0.3.0-rc.5-en.zip) · [Release](https://github.com/Woshidawenxi/always-on/releases/tag/macos-v0.3.0-rc.5)

1. 选一个 Mac 包，解压到新目录。按 START-HERE.md 启动本机配套服务。已有绑定时先核对并复用，避免重复启动。
2. 在 WorkBuddy 添加本地插件市场，选择解压后的 Always-On 目录，安装 always-on。也可以使用同一包里 Host-plugins 下的 WorkBuddy 插件压缩包。两种安装方式任选其一。
3. 先问「查看 Always On 状态」。使用 WorkBuddy 执行任务需要安装并登录 CodeBuddy CLI。新队列默认暂停。仅查询状态不会发起任务。

Choose one Mac ZIP and follow START-HERE.md. Reuse an existing queue and service. Add the extracted Always-On directory as a local marketplace in WorkBuddy and install always-on, or import the WorkBuddy archive in Host-plugins. Pick only one method. Ask “Show Always On status” first. To execute tasks, install and sign in to CodeBuddy CLI. New queues start paused.

## Windows · 0.3.0-rc.4

在 Windows 上用自然语言控制已绑定的本地需求池。插件只提供开关，WorkBuddy 不会自动成为后台执行器。非商用。安装前请检查仓库和执行权限。

1. 在 WorkBuddy 的插件市场点 +，添加 https://github.com/Woshidawenxi/always-on.git ，从 always-on-community 安装 always-on。若客户端只支持本地市场，选择已克隆的仓库根目录。
2. 在可信的公开版仓库根目录用 Python 3.11+ 运行以下命令。已经绑定时跳过第一行。请保留此目录，不要绑定私有旧版队列。

~~~powershell
python -I -B plugins/always/skills/always/switch.py bind
python install.py
~~~

3. 保持服务运行，在 WorkBuddy 选择 always 技能，先说「查看 Always On 状态」，再按需说「显示 Always On 浮窗」「开启 Always On」「暂停 Always On」。仅查看状态不会启动执行。请勿同时开启两个服务。
4. 默认看板不自动执行。如需连续运行，先停止上述服务，再在已登录 Codex CLI 的测试目录中运行下方命令。仅为允许交给 Codex 的任务选择 Codex 执行器。自带执行器只读，模型调用会消耗额度。

~~~powershell
python install.py --codex
~~~

确认电脑唤醒、服务在线、没有暂停或收尾保护、队首任务与执行器匹配、前置任务已完成。等待确认的任务保留问题，独立任务可继续。隐藏浮窗不暂停。暂停只阻止新领取，执行中的任务可以收尾。

## English

Add the repository URL as a custom WorkBuddy marketplace and install always-on. Use the first block from a trusted checkout to bind and start the local dashboard. Select the always skill and ask “Show Always On status”, “Start Always On” or “Pause Always On”. The plugin controls an existing service. It does not run WorkBuddy in the background. For continuous read-only Codex work, stop the dashboard service first and use the second block with an authenticated Codex CLI. Keep the computer awake and tag trusted tasks for the runner. Model usage counts against your plan.

[Source and noncommercial license](https://github.com/Woshidawenxi/always-on/blob/main/LICENSE)
