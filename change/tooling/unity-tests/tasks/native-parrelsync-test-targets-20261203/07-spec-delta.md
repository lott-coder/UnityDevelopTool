## MODIFIED R11 — 主 Editor Play 与 ParrelSync 副本验收
### 场景: 选择目标
- 当 在目标工程的主 Editor 验证场景
- 则 直接进入 Play，共享实例先按工程路径协调租约；自动化 EditMode 和 PlayMode 用例通过 unity-test 在该工程的 ParrelSync 副本运行。
### 场景: 首次自动测试
- 当 向 unity-test 提供已安装 ParrelSync 的原工程，尚无副本
- 则 直接调用 ParrelSync 的创建入口。主 Editor 打开时使用精确匹配工程的本机 MCP 连接，关闭时由匹配版本的 Editor 以批处理创建。并行首次调用串行创建，确认标记与共享目录就绪后才启动副本测试。
### 场景: 重复和并行验收
- 当 已有副本，或显式指定该工程的某个副本
- 则 仅领取与原工程共享 Assets 和 ProjectSettings 的有效空闲副本，结果独立记录，退出时释放占用。全部占用时按 --clone-wait 等待，超时报告占用。旧的 --direct 对独立工程返回错误。
