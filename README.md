# Always On · One click. Your agent keeps working.

**[Interactive homepage ↗](https://woshidawenxi.github.io/always-on/)**　·　**[Interactive architecture ↗](https://woshidawenxi.github.io/always-on/tour.html?lang=en&mode=live)**

[![Pick an agent. Keep work moving. macOS / Windows · 7 CLI](docs/hero-en.png)](https://woshidawenxi.github.io/always-on/)

**always-on** is a local task queue for Codex CLI and other coding agents. With the Codex plugin and a runner connected, flip the macOS or Windows desktop switch once. As each task finishes, your agent picks up the next one that’s ready. If it needs your input, it saves progress and moves on to independent work.

**Codex · Claude Code · Cursor Agent · CodeBuddy · Antigravity · Kimi Code · DeepSeek Harness**

WorkBuddy uses CodeBuddy CLI. Sign-in and quota depend on each provider. Tested on Mac with Codex, Claude Code (DeepSeek Flash), CodeBuddy, Antigravity and DeepSeek Harness. Windows was not retested for this build.

## One checkout for macOS and Windows

Use Python 3.11+ with pip and venv. Windows requires Tk. From the trusted checkout run `./start.command --codex-plugin` on macOS or `.\desktop.cmd --codex-plugin` on Windows. For other hosts use their plugin package and start the same launcher without the flag. Keep the desktop process running. Only explicitly assigned requests run automatically. Ask in chat which CLIs are available. A new queue starts paused. Charges and permissions depend on the selected CLI.

## [Codex plugin · macOS or Windows desktop switch](plugin/GUIDE.md)

After installing the plugin and connecting a runner, flip the desktop switch or select the always skill in Codex and say “Start Always On”.

**Hide** keeps the queue running out of sight. **Pause** stops new tasks from starting and lets active work finish.

**Activity**　Open the three-dot menu to see hourly task completions over the last seven days. The chart counts local queue completions, not GitHub commits or model usage.

<img src="docs/widget.en.png" width="250" alt="Codex plugin · macOS or Windows desktop switch">


[WorkBuddy](plugins/always/README.md) · [DeepSeek Harness](docs/dsh.md)

[![always-on · Step away. Work continues. One backlog for your agent.](docs/overview.en.png)](https://woshidawenxi.github.io/always-on/)

| 01　Collect | 02　Run | 03　Decide |
| :--- | :--- | :--- |
| ![Collect](docs/inbox.en.svg)<br>**Fill one backlog**<br>Add requests from the web, CLI or a work list. Each keeps its original brief, prerequisites and progress. | ![Run](docs/sequence.en.svg)<br>**Keep work moving**<br>Connect a runner. Your agent picks up the next ready task without waiting for another prompt. | ![Decide](docs/reply.en.svg)<br>**Let one task wait**<br>Your agent saves a question on the task and moves on to independent work. A reply triggers another check. |

**Always On**　/　0.3.0-rc.5 · Python 3.11+ · Mac tested · Windows retest pending · [PolyForm Noncommercial 1.0.0](LICENSE)

## Start the local dashboard with Codex

To try the dashboard first, open a new folder in Codex and paste the prompt below. Install the desktop plugin separately using the guide above.

```text
Clone https://github.com/Woshidawenxi/always-on
Follow INSTALL.md to install and verify the app.
Start the local dashboard with an empty queue.
Leave model execution and messaging off.
```

Python 3.11+ and Git required. Or run this in a terminal

```sh
git clone https://github.com/Woshidawenxi/always-on.git
cd always-on
python install.py
```

The default service opens an empty local dashboard and queues requests. To enable read-only tasks, sign in to Codex CLI, stop the service and run `python install.py --codex`. Select and authorize each task. Editing or committing code requires a separate runner with write access. [Setup and limits](INSTALL.md) · [简体中文](README.zh-CN.md)

## Follow a task across the dashboard

When you step into a meeting, does the next task wait for you? With a runner connected, ready tasks can continue.

| Without always-on | With always-on |
| :--- | :--- |
| ![Without always-on](docs/manual.en.svg) | ![With always-on](docs/queued.en.svg) |

**Illustration**　These simulated commit patterns cover the same 26 weeks. The dashboard measures task activity and usage. Actual commits depend on the work, runner and Git configuration.

Start the service and open Activity. Select a day on the annual heatmap to see hourly activity or recorded tokens. Missing usage is shown as unknown. The screenshots use synthetic demo data.

![Activity dashboard with hourly counts](docs/activity.en.png)

Filter the requirements list or open the four-column Scrum board. Follow a prerequisite link to the dependency graph. Arrows point to dependent tasks. Select a node to inspect it.

Optional `board-labels.local.json` maps each task ID to `project`, `group`, `code` and `desc`. CLI tasks also accept `--project` and `--group`. Unassigned tasks appear in the local workspace. Keep these labels and activity records private.

## Who runs the work?

| Component | Responsibility |
|---|---|
| Queue | SQLite holds tasks, prerequisites, checkpoints and questions. A cancelled prerequisite keeps dependent work blocked. |
| Scheduler | Changes wake it up. An idle wait lasts at most 30 seconds. An optional host review can run hourly. Refreshing the page only updates the view. |
| Worker | Checks permission, availability and dependencies before claiming work. Stage delivery and whole-task acceptance are separate. |
| Runner | Use a configured host or register a trusted [external harness](docs/harness.md). Dependencies order work. An adapter must validate any artifacts it passes on. |
| Notifications | Start with the local inbox. WeChat, [Feishu](docs/feishu.md) and email require separate setup and authorization. Each channel keeps its own receipt. |

## How it works

Follow one task through seven steps. Select Local runtime to inspect scheduling, execution and notifications.

[![Follow one task through seven steps. Select Local runtime to inspect scheduling, execution and notifications.](docs/project.en.svg)](https://woshidawenxi.github.io/always-on/#architecture)

> For an offline tour, extract the ZIP and open `docs/index.html`. The tour and task board use fictional data.

### Local runtime architecture

[![Local runtime architecture](docs/runtime.en.svg)](https://woshidawenxi.github.io/always-on/tour.html?lang=en&mode=live)

[Operations](docs/operations.md)

## Which business day gets a visit at 1 a.m.?

A store needs an hourly chart and a daily report. We ran a scripted example with 16 development tasks in the actual queue. The agent records a question about the daily cutoff (FL-06). The report (FL-07) waits. The hourly chart (FL-03) can already use the hourly totals.

![The hourly chart can run while the daily report waits](docs/result.en.png)

![Dependencies for all 16 tasks](docs/map.en.png)

![The question about the business day on task FL-06](docs/question.en.png)

The manager assigns late visits to the previous business day. Once the worker checks and completes the rule, the report becomes eligible.

### How to keep the queue moving

Keep your computer and the service running, and connect a host or trusted runner for automatic work. A host or script supplies the breakdown. Idle checks use no model.

## Run without a model

Stop the foreground service first. In a fresh checkout, start the demo with its own data directory. Leave this terminal running.

~~~sh
python install.py --check
python -B -m always_on --home data/offline-demo --adapter fixture serve --open
~~~

From a second terminal in the same directory, queue two jobs.

~~~sh
python -B -m always_on --home data/offline-demo --adapter fixture add "import visits" --request-id visits
python -B -m always_on --home data/offline-demo --adapter fixture add "count visits" --after visits --request-id totals
python -B -m always_on --home data/offline-demo inspect
~~~

Check the dashboard and task manager. Only explicitly tagged demo jobs run with this adapter. A manual request at the head of the queue can block later demo jobs. Stop the foreground service with Ctrl+C before switching adapters.

## Data and upgrades

All installations use the same core. Bring your own accounts, gateways and permissions. Keep your data directory, local configuration and credentials outside any publication. Use a private machine. The default data folder is `data` in the project. Set `ALWAYS_ON_DATA_DIR` to override it. Keep a backup of older 0.2 workspaces. This version does not import their database automatically.

## Verify and contribute

Activate the project virtual environment before running the tests.

~~~sh
python -B -m unittest discover -s tests -v
python -B tools/verify_sources.py
~~~

[Contribution guide](.github/CONTRIBUTING.md) · [Release checks](docs/release-checklist.md) · [Noncommercial license](LICENSE)
