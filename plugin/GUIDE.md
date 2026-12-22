# Always On · macOS / Windows

Use the [desktop installer](../INSTALL.md) from the cloned repository. On macOS run `./start.command --codex-plugin`. On Windows run `.\desktop.cmd --codex-plugin`. Do not replace an existing binding. Keep the process running. Select an installed CLI in conversation. The queue starts paused on first use.

请在对话中说「检查 Always On 可用工具」。选择执行工具并完成登录，明确派单后再开启队列。暂停后保留未领取的需求，隐藏浮窗不影响运行。任务完成后按编号核对结果。用户数据保留在本地，卸载插件前请先暂停并退出。

## Legacy Windows control setup

# Always On · Codex plugin / 桌面插件

Windows · Python 3.11+ with Tk · Git · Codex CLI with plugin support

Use one trusted public checkout. Keep that directory in place. Skip the first two lines if already there. Review the code before binding. The plugin runs local Python from the bound directory.

在可信的公开版项目目录绑定一次，保留该目录。已有此目录就跳过前两行。插件会调用目录里的 Python 代码，请先审阅。私有旧版部署请继续使用原来的控制器。

~~~powershell
git clone https://github.com/Woshidawenxi/always-on.git
cd always-on
python -I -B plugins/always/skills/always/switch.py bind
codex plugin marketplace add "$PWD"
codex plugin add always@always-on-local
python install.py
~~~

Keep the service running. In a new Codex session select the always skill and say “Show Always On”, “Pause Always On” or “Start Always On”. Where supported, select /always followed by on or off. Skill names may be namespaced. This does not add a native button inside Codex. To show the floating switch from another terminal in this checkout run

保留服务窗口，重开 Codex 会话，选择 always 技能，说「显示 Always On 浮窗」「暂停 Always On」或「开启 Always On」。支持斜杠选择的客户端可选 /always 再输入 on 或 off，名称可能带插件前缀。也可以另开终端直接显示桌面浮窗。

~~~powershell
python -I -B plugins/always/skills/always/switch.py show
python -I -B plugins/always/skills/always/switch.py status
~~~

| Action | Effect / 效果 |
| --- | --- |
| on | Resume global intake with a live scheduler. 继续领取符合条件的任务，保留单项暂停、依赖和到期时间。 |
| off | Stop new claims. Active jobs may finish. 停止新领取，允许在途收尾。 |
| list | Open the original dashboard. 打开原需求列表。 |
| hide | Hide only. 隐藏浮窗，队列继续。 |

The switch controls intake. Execution requires a matching runner. By default no model runs. For explicitly selected read-only Codex jobs, stop the service and restart with `python install.py --codex` after signing in. This uses your quota. Commits need a separate authorized runner. Local timers require an awake computer and a running service. No hourly Codex automation is installed.

开关控制领取。默认不调用模型。要跑明确指定的 Codex 只读任务，登录后停止服务并用 `python install.py --codex` 重启，会使用账号额度。写代码、提交需要另接已授权的执行器。定时任务需要电脑保持唤醒、服务运行。插件不创建 Codex 小时巡检。

## Remove / 卸载

Pause and exit from the menu first. Remove the plugin without deleting the queue. To change bindings remove only `~/.always-on-control/checkout.json` after exit and bind again.

先在菜单暂停并退出，再执行以下命令。保留原队列。更换绑定只需退出后移除上述绑定文件，重新 bind。

~~~powershell
codex plugin remove always@always-on-local
codex plugin marketplace remove always-on-local
~~~

### Activity / 完成热力图

Open the three-dot menu to see completed task events for the last seven local calendar days. Hover for hourly counts. Shades mean 0, 1, 2 or 3+ completions. Future hours are dark. Reopen to refresh. No GitHub or model API calls.

三点菜单按本地自然日展示最近七天的任务完成次数。悬停看每小时明细，颜色依次表示 0、1、2、3 次及以上，未来时段单独置暗。重新打开时刷新。只读本地完成事件，不统计 GitHub 提交、请求量或 Token。
