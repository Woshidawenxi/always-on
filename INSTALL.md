# Install Always On

## 从同一个仓库运行桌面版

在克隆目录中，macOS 运行 `./start.command --codex-plugin`，Windows 运行 `.\desktop.cmd --codex-plugin`。两个入口都调用 `install.py`。已有插件时直接运行不带参数的启动文件。准备 Python 3.11+ 和 pip，Windows 需带 Tk。安装会创建独立环境，并使用当前用户目录中的桌面队列。首次启动为暂停状态。

在对话里说「检查 Always On 支持的 CLI」，选择需要的工具，再说「交给 Codex 计算 23 减 8 加 4，开启队列并核对结果」。只有通过插件明确派给 Agent 的新需求自动执行。普通看板录入仍沿用原版流程。登录和模型额度由各家提供。程序不导入个人对话或外部记忆。请保持桌面服务运行。

## One checkout for macOS and Windows

Use Python 3.11+ with pip and venv. Windows requires Tk. From the trusted checkout run `./start.command --codex-plugin` on macOS or `.\desktop.cmd --codex-plugin` on Windows. For other hosts use their plugin package and start the same launcher without the flag. Keep the desktop process running. Only explicitly assigned requests run automatically. Ask in chat which CLIs are available. A new queue starts paused. Charges and permissions depend on the selected CLI.

## Legacy dashboard and existing deployments


Use a personal computer, Git and Python 3.11+ with venv and pip. The legacy Windows board was previously tested. On Windows you can substitute `py -3` for `python`. Run from the checkout. No global package install or account required for the dashboard.

