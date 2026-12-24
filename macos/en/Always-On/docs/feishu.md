# 给自己的飞书机器人绑定通知

always-on 默认只写本地收件箱。无需配置应用也能预览。测试和持续推送都需要单独启用。源码与示例不提供任何可用的机器人、收件人或授权。

```sh
python -B -m always_on feishu --test
```

## 1. 选择自己的应用

在可信任的个人电脑上安装[飞书官方 CLI](https://github.com/larksuite/cli)。需要机器人的单人发消息权限、查看应用自身信息的权限，且本人在可用范围内。仅支持创建人和当前所有者均为本人的飞书应用。无法确认所有者时停止，不会改发给群或默认联系人。

以下 `my-notifier` 是示例别名，替换为自己选的本机名称。别名不要填密钥、身份编号或联系方式。在仓库外保管配置。三种情况任选一种。

**新建应用**　先在本机终端运行以下命令，按官方提示授权。到飞书开发者后台确认自己创建的应用及其 App ID，再绑定。

```sh
lark-cli config init --new --name my-notifier --brand feishu
python -B -m always_on feishu --configure --profile my-notifier
```

**已有官方 CLI 配置**　直接用对应别名。

```sh
python -B -m always_on feishu --configure --profile my-notifier
```

**已有应用但尚未配置 CLI**　使用全新的配置名，在本人终端输入应用信息。密钥隐藏输入，通过标准输入交给官方 CLI。不要放进命令行参数、任务、聊天、截图或仓库。

```sh
python -B -m always_on feishu --configure --profile my-notifier --import-app
```

绑定流程要求输入本人应用的 App ID，用于核对 CLI 当前应用。确认所有者是本人后输入 `YES`。导入操作会先在官方 CLI 创建配置，取消 always-on 绑定不会撤销该配置。只在自己控制的终端操作。若 CLI 无法列出配置，先通过官方 CLI 完成配置，再走已有配置流程。可用 `ALWAYS_ON_LARK_CLI` 指定受信任的可执行文件绝对路径，Windows 使用原生 exe。

## 2. 检查与试发

```sh
python -B -m always_on feishu --check
python -B -m always_on feishu --test --send
python -B -m always_on feishu --status
```

`--check` 读取应用信息，不发消息。`--test --send` 在该工作区只尝试一次固定测试消息，事件编号为 0。`accepted` 表示获得飞书消息编号，阅读情况未知。`sending` 或 `review` 请先核对飞书已发记录，不要删库或换目录重试。状态列表为空表示没有本地投递记录。

## 3. 按需持续推送

在同一工作区先记录历史截止点，再启动独立进程。手动任务、网页和推送需使用相同的全局 `--home` 和 `--adapter` 参数，放在 `feishu` 之前。数据目录应位于仓库外部。

```sh
python -B -m always_on feishu --arm
python -B -m always_on feishu
python -B -m always_on feishu --send --watch
```

第一行跳过历史，重复运行保留原截止点。第二行只预览。第三行每 10 秒检查一次，每批最多 3 条。只处理最新的完成或待核实状态，仅发送事件编号、状态和固定的下一步。标题、输入、执行结果、日志与附件留在本机。仅发送一批时去掉 `--watch`。按 Ctrl+C 停止，暂停任务领取不会停止通知进程。

## 4. 数据与升级

每次尝试发送前都重新核对命名配置、应用和收件人。配置被替换或应用转让会停止发送。绑定表仅存配置别名和校验指纹，投递表保存去重键、状态、时间及消息编号。默认保存在当前数据目录下，和任务数据库一样都不能发布。官方 CLI 单独管理凭据。停用时关闭通知进程并在官方工具中撤销相应授权。
