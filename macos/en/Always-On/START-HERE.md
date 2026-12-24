# Always On · A task queue plugin for coding agents on macOS

**This update is for Mac only.** Windows stays on [0.3.0-rc.4](https://github.com/Woshidawenxi/always-on/releases/download/v0.3.0-rc.4/always-on-0.3.0-rc.4.zip). This package does not upgrade Windows or migrate existing queues.

Assign tasks and check results inside your agent's chat. The local service runs the queue, desktop widget and heartbeat.

## Install

1. Pick one Mac archive. Use `Always-On-macOS-0.3.0-rc.5-en.zip` for English or `Always-On-macOS-0.3.0-rc.5-zh-CN.zip` for Simplified Chinese. Extract into a separate folder. Preserve existing data and bindings.
2. Use Python 3.11+ with pip and venv. Run `./start.command` in Always-On. To register Codex on the first launch, use `./start.command --codex-plugin` instead. Check for an existing service first. Run only one service per queue.
3. For other hosts, install the matching file from Host-plugins through your host. WorkBuddy uses CodeBuddy CLI. Sign in to the tools you use.
4. Ask in chat which CLIs are available, choose your agent and explicitly assign a task. New queues start paused. Enable the queue to run eligible tasks in order. Keep the service running. Tasks may use model credits.

## Six integrations

Codex, Claude Code, WorkBuddy / CodeBuddy, Antigravity, Kimi Code and DeepSeek Harness. All six routes have simulated coverage. Live runs require provider access, permissions and quota.

## Local checks and notifications

Startup and hourly checks while running and awake read the queue without calling a model, claiming tasks or sending notices. WeChat, Feishu and Gmail are optional and off by default. Background Gmail requires separate OAuth setup. Only authorized tasks run.

PolyForm Noncommercial 1.0.0. See LICENSE, NOTICE and third-party artwork notices.
