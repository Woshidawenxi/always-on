---
name: always-on-feishu
description: 预览 always-on 任务通知，指导本人在本机绑定飞书应用，按明确授权测试或推送后续任务状态。
---

在有 always_on.py 和 app/feishu.py 的项目根目录操作。所有命令使用用户指定且位于仓库外的同一工作区。若指定了全局参数，在 feishu 之前传入相同的 --home 和 --adapter。禁止读取其他队列或猜测收件人。

1. 用 `python -B -m always_on feishu --test` 离线预览。只需要预览时到此为止。
2. 用户要配置时，引导本人按 docs/feishu.md 在本机终端操作。新建应用走官方 CLI，已有命名配置使用 `python -B -m always_on feishu --configure --profile my-notifier`，已有应用但尚无配置时加 `--import-app`。my-notifier 是示例别名。身份信息和密钥只能由本人在隐藏输入提示中填写，禁止索取、抄录或打印。配置后使用 `python -B -m always_on feishu --check`，核对失败即停止。
3. 仅当用户明确要求试发，执行一次 `python -B -m always_on feishu --test --send`。用 `python -B -m always_on feishu --status` 核对事件 0。accepted 表示获得消息编号，未知是否已读。sending 或 review 先核对已发记录，不删库、不换目录、不盲重发。
4. 仅在用户另行明确授权持续推送时运行 `python -B -m always_on feishu --arm`，然后 `python -B -m always_on feishu` 预览。用 `python -B -m always_on feishu --send --watch` 持续处理新变化，停止进程即可停止推送。只处理事件编号、完成或待核实状态及固定下一步，不转发任务正文、结果、日志或附件。
5. 发生错误只报告类别和下一步。测试授权不涵盖持续发送、变更其他渠道或发布项目。

