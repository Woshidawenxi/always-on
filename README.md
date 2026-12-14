# always-on

**[Interactive homepage](https://woshidawenxi.github.io/always-on/)** · [Quick start](https://woshidawenxi.github.io/always-on/?mode=project&step=-1#start) · **[Interactive architecture](https://woshidawenxi.github.io/always-on/tour.html?lang=en&mode=live)** · [简体中文](README.zh-CN.md)

Queue work locally. A connected runner picks up ready tasks in order and saves the results.

## Install with Codex

Paste this into Codex with a new working folder open.

```text
Clone https://github.com/Woshidawenxi/always-on and follow INSTALL.md to install and verify the app. Start the local dashboard with an empty queue. Leave model execution and messaging off.
```

Python 3.11+ and Git required. Or run this in a terminal

```sh
git clone https://github.com/Woshidawenxi/always-on.git
cd always-on
python install.py
```

The first start opens an empty local dashboard. To run selected tasks with a signed-in Codex CLI, stop the service and run `python install.py --codex`. [Setup and limits](INSTALL.md) · [Noncommercial license](LICENSE)
