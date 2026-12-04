# 多个测试会话自动领取 ParrelSync 副本

- 任务 ID：parrelsync-play-tests-20261203
- 模式：direct
- 状态：done

## 完成情况

为批量 Play Mode 验证增加按原工程发现和独占空闲副本的入口，避免多个会话手动选择同一个副本。同步更新验收说明、脚手架用法与旧版安装文件的升级识别。

## 验证记录

- [passed] 两个会话使用同一原工程并行运行真实 Play Mode 测试
  Windows，Unity 2021.3.53f1，Test Framework 1.1.33，ParrelSync 1.5.3。在临时 Sample 工程由 ClonesManager 创建两个副本。OldCallbackCannotPublishAfterAccountSwitch 使用 Sample_clone_0，FailedLoadCanRetryAndLateConsumerReadsCurrentSnapshot 使用 Sample_clone_1，各自 XML 为 1 passed、0 failed、0 skipped。临时证据位于 %TEMP%/udt-parrel-1796268349790/Sample_clone_0/Logs/unity-develop-tool/PlayMode-65fbgmtb 与 Sample_clone_1/Logs/unity-develop-tool/PlayMode-eg1zg0ix。
- [passed] 发行版安装、重复安装、旧文件升级、doctor 及安装后的命令
  临时工程执行安装、重复安装、自检，随后在临时工程还原三个原版文件，再次升级与自检均返回 0。安装后的 UnityTools.ps1 unity-test 按 StartupDemoTests 运行，2 项通过。
- [passed] 脚手架全量回归
  python -B -m unittest discover -s 脚手架/测试 共 45 项通过。新增回归覆盖副本归属、空池、并发互斥、异常释放与等待空闲。

## 涉及文件

- 脚手架/验收/run_unity_tests.py
- 脚手架/测试/test_runner_results.py
- 脚手架/README.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: 7e307684d83a68fee0be56e7ede06ba020b8d4f98e428d29c87e49605e8f3d43 -->
