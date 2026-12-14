# 通道与巡检

## 本机配置

一台机器每一套服务使用独立的数据目录、HTTP 端口和 UDP 端口段。config.local.json 中的相对目录按该文件所在目录解析。site.local.json 位于代码根目录，单独管理安装权限。以下均为示例，文件不随包提供。

```json
{"data_dir":"data","port":48765,"email_enabled":false}
```

```json
{"udp":48766,"automation":false,"wechat":false,"annotations":false,"session_usage":false}
```

UDP 起始端口用于事件调度，后两位依次给微信通知和接收，下一位用于执行记录服务。各实例应避免重叠。不要直接复制他人的 site.local.json、配置、会话或数据目录。

## 调度与宿主

启动服务后用 `python -B -m always_on check` 同步并检查。要自动巡检，在已授权的宿主内按每 60 分钟配置 [队列指令](../plugin/skills/task-queue/SKILL.md)，工作目录为此项目根目录。宿主执行 `python -B -X utf8 app/heartbeat_check.py --run`，它能尝试恢复缺失的服务。只有核验当次授权、额度和任务后才可使用返回的 ticket。没有候选无需启动工作。配置文件中的 poll_minutes 是历史字段，不会安装或改变宿主定时任务。

- 调度器可独立运行 `python -B app/event_scheduler.py serve`。此时网页用 `python -B app/server.py` 单独启动。Windows 下 app/launch.ps1 可启动这组独立服务。不要和集成 serve 同时使用。
- 工作流遵循共享任务库。已取消的直接、间接前置都需核对替代证据。收尾时只处理在途。按问题编号答复，回答不会自动解除暂停、绕过依赖或视作验收。
- 数据目录中可选的 project-bindings.json 用于核准开发清单的分组和签名，managed-workers.json 用于明确授权的本地作业。不要加载从陌生来源取得的配置。额外进度与资料目录需显式指向本人受信工作区。

## 通知

本地收件箱只记录事件。飞书单通道配置见 [本人绑定](feishu.md)。全渠道协作请单独设置以下依赖，同一个事件避免同时启用两条飞书发送路径。

1. 微信需要本人已有的本地网关和接收钩子。显式设置 site.local.json 的 wechat 为 true，并设置 wechat_dir 为该网关的绝对路径。wechat_intake.py 读取 state/queue-intake 下经本人钩子校验的指令文件，成功后消费。wechat_notices.py 每 10 秒处理待发记录。该扩展可发送结果摘要、已配置的可见回复及附件，启用前请检查来源及收件人。
2. 全渠道流程需本人已有飞书 CLI 命名配置。将 owner_profile 设置为该名称，在 config.local.json 填写 email_recipient 并开启 email_enabled。先启动队列和通知服务，执行 `python -B app/owner_channels.py init` 记录当前事件水位，再用 check 校验应用所有者与邮箱指纹。不要导入旧回执库。
3. 宿主用 app/owner_channels.py collect 和 status 查看变化。只处理有证据的进展、阻塞或明确决策问题。用 sync 加事件编号，从标准输入提供经过脱敏的摘要。微信出站和飞书回执各自保存。邮件需要宿主已获授权的邮件工具核验已发、领取待发项、发送并登记真实消息编号。单独开启 email_enabled 不会安装邮件客户端。结果不明先查证，不盲重试。
4. 只读查看记录用网页 /records。会话导入、工具候选归档、本机上下文报告仅按本机授权使用。生成的文件、状态、附件和日志均属私有数据。
