---
name: always-on-setup
description: Install, verify and launch this always-on checkout when the user asks for local setup or dashboard startup.
---

Read INSTALL.md. Work from the repository root. Use the user's language.

1. For desktop installation use Python 3.11+ with venv and pip. Mac only. On any other OS stop without making changes. Use start.command on macOS. For Codex plugin installation pass --codex-plugin on the initial launch. Check for an existing binding or running service first. Never replace one.
2. Run the launcher as a background process. Use the bound switch.py status and setup actions to verify the desktop instance, worker and available tools. Present choices in conversation and allow skipping. Do not open a setup page, ask for secrets, change existing tasks, start another scheduler or send external messages without a direct request.
3. Only use the legacy dashboard installation when explicitly requested. Keep the user's profile, chats and deployment credentials out of the repository.
