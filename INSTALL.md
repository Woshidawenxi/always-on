# Install always-on

Use a personal computer, Git and Python 3.11+ with venv and pip. Windows is the tested platform. On Windows you can substitute `py -3` for `python`. Run from the checkout. No global package install or account required for the dashboard.

1. Run `python install.py --check`. It creates `.venv`, installs psutil from a wheel when needed, and processes a temporary offline task. Nothing is added to your queue.
2. Run `python install.py` or double-click `start.cmd` on Windows. Keep the terminal open. Visit [the board](http://127.0.0.1:48765/) and [task management](http://127.0.0.1:48765/manage). Use Ctrl+C to stop. On restart the queue is preserved.
3. The default service stores requests locally. A manual request waits for its host. For automatic read-only answers, install and sign into [Codex CLI](https://developers.openai.com/codex/cli/), stop the service and run `python install.py --codex`. Use a fresh queue. Under Task management create a task, select **Codex CLI**, enter a request and confirm. Check the result on the board. Only authorized tasks run, including pending ones on restart. A manual job at the front can block a runner. Resolve or cancel it before trying again.
4. Codex receives the prompt, can consume quota and runs read-only in a temporary directory by default. It does not install an autonomous coding agent in your repositories. Keep secrets out of requests. For a custom runner see [the adapter guide](docs/harness.md).

## 用 Codex 安装与验证

在个人电脑上准备 Git、Python 3.11 或更新版本、venv 和 pip。已在 Windows 测试，可把 `python` 换成 `py -3`。进入克隆后的目录，先运行 `python install.py --check`，再运行 `python install.py`。首次安装需要下载 psutil。也可双击 `start.cmd`。保持终端运行，按 Ctrl+C 停止。重新启动会保留原队列。

默认只在本机收任务。普通需求等待宿主处理。需要只读回答时，请登录 Codex CLI，停止服务后改用 `python install.py --codex`。在空队列的「任务管理」新建任务，选择「Codex CLI」并确认，回到看板查结果。重启后也会继续处理已授权的待执行任务。队首有手动任务时需先处理或取消。

只读执行会把任务内容发给模型，可能消耗账户额度。默认执行目录是临时目录，不能直接修改你的代码。请勿提交秘密。第三方通知和外部执行器需另行配置。

## Local data and files / 文件与数据

- `data/` stores private tasks and logs. Keep it, local settings and `.venv/` out of Git. Back up data before moving a checkout. Never expose the local service to a network. [Privacy](.github/SECURITY.md)
- `app/` contains the server and its UI. `board.html`, `index.html`, `projects.html` and `records.html` serve the board, management, project views and run history. `arena_review.html` and `context-report.template.html` support optional local review and reporting.
- `docs/` contains the bilingual site, tour and fictional store demo. The demo never seeds your queue. `examples/runners/` contains an optional offline bridge.
- `.agents/skills/` provides setup guidance for Codex. `plugin/` and `skills/` are optional host and notification integrations.
- Verify a clean checkout with `python tools/verify_sources.py` and `python -B -m unittest discover -s tests` inside the project virtual environment.

## Optional task worktrees · 独立任务工作区

For a trusted, committed local repository, enter its absolute root in the Codex form and confirm. Or use `python always_on.py --adapter codex add "Review tests" --repo "C:\src\demo"`. Trusted external runners can also use `--repo`. Leave the field empty for a temporary directory. Keep queue data outside the repository. Use Git 2.31+ on PATH.

Each task starts from the commit selected at submission. Its steps and retries reuse a private checkout and branch. No uncommitted files are copied from the original checkout. Git metadata is shared. The CLI keeps its original permissions, including Codex read-only mode. Repository content may reach the selected provider. Review your repository first.

Use the task details or `python always_on.py worktree TASK_ID` to find the checkout. Review any edits there. To remove a clean checkout of a completed or cancelled task, append `--remove-clean`. This keeps the branch and never merges, pushes or discards edits. If a directory or branch changed unexpectedly, verify it before recovery.

在看板选择 Codex 后，填写可信本地 Git 仓库的绝对根路径并确认。留空仍使用临时目录。请将队列数据放在仓库外，并确保能直接运行 Git 2.31 或更高版本。助手可能把仓库内容发送给模型，Codex 仍为只读。

每个任务从入队时的提交创建独立分支和目录。同一任务的各步和续跑复用该目录。原目录内未提交的修改不会带入，Git 元数据仍共享。任务详情可查看路径。任务完成或取消后可手动清理干净的目录，保留分支。存在本地文件时请先审查。系统不会自动合并或推送。
