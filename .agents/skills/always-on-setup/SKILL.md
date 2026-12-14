---
name: always-on-setup
description: Install, verify and launch this always-on checkout when the user asks for local setup or dashboard startup.
---

Read INSTALL.md. Work from the repository root. Use the user's language.

1. Check Python 3.11+ and run `python install.py --check`. Use `py -3` on Windows if needed. Keep the environment local. Never erase existing data, overwrite configuration or seed a demo.
2. For a requested launch, check the configured loopback address (default port 48765). Do not replace an existing service. Run `python install.py --no-open` as a background process, hidden on Windows. Keep its process ID for stopping it.
3. Verify `/api/health` identifies codex-message-queue, the board loads and `/api/tasks` returns a tasks array. On a fresh installation verify zero tasks. Report the board URL and stop instructions without printing task contents, tokens or local settings.
4. Leave adapters and messaging off for default setup. Only enable `--codex` when the user explicitly requests model execution and understands the account cost. Let the user sign in directly. Never submit a model job as an installation test.
