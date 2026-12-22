# Always On · 一键开启，Agent 接着干。

**[产品主页 ↗](https://woshidawenxi.github.io/always-on/zh.html)**　·　**[交互架构图 ↗](https://woshidawenxi.github.io/always-on/tour.html?lang=zh&mode=live)**

[![你选 Agent，队列接着跑。 macOS / Windows · 7 CLI](docs/hero-zh.png)](https://woshidawenxi.github.io/always-on/zh.html)

**always-on** 是给 Codex CLI 等编程 Agent 用的本地任务队列。装好 Codex 插件、接上执行器，点一下 macOS / Windows 桌面开关，Agent 就会做完一项再领下一项。遇到需要你拍板的问题，它会保存进度，先做不依赖这个答案的任务。

**Codex · Claude Code · Cursor Agent · CodeBuddy · Antigravity · Kimi Code · DeepSeek Harness**

WorkBuddy 使用 CodeBuddy CLI。每款工具需单独登录并有可用额度。 本轮在 Mac 实测 Codex、Claude Code（DeepSeek Flash）、CodeBuddy、Antigravity 和 DeepSeek Harness。Windows 新版未复测。

## 从同一个仓库运行桌面版

在克隆目录中，macOS 运行 `./start.command --codex-plugin`，Windows 运行 `.\desktop.cmd --codex-plugin`。两个入口都调用 `install.py`。已有插件时直接运行不带参数的启动文件。准备 Python 3.11+ 和 pip，Windows 需带 Tk。安装会创建独立环境，并使用当前用户目录中的桌面队列。首次启动为暂停状态。

在对话里说「检查 Always On 支持的 CLI」，选择需要的工具，再说「交给 Codex 计算 23 减 8 加 4，开启队列并核对结果」。只有通过插件明确派给 Agent 的新需求自动执行。普通看板录入仍沿用原版流程。登录和模型额度由各家提供。程序不导入个人对话或外部记忆。请保持桌面服务运行。

## [Codex 插件 · macOS / Windows 桌面开关](plugin/GUIDE.md)

安装插件并接好执行器后，点桌面开关，或在 Codex 中选择 always 技能，说「开启 Always On」。

**隐藏**只收起浮窗，队列继续运行。**暂停**会停止领取新任务，正在执行的任务可以收尾。

**完成热力图**　点开浮窗的三点菜单，查看最近 7 天每小时完成的任务数。数据来自本地队列，不代表 GitHub 提交数或模型用量。

<img src="docs/widget.png" width="250" alt="Codex 插件 · macOS / Windows 桌面开关">


[WorkBuddy](plugins/always/README.md) · [DeepSeek Harness](docs/dsh.md)

[![always-on · 你去忙，Agent 接着做。把需求放进同一个池子，Agent 按依赖领取任务。](docs/overview.png)](https://woshidawenxi.github.io/always-on/zh.html)

| 01　集中交代 | 02　连续执行 | 03　等你决定 |
| :--- | :--- | :--- |
| ![集中交代](docs/inbox.svg)<br>**一次交代多件事**<br>从网页、命令行或清单提交需求。每项都保留原话、前置条件和进度。 | ![连续执行](docs/sequence.svg)<br>**做完一项，再领下一项**<br>接好执行器，Agent 就会依次领取能做的任务。你不用守着对话框反复下指令。 | ![等你决定](docs/reply.svg)<br>**有事等你，其他照做**<br>需要你决定时，Agent 把问题留在原任务上，先做不受影响的事。答复后再检查能否继续。 |

**Always On**　/　0.3.0-rc.5　·　Python 3.11+　·　Windows 新版待实机复测　·　[PolyForm Noncommercial 1.0.0](LICENSE) 限非商业使用

## 用 Codex 启动本地看板

只想先看看需求池？用 Codex 打开一个新目录，粘贴下面这段话。它会启动本地看板，桌面插件需按上方指南另装。

```text
克隆 https://github.com/Woshidawenxi/always-on
按 INSTALL.md 安装并验证，启动本地看板。
保留空队列，先不开启模型执行和外部通知。
```

需要 Python 3.11 以上版本（含 3.11）和 Git。也可以直接在终端运行

```sh
git clone https://github.com/Woshidawenxi/always-on.git
cd always-on
python install.py
```

首次启动打开空的本机看板，默认只收任务。登录 Codex CLI 后，停止服务，再运行 `python install.py --codex`，即可逐项授权只读任务。修改仓库和提交代码需要另接有写权限的执行器。[安装和使用说明](INSTALL.md) · [English](README.md)

## 从活动记录找到一项任务

你去开会时，下一项工作还要等你回来安排吗？接好执行器，准备就绪的任务可以接着做。

| 未接入 always-on | 接入 always-on |
| :--- | :--- |
| ![未接入 always-on](docs/manual.svg) | ![接入 always-on](docs/queued.svg) |

**模拟示意**　两图用同一时段的两组虚构提交记录展示两种工作节奏。实际看板统计任务活动和用量。提交频率取决于任务、执行器和提交配置。

本机服务启动后，打开活动，点年度热图中的一天，查看每小时的活动次数或 Token 用量。缺少用量记录时显示「未知」。

![活动页面与每小时执行次数](docs/activity.png)

在需求列表中按项目和状态查找，或在 Scrum 看板查看待开始、进行中、等待与复核、已结束与已拆分四列。点卡片上的前置关系，进入全局依赖图。箭头从前置任务指向后续任务。点节点可查看详情。

可选的 `board-labels.local.json` 按任务 ID 指定 `project`、`group`、`code` 和 `desc`。命令行也可通过 `--project` 和 `--group` 分组。本地标签优先。请勿提交个人配置和活动记录。

## 谁在执行任务

- `python -B -m always_on serve` 启动网页、事件调度与本地通知。网页输入由宿主核对。没有绑定宿主时，任务保留在队列，不会自动启动模型。手工任务若在队首，后面的低优先级示例不会越过它。
- 需要模型或脚本时，只给可信任务指定执行方式。见 [外部 Harness 和桌面接入](docs/harness.md)。一套队列共用暂停开关、优先级、前置依赖、阶段互斥和执行凭证。
- [飞书配置](docs/feishu.md) 支持本人绑定和预览。微信、飞书、邮件的集成代码均随包提供。外部服务、账号、机器人、收件人、授权和定时任务需自行配置。见 [通道与巡检](docs/operations.md)。
- 有到期事件或新任务时，调度器可以立即检查。空闲时最长等待 30 秒后重新查库。每 300 秒检查获准的开发清单。每小时宿主巡检是另行设置的兜底。本地等待不调用模型。网页每 5 秒刷新显示。

## 状态如何流转

从接收需求到写回结果，跟着一项任务走完七步。选择「本机运行」可以查看调度、执行和通知的细节。

[![从接收需求到写回结果，跟着一项任务走完七步。选择「本机运行」可以查看调度、执行和通知的细节。](docs/project.svg)](https://woshidawenxi.github.io/always-on/zh.html#architecture)

> 下载 ZIP 并解压，双击 `docs/zh.html` 即可离线体验七步演示和需求看板。看板使用虚构项目。

### 本机运行架构

[![本机运行架构](docs/runtime.svg)](https://woshidawenxi.github.io/always-on/tour.html?lang=zh&mode=live)

[通道与巡检配置](docs/operations.md)

## 凌晨一点进店，算哪天的客流？

店长想看每小时的进店人数，也要每天导出报表。我们用这条需求在真实队列里演练了一次。脚本提供了 4 组、16 项开发任务和模拟执行结果。

![门店客流系统的 Scrum 看板，日报待确认时，小时趋势图正在执行](docs/result.png)

| 同一时间 | 看板里的任务 | Agent 怎么处理 |
|---|---|---|
| 等答复 | FL-06 确认营业日 | 留下具体问题，释放执行位 |
| 等前置 | FL-07 生成日报 | 营业日没定，先保留依赖 |
| 进行中 | FL-03 绘制客流趋势 | 每小时的人数已经有了，可以先画 |

![全局依赖图，箭头从前置任务指向后续](docs/map.png)

![FL-06 等待店长确认跨夜客流归属](docs/question.png)

店长答复“归入前一营业日”。执行者重新领取并核实规则，完成 FL-06 后，FL-07 才能开工。这个区别能在看板上直接看到。

### 怎么让它持续干活？

1. **把想法放进去。** 用网页、命令行、开发清单或配置好的微信指令收需求。宿主或脚本提供拆分计划，队列保存原话和依赖。
2. **让代码守着队列。** 有变更就检查，空闲时超时再查。查库不用模型，也不用先给每一项设闹钟。
3. **把决定留给你。** 执行结果、检查点和问题保存在本机。默认本地收件，微信、飞书和邮件按需授权。

**运行条件**　电脑和服务要保持运行。自动干活需要接好宿主或执行器，关掉网页不影响后台。下面的离线示例只演示队列。

## 离线验证任务顺序

请先停止前台服务。在新克隆的项目目录中运行以下命令，示例使用独立数据目录。

```sh
python install.py --check
python -B -m always_on --home data/offline-demo --adapter fixture serve --open
```

另开终端，在同一个目录用以下两条命令测试依赖顺序。为避免误执行，只有明确标记为 fixture 的命令行任务才交给离线示例。示例把英文转成大写，不调用模型。

```sh
python -B -m always_on --home data/offline-demo --adapter fixture add "import visits" --request-id visits
python -B -m always_on --home data/offline-demo --adapter fixture add "count visits" --after visits --request-id totals
python -B -m always_on --home data/offline-demo inspect
```

在本机看板查看结果、运行诊断和依赖图。验证完成后按 Ctrl+C 停止示例服务，再按照上方的安装说明启动自己的队列。

各安装共用同一套核心源码，个人账户、服务配置、任务数据和专属授权由使用者保管。派单只提示宿主领取，渠道回执只记录投递状态。开发阶段与整项验收各自记录。

需要执行多个步骤时，可为前后任务指定不同的外部 Harness。依赖负责排序，受信适配器负责交接和验证文件。

## 数据与升级

默认使用项目目录下的 data。可用环境变量 ALWAYS_ON_CONFIG 指向仓库外的 JSON 文件，设置 data_dir 和 port。也可用 ALWAYS_ON_DATA_DIR 指定目录。所有服务应使用同一目录和端口设置。请在独立的个人设备上运行，本机接口不适合共享主机。

0.2 版的 work.db 与当前 queue.sqlite3 结构不同。保留旧工作区与回执，使用空目录启动新版。本版不自动迁移旧库，不继承旧版的推送授权。运行后请勿把工作目录整体发布。

## 核验与贡献

请先激活项目虚拟环境，再运行测试。

```sh
python -B -m unittest discover -s tests -v
python -B tools/verify_sources.py
```

[发布检查清单](docs/release-checklist.md) · [安全与隐私](.github/SECURITY.md) · [贡献说明](.github/CONTRIBUTING.md)

## 首次启动与通知设置

在宿主对话中说「设置 Always On」即可检查七款 CLI 和三个通知通道。可以全部跳过。安装和登录按你的选择进行，不会切换任务执行器。WorkBuddy 执行任务需要 CodeBuddy CLI。

- 微信直接显示独立二维码。扫码后向机器人发送窗口里的短码，系统只回复本人核验消息。
- 飞书自动准备官方 CLI，授权后核对应用归属，向本人发测试消息并按编号回查。
- Gmail 优先复用宿主连接。独立后台需要发行方提供 Google OAuth 应用，宿主回执不能开启后台邮件。
- 测试通过后，只有明确选择开启的渠道才推送后续事件编号和状态。默认不开启。