1. Run `python install.py --check`. It creates `.venv`, installs psutil from a wheel when needed, and processes a temporary offline task. Nothing is added to your queue.
2. Run `python install.py` or double-click `start.cmd` on Windows. Keep the terminal open. Visit [the board](http://127.0.0.1:48765/) and [task management](http://127.0.0.1:48765/manage). Use Ctrl+C to stop. On restart the queue is preserved.
3. The default service stores requests locally. A manual request waits for its host. For automatic read-only answers, install and sign into [Codex CLI](https://developers.openai.com/codex/cli/), stop the service and run `python install.py --codex`. Use a fresh queue. Under Task management create a task, select **Codex CLI**, enter a request and confirm. Check the result on the board. Only authorized tasks run, including pending ones on restart. A manual job at the front can block a runner. Resolve or cancel it before trying again.
4. Codex receives the prompt, can consume quota and runs in a temporary directory with a read-only sandbox. It does not install an autonomous coding agent in your repositories. Keep secrets out of requests. For a custom runner see [the adapter guide](docs/harness.md).

## 用 Codex 安装与验证

在个人电脑上准备 Git、Python 3.11 或更新版本、venv 和 pip。已在 Windows 测试，可把 `python` 换成 `py -3`。进入克隆后的目录，先运行 `python install.py --check`，再运行 `python install.py`。首次安装需要下载 psutil。也可双击 `start.cmd`。保持终端运行，按 Ctrl+C 停止。重新启动会保留原队列。

默认只在本机收任务。普通需求等待宿主处理。需要只读回答时，请登录 Codex CLI，停止服务后改用 `python install.py --codex`。在空队列的「任务管理」新建任务，选择「Codex CLI」并确认，回到看板查结果。重启后也会继续处理已授权的待执行任务。队首有手动任务时需先处理或取消。

只读执行会把任务内容发给模型，可能消耗账户额度。执行目录是临时目录，不能直接修改你的代码。请勿提交秘密。第三方通知和外部执行器需另行配置。

## Local data and files / 文件与数据

- `data/` stores private tasks and logs. Keep it, local settings and `.venv/` out of Git. Back up data before moving a checkout. Never expose the local service to a network. [Privacy](.github/SECURITY.md)
- `app/` contains the server and its UI. `board.html`, `index.html`, `projects.html` and `records.html` serve the board, management, project views and run history. `arena_review.html` and `context-report.template.html` support optional local review and reporting.
- `docs/` contains the bilingual site, tour and fictional store demo. The demo never seeds your queue. `examples/runners/` contains an optional offline bridge.
- `.agents/skills/` provides setup guidance for Codex. `plugin/` and `skills/` are optional host and notification integrations.
- Verify a clean checkout with `python tools/verify_sources.py` and `python -B -m unittest discover -s tests` inside the project virtual environment.

## Always On on macOS (manual preview)

Run from the repository root on macOS with Python 3.12. Keep the environment outside the checkout.

```sh
python3.12 -m venv ~/.venvs/always-on-board
~/.venvs/always-on-board/bin/python -m pip install -r requirements.txt PyQt5==5.15.11
~/.venvs/always-on-board/bin/python -IB app/macos_board.py
```

The original HTML board opens in the default browser. Drag the left side of the pill to move it. Use the dots to open task management, hide the pill or pause and quit. If hidden, reactivate the app in the Dock. The menu shows the last seven days of completions in local time.

The queue starts paused on first use and lives under `~/Library/Application Support/Always On/Mac Board/data`. The server listens on loopback only (default port 48765). If the port is in use, close the conflicting preview or choose a free port in `Mac Board/config.local.json` with e.g. `{"port":48768}`.

The switch controls this queue's pause flag. Execution requires a separately authorized runner. This preview does not include Relay, register a scheduler, connect to Windows or synchronize existing queues. Quit the preview to stop its HTTP server. Removing the launcher leaves the local data intact.

### Desktop control plugins

Use a trusted checkout with Python 3.11+ (3.12 for the Mac board). Start the intended local board first. Bind once from the checkout, never from a plugin cache. On macOS the command for the separate manual board is `python3 -IB plugins/always/skills/always/switch.py bind-mac-board`. For an existing Windows installation use `python -IB plugins/always/skills/always/switch.py bind`. An existing different binding blocks the operation. Do not redirect a production checkout for testing.

Run the same command with `status` instead of the binding action. Check the instance ("mac-board" or "checkout") before changing anything. On the manual board, on/off only change the pause flag. Show/hide request visibility from an already running window. There is no production worker on installation.

Run `python3 tools/release_version.py`, then `python3 tools/package_hosts.py NEW_DIRECTORY` to create separate archives for WorkBuddy, Antigravity, Cursor, Claude Code, Kimi Code, Codex, and the DSH bundle. Extract ZIPs before local installation where required. Native discovery, marketplace review and model execution are separate checks.

For a temporary Codex override, use a file named codex-day.json inside the dedicated queue data directory. Example schema: `{"date":"YYYY-MM-DD","model":"model-id","effort":"medium"}`. Only the host's current local date matches. On a different date the runner passes no model or effort override.

For optional foreground execution on the Mac board, launch `python3 -IB app/macos_board.py --codex` with a signed-in Codex CLI in PATH. Open Task management, choose Codex CLI and confirm a new read-only request. Enable intake when ready. Only new confirmations in the current window session are eligible. Earlier rows, edited text and ordinary manual requests remain for human review. Click the ring to open execution records. Closing the board drops remaining session grants. An in-flight request can finish. No service is installed.

From this trusted checkout Claude Code can add the local marketplace with `claude plugin marketplace add ./`. Kimi Code can open `/plugins marketplace ./kimi-marketplace.json`. For a local Kimi ZIP, extract first and use `/plugins install` with the resulting directory, then reload.

## WorkBuddy 执行任务的前提（macOS / Windows）

**要让 WorkBuddy 作为 Always On 的命令行执行端，必须安装并登录 CodeBuddy CLI。** 仅安装 WorkBuddy 桌面应用或控制插件不能完成自动接单。只查看、开启或暂停队列可直接使用控制插件。

1. 在执行器所在的机器按照[腾讯安装说明](https://www.codebuddy.cn/docs/cli/installation)安装，已有 npm 时可运行 `npm install -g @tencent-ai/codebuddy-code`。
2. 在启动执行器的环境中运行 `codebuddy --version`，再运行 `codebuddy` 登录。执行器的 PATH 需要包含该命令。
3. 连接独立执行器并用新任务验证模型回执。插件只负责控制队列，不会自行启动执行器。参阅[官方命令参考](https://www.codebuddy.cn/docs/cli/reference)。

WorkBuddy queue execution requires a signed-in CodeBuddy CLI on the runner machine. Check `codebuddy --version`, sign in using `codebuddy`, and connect the runner. Queue controls alone do not require this CLI.

## First launch and optional notifications

Ask the bound agent for Always On setup. Discovery runs locally. Choose any CLIs in conversation. The installer reuses available programs and installs selected dependencies in user space. Signing in and connecting a runner are separate steps.

WeChat shows a standalone QR and a short code to send to the paired bot. Feishu opens the official authorization flow and checks the application owner and the test message. Gmail uses a connected host for a self-test. For unattended Gmail, distributors must supply a registered desktop OAuth client through ALWAYS_ON_GOOGLE_CLIENT_ID and ALWAYS_ON_GOOGLE_CLIENT_SECRET to both the plugin process and the service. Host-only receipts cannot enable background mail.

Opt in separately to each notification channel. Only future event numbers and states are sent. Protect the user's home directory. Private files under ~/.always-on/connect/private contain device tokens. Keep these, CLI profiles and queue databases out of releases.
