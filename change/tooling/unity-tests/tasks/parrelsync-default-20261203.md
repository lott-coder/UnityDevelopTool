# 自动测试默认使用 ParrelSync 副本，主 Editor 留给手测

- 任务 ID：parrelsync-default-20261203
- 模式：direct
- 状态：done

## 完成情况

将 unity-test 在原工程上的默认目标改为空闲副本，覆盖 PlayMode 和 EditMode。显式 --direct 供关闭的原工程或独立 CI 检出使用。保留指定副本和旧 --parrelsync 命令。同步安装指引、操作说明和文件升级识别。

## 验证记录

- [passed] 主 Editor 运行 Play 时从安装后的命令默认启动两项并行测试
  Windows / Unity 2021.3.53f1 / ParrelSync 1.5.3。临时原工程用 --direct 运行 HoldMainPlayWhileCloneRuns 并在 Play 内报告就绪；两个省略 --parrelsync 的调用分别使用 Upgrade_clone_0（OldCallbackCannotPublishAfterAccountSwitch）与 Upgrade_clone_1（FailedLoadCanRetryAndLateConsumerReadsCurrentSnapshot），各 1 项通过。两项均结束后主进程仍活跃，释放信号后主工程的 Play 断言通过。三个 results.xml 和日志位于 C:/Users/Administrator/AppData/Local/Temp/udt-default-clones-c62eb5a22f00416f8ad5696261aee3cf 下各工程的 Logs/unity-develop-tool。
- [passed] 临时 Unity 工程安装和更新
  临时工程从上版升级成功，复装和 --doctor 均通过。使用最终发行文件另建临时工程完成首次安装、重复安装和 --doctor，三次返回 0。
- [passed] 全量脚手架回归
  python -B -m unittest discover -s 脚手架/测试 共 50 项通过。新增 CLI 用例覆盖两种平台的默认路由、显式副本、旧参数、--direct 及空池或全忙时不会调用 Unity。

## 涉及文件

- 脚手架/验收/run_unity_tests.py
- 脚手架/测试/test_runner_results.py
- 脚手架/README.md
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: f2ecda0507fd77ca34f6d45eeab9ea74c75c5afad313b56ecf65652bc01d32f9 -->
