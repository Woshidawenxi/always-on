[![always-on · 你去忙，Agent 接着做。把需求放进同一个池子，Agent 按依赖领取任务。](docs/overview.png)](docs/result.png)

[English](README.en.md)　·　[快速开始](#第一次运行)　·　[运行原理](#状态如何流转)　·　[需求看板](docs/result.png)　·　[接入执行器](docs/harness.md)　·　[飞书配置](docs/feishu.md)　·　[隐私边界](SECURITY.md)

| 01　集中交代 | 02　连续执行 | 03　等你决定 |
| :--- | :--- | :--- |
| [![集中交代](docs/inbox.svg)](docs/result.png)<br>**一次交代多件事**<br>从网页、命令行或清单提交需求。每项都保留原话、前置条件和进度。 | [![连续执行](docs/sequence.svg)](docs/map.png)<br>**做完一项，再领下一项**<br>接好执行器，Agent 就会依次领取能做的任务。你不用守着对话框反复下指令。 | [![等你决定](docs/reply.svg)](docs/question.png)<br>**有事等你，其他照做**<br>需要你决定时，Agent 把问题留在原任务上，先做不受影响的事。答复后再检查能否继续。 |
| [看需求列表 ↗](docs/result.png) | [看任务顺序 ↗](docs/map.png) | [看待答复任务 ↗](docs/question.png) |

**Always Online**　/　0.3.0 RC1　·　Python 3.11+　·　Windows 已验证　·　[PolyForm Noncommercial 1.0.0](LICENSE) 限非商业使用

## 从活动记录找到一项任务

你去开会时，下一项工作还要等你回来安排吗？接好执行器，准备就绪的任务可以接着做。

| 未接入 always-on | 接入 always-on |
| :--- | :--- |
| ![未接入 always-on](docs/manual.svg) | ![接入 always-on](docs/queued.svg) |

**模拟示意**　两图用同一时段的两组虚构提交记录展示两种工作节奏。实际看板统计任务活动和用量。提交频率取决于任务、执行器和提交配置。

本机服务启动后，打开[活动](http://127.0.0.1:48765/projects#activity)，点年度热图中的一天，查看每小时的活动次数或 Token 用量。缺少用量记录时显示「未知」。

[查看活动页面示例](docs/activity.png)

在[需求列表](http://127.0.0.1:48765/projects#list)中按项目和状态查找，或在 [Scrum 看板](http://127.0.0.1:48765/projects#scrum)查看待开始、进行中、等待与复核、已结束与已拆分四列。点卡片上的前置关系，进入[全局依赖图](http://127.0.0.1:48765/projects#lineage)。箭头从前置任务指向后续任务。点节点可查看详情。


可选的 `board-labels.local.json` 按任务 ID 指定 `project`、`group`、`code` 和 `desc`。命令行也可通过 `--project` 和 `--group` 分组。本地标签优先。请勿提交个人配置和活动记录。

## 谁在执行任务

- `python -B -m always_on serve` 启动网页、事件调度与本地通知。网页输入由宿主核对。没有绑定宿主时，任务保留在队列，不会自动启动模型。手工任务若在队首，后面的低优先级示例不会越过它。
- 需要模型或脚本时，只给可信任务指定执行方式。见 [外部 Harness 和桌面接入](docs/harness.md)。一套队列共用暂停开关、优先级、前置依赖、阶段互斥和执行凭证。
- [飞书配置](docs/feishu.md) 支持本人绑定和预览。微信、飞书、邮件的集成代码均随包提供。外部服务、账号、机器人、收件人、授权和定时任务需自行配置。见 [通道与巡检](docs/operations.md)。
- 有到期事件或新任务时，调度器可以立即检查。空闲时最长等待 30 秒后重新查库。每 300 秒检查获准的开发清单。每小时宿主巡检是另行设置的兜底。本地等待不调用模型。网页每 5 秒刷新显示。

## 状态如何流转

从接收需求到写回结果，跟着一项任务走完七步。选择「本机运行」可以查看调度、执行和通知的细节。

[![从接收需求到写回结果，跟着一项任务走完七步。选择「本机运行」可以查看调度、执行和通知的细节。](docs/project.svg)](docs/project.svg)

> 下载并解压后，双击 [overview.html](overview.html) 即可离线体验。也可以单独打开 [七步演示](docs/tour.html) 或 [需求看板](docs/board.html#scrum)。看板使用虚构项目，支持中英文切换。

### 本机运行架构

[![本机运行架构](docs/runtime.svg)](docs/runtime.svg)

[通道与巡检配置](docs/operations.md)

## 凌晨一点进店，算哪天的客流？

店长想看每小时的进店人数，也要每天导出报表。我们用这条需求在真实队列里演练了一次。脚本提供了 4 组、16 项开发任务和模拟执行结果。

![门店客流系统的 Scrum 看板，日报待确认时，小时趋势图正在执行](docs/result.png)

| 同一时间 | 看板里的任务 | Agent 怎么处理 |
|---|---|---|
| 等答复 | FL-06 确认营业日 | 留下[具体问题](docs/question.png)，释放执行位 |
| 等前置 | FL-07 生成日报 | 营业日没定，先保留依赖 |
| 进行中 | FL-03 绘制客流趋势 | 每小时的人数已经有了，可以先画 |

![全局依赖图，箭头从前置任务指向后续](docs/map.png)

店长答复“归入前一营业日”。执行者重新领取并核实规则，完成 FL-06 后，FL-07 才能开工。这个区别能在看板上直接看到。

### 怎么让它持续干活？

1. **把想法放进去。** 用网页、命令行、开发清单或配置好的微信指令收需求。宿主或脚本提供拆分计划，队列保存原话和依赖。
2. **让代码守着队列。** 有变更就检查，空闲时超时再查。查库不用模型，也不用先给每一项设闹钟。
3. **把决定留给你。** 执行结果、检查点和问题保存在本机。默认本地收件，微信、飞书和邮件按需授权。

**运行条件**　电脑和服务要保持运行。自动干活需要接好宿主或执行器，关掉网页不影响后台。下面的离线示例只演示队列。

## 第一次运行

在解压后的项目根目录运行以下命令。巡检和进程识别需要 psutil。

```sh
python -m pip install -r requirements.txt
python -B -m always_on --adapter fixture serve --open
```

另开终端，在同一个目录用以下两条命令测试依赖顺序。为避免误执行，只有明确标记为 fixture 的命令行任务才交给离线示例。示例把英文转成大写，不调用模型。

```sh
python -B -m always_on --adapter fixture add "import visits" --request-id visits
python -B -m always_on --adapter fixture add "count visits" --after visits --request-id totals
python -B -m always_on inspect
```

在 [本机看板](http://127.0.0.1:48765/) 查看结果、运行诊断和依赖图，进入 [任务管理](http://127.0.0.1:48765/manage) 提交真实需求。关闭网页后服务仍需保持运行。Ctrl+C 停止前台服务。不要在同一组端口重复启动调度器。

各安装共用同一套核心源码，个人账户、服务配置、任务数据和专属授权由使用者保管。派单只提示宿主领取，渠道回执只记录投递状态。开发阶段与整项验收各自记录。

需要执行多个步骤时，可为前后任务指定不同的外部 Harness。依赖负责排序，受信适配器负责交接和验证文件。


## 数据与升级

默认使用项目目录下的 data。可用环境变量 ALWAYS_ON_CONFIG 指向仓库外的 JSON 文件，设置 data_dir 和 port。也可用 ALWAYS_ON_DATA_DIR 指定目录。所有服务应使用同一目录和端口设置。请在独立的个人设备上运行，本机接口不适合共享主机。

0.2 版的 work.db 与当前 queue.sqlite3 结构不同。保留旧工作区与回执，使用空目录启动新版。本版不自动迁移旧库，不继承旧版的推送授权。运行后请勿把工作目录整体发布。


## 核验与贡献

```sh
python -B -m unittest discover -s tests -v
python -B verify_sources.py
```

[发布检查清单](docs/release-checklist.md) · [安全与隐私](SECURITY.md) · [贡献说明](CONTRIBUTING.md)
