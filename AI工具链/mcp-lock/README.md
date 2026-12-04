# Unity Editor 会话协调

多个 Codex 会话共享一个 Editor 时，将本工具的协作租约用于会改变运行状态的验证。查询项目文件或跑独立工程副本时可各自工作。租约只协调遵守约定的调用者，Unity 的真实 Play 状态仍以该实例为准。

从已安装的项目根调用 `.unity-tools/UnityTools.ps1 editor-lease acquire --project . --task battle-regression --wait 30 --ttl 300`。返回 JSON 含该持有者的 token 与到期时间。其他会话按本机同一项目路径 FIFO 排队，超时返回 1。状态保存在本机用户数据目录的 SQLite 文件；可用统一的 --state-dir 指定本机其他路径。

| 操作 | 参数及行为 |
| --- | --- |
| status | 按项目返回持有任务、到期时间、上报状态与排队标签。 |
| renew | 持有者传 --token 和 --ttl 续租；过期后重新排队。 |
| report | 实际 Play 或 Stop 成功后，持有者传 --token 与 --state started 或 stopped。 |
| release | 测试完成或出错后，持有者传 --token 释放。进程异常退出时由租期回收。 |

拿到租约后先从 MCP 核对工程路径、场景、编译与 Play 状态。若进入时已经 Play 且归属未知，保持用户的会话，改用隔离副本或协调占用者；租约到期本身不授权停止已有 Play。只对自己启动且仍持有租约的会话执行 Stop。该工具不会自动操作 Unity、启动端口服务或同步源码。
