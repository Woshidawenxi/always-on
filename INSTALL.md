# Install always-on

Use a personal computer, Git and Python 3.11+ with venv and pip. Windows is the tested platform. On Windows you can substitute `py -3` for `python`. Run from the checkout. No global package install or account required for the dashboard.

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
