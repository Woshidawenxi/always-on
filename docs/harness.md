# 协同调用外部 Harness

队列只分派已就绪的任务。外部工具按别名注册在本机可信脚本目录。模型或任务输入不能指定任意路径。需要串行协作时，将前一项的任务编号设为下一项的前置。顺序依赖不会自动转发任务内容或前置结果。

在新目录启动 PowerShell 示例。将以下示例限定在独立测试工作区。执行脚本前先读 examples/runners 下两个示例。

~~~powershell
$env:ALWAYS_ON_RUNNERS = (Resolve-Path ./examples/runners).Path
python -B -m always_on --adapter external add "prepare" --runner draft --request-id first
python -B -m always_on --adapter external add "validate" --runner check --after first
python -B -m always_on --adapter external serve --open
~~~

脚本从标准输入读取仅含 prompt 的 JSON 对象，向标准输出写含非空 result 和可选 tokens 的对象。每项最多等待 600 秒。使用临时工作目录与有限环境变量，仍具有当前系统用户权限，切勿使用不可信脚本。需要跨任务传产物时，由受信适配器校验路径、来源和哈希。模型调用、外部副作用和费用须由使用者单独授权。

本机若已配置 Codex CLI，可将 add 与 serve 的适配器都设为 codex，使用临时只读模式。外部脚本和模型均默认关闭。work --once 只处理当前队首且已指定对应执行方式的任务。遇到不匹配的任务或相似需求，先由宿主核对。

## 桌面宿主

若使用桌面派单，请使用不带 --adapter 的 serve。仅在已有兼容 queue 命令时，在数据目录内手工创建 desktop-dispatch.json，包含 cli（可信程序绝对路径）、thread（本人授权的会话编号）、history（该会话日志路径）。宿主空闲时才提交领取请求。桌面程序、个人历史及授权不随包提供。仅已领取状态允许工作，执行后通过同一凭证核验结算。
