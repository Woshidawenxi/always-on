# Always On for DeepSeek Harness

[Always On](https://github.com/Woshidawenxi/always-on) · [Windows RC4 index / Windows 旧版索引](https://woshidawenxi.github.io/always-on/dsh-index.json) · [Noncommercial / 非商用](../LICENSE)

## macOS · 0.3.0-rc.5

| Language / 语言 | Companion / 安装包 | DSH custom index / 自定义索引 |
| --- | --- | --- |
| 简体中文 | [下载 Mac 中文包](https://github.com/Woshidawenxi/always-on/releases/download/macos-v0.3.0-rc.5/Always-On-macOS-0.3.0-rc.5-zh-CN.zip) | https://woshidawenxi.github.io/always-on/dsh-index-macos-zh-CN.json |
| English | [Download for Mac](https://github.com/Woshidawenxi/always-on/releases/download/macos-v0.3.0-rc.5/Always-On-macOS-0.3.0-rc.5-en.zip) | https://woshidawenxi.github.io/always-on/dsh-index-macos-en.json |

1. 只选一行。解压 Mac 包，按 START-HERE.md 从可信的 Always-On 目录启动配套服务。已绑定时复用原服务。
2. 在 DSH Web 的实验性插件中打开自定义插件索引，在「发现」添加同一行的索引。检查来源后安装 Always On，重新加载配置。两个语言版本共用同一插件名，只装一个。包内已有 DSH 插件时无须重复安装。
3. 选择 always-on，先说「查看 Always On 状态」。检查状态不会启动任务。新队列默认暂停。仅在明确派单、开启队列后才执行任务。

Choose one row. Extract the Mac ZIP and follow START-HERE.md to start the companion from the trusted Always-On directory. Reuse an existing binding. In DSH Web, enable Custom Plugin Index under experimental plugins, add the matching URL in Discover, verify the source, install Always On and reload the profile. Both languages use the same plugin ID. Skip installation if you installed the bundled DSH plugin already. Ask “Show Always On status” first. New queues start paused.

These are author-hosted feeds. The original index below keeps the Windows version pinned. Use a Mac index only on macOS.

## Windows · English

Use an existing trusted Always On checkout. With Python 3.11+ run these commands from its root. Skip binding if already bound to this checkout. Keep the server running. Installing this DSH bundle requires no Codex plugin.

~~~powershell
python -I -B plugins/always/skills/always/switch.py bind
python install.py
~~~

In DSH Web enable Custom Plugin Index under experimental plugins. Add the index URL above in Discover, review the pinned source and install **Always On**. Reload the profile. Select the always-on skill and ask “Show Always On status”. The host needs local command access. Tool use is subject to host approval. The plugin registers instructions and never starts workers on install.

## Windows · 中文

先在可信的公开版项目根目录执行上面两条命令。已绑定同一目录可跳过第一行。保持服务运行，无需安装 Codex 插件。不要在 DSH 的包缓存目录执行绑定。

打开 DSH Web 插件页，启用实验性「自定义插件索引」，在「发现」添加以下地址。核对固定提交后安装 Always On，重新加载配置。

~~~
https://woshidawenxi.github.io/always-on/dsh-index.json
~~~

选中 always-on 技能，先说「查询 Always On 的状态」。可用指令还有「显示 Always On 浮窗」「开启 Always On」「暂停 Always On」。宿主需要本地命令权限，按宿主规则确认调用。本节的旧版控制器仅供 Windows 使用。暂停阻止新领取，在途任务可收尾。

This is a self-published index. No model credentials are included. DSH host inference may consume quota. Execution needs an authorized runner. Remove via the plugin page or the command below. Removing the bundle does not stop the queue.

这是作者维护的索引。没有附带模型凭证。宿主推理可能消耗额度。队列需另接授权执行器。卸载不会停止队列。

~~~powershell
dsh plugin --profile web remove dsh-plugin-always-on
~~~
