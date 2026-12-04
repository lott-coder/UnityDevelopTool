# 两阶段启动示例

将本目录连同 `.meta` 文件复制到隔离工程的 `Assets/Examples/Startup/`。打开 `StartupDemo.unity` 并进入 Play。场景中的 Startup Demo 以账号 A 开始读取，Startup Consumer 在 Ready 通知之后读取完整快照。Console 的 `[Startup]` 行依次显示代次、账号、阶段和快照。

在 Play 中打开 Startup Demo 组件菜单。选择 **Demo → Fail current account load**，观察 Failed 与空快照；选择 **Retry current account**，观察新一代加载进入 Ready。选择 **Switch from slow A to B**，B 的快照先就绪，旧 A 回调返回后仍为 `save/B`。关闭再启用 Startup Consumer，会立即读到当前结果。

本地协程按帧模拟读取。接入真实系统时，将回调与启动时的代次关联，在持有状态的组件核对代次并发布已验证的数据。安装 Unity Test Framework 后，在 Play Mode Test Runner 运行 `StartupDemoTests` 可复验重试、晚订阅与切号。

已有启动链的工程可从实际读档、登录和界面入口复用下列用例。场景加载进度与账号数据就绪分别取证。

| 操作 | 从真实入口核对 |
| --- | --- |
| 延迟账号 A 的读取，切换到 B，等 B 就绪后再交付 A 的回调 | 当前账号、界面显示和存档写入目标都属于 B。 |
| 让首次读取失败，再用同一账号重试 | 失败期间依赖界面没有消费半成品，成功后读取本次完整数据。 |
| 读档完成后才打开依赖界面，再关闭并重开 | 两次打开都立即显示当前进度，后续一次变化只刷新一次。 |
