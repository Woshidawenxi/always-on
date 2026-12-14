# always-on

**[产品主页](https://woshidawenxi.github.io/always-on/zh.html)** · [快速开始](https://woshidawenxi.github.io/always-on/zh.html?mode=project&step=-1#start) · **[交互架构图](https://woshidawenxi.github.io/always-on/tour.html?lang=zh&mode=live)** · [English](README.md)

把需求放进本机队列。接好执行器，Agent 就能依次领取就绪任务，把结果写回看板。

## 用 Codex 安装

用 Codex 打开一个新目录，粘贴下面这段话。

```text
克隆 https://github.com/Woshidawenxi/always-on ，按 INSTALL.md 安装并验证，启动本地看板。保留空队列，先不开启模型执行和外部通知。
```

需要 Python 3.11 以上版本（含 3.11）和 Git。也可以直接在终端运行

```sh
git clone https://github.com/Woshidawenxi/always-on.git
cd always-on
python install.py
```

首次启动打开空的本机看板。需要执行任务时，先登录 Codex CLI，停止服务，再运行 `python install.py --codex`，逐项选择并确认。[安装和使用说明](INSTALL.md) · [仅限非商业使用](LICENSE)
