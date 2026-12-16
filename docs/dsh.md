# Always On for DeepSeek Harness

[Always On](https://github.com/Woshidawenxi/always-on) · [Index / 插件索引](https://woshidawenxi.github.io/always-on/dsh-index.json) · [Noncommercial / 非商用](../LICENSE)

## English

Use an existing trusted Always On checkout. With Python 3.11+ run these commands from its root. Skip binding if already bound to this checkout. Keep the server running. Installing this DSH bundle requires no Codex plugin.

~~~powershell
python -I -B plugins/always/skills/always/switch.py bind
python install.py
~~~

In DSH Web enable Custom Plugin Index under experimental plugins. Add the index URL above in Discover, review the pinned source and install **Always On**. Reload the profile. Select the always-on skill and ask “Show Always On status”. The host needs local command access. Tool use is subject to host approval. The plugin registers instructions and never starts workers on install.

## 中文

先在可信的公开版项目根目录执行上面两条命令。已绑定同一目录可跳过第一行。保持服务运行，无需安装 Codex 插件。不要在 DSH 的包缓存目录执行绑定。

打开 DSH Web 插件页，启用实验性「自定义插件索引」，在「发现」添加以下地址。核对固定提交后安装 Always On，重新加载配置。

~~~
https://woshidawenxi.github.io/always-on/dsh-index.json
~~~

选中 always-on 技能，先说「查询 Always On 的状态」。可用指令还有「显示 Always On 浮窗」「开启 Always On」「暂停 Always On」。宿主需要本地命令权限，按宿主规则确认调用。桌面浮窗仅支持 Windows。暂停阻止新领取，在途任务可收尾。

This is a self-published index. No model credentials are included. DSH host inference may consume quota. Execution needs an authorized runner. Remove via the plugin page or the command below. Removing the bundle does not stop the queue.

这是作者维护的索引。没有附带模型凭证。宿主推理可能消耗额度。队列需另接授权执行器。卸载不会停止队列。

~~~powershell
dsh plugin --profile web remove dsh-plugin-always-on
~~~
