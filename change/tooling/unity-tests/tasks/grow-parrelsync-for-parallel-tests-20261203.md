# 并发测试自动增建 ParrelSync 副本并同步三个工程

- 任务 ID：grow-parrelsync-for-parallel-tests-20261203
- 模式：direct
- 状态：done

## 完成情况

原工程的测试调用在副本都忙时自动扩容。运行器在项目分配锁内复查空闲副本、调用原生插件并领取副本，执行测试期间仅持有该副本的锁。显式指定副本时保留原来的限时等待。同步发行指引、升级指纹，以及 Caesar、SG 和 NPL2 的本机安装。

## 验证记录

- [passed] 真实 Unity 并发验收：主 Editor 打开和关闭两种路径
  Windows / Unity 2021.3.53f1。打开主 Editor 并从零并发调用两次，分别从 MCP 创建和领取 Game_clone_0 与 Game_clone_1。关闭主 Editor、保留一份空闲副本后再次并发，一项复用已有副本、另一项通过批处理新增副本。两次均无 --clone-wait，两用例在退出 Play 前相互确认对方位于不同副本。两组四次执行均通过，无失败或跳过。路径及 XML 清单 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/parallel-clones-20261203-144754/parallel-results.json。测试工程和副本已清理。
- [passed] 安装、升级与回归
  最小工程新装、旧版升级、独立复装及 --doctor 通过。python -B -m unittest discover -s 脚手架/测试 运行 57 项全部通过，包括三路同时领取、释放后复用、已有 Editor 占用及显式指定副本。
- [passed] 三个指定工程同步
  逐个安装到 D:/UnityProject/Caesar、SG、NPL2。各工程的独立复装均无 INSTALL 项，--doctor 和已安装 unity-test --help 均成功。.unity-tools 与 UnityDevelopTool~ 内的运行器字节均与发行文件一致，并核对受管指引、原本机前言、团队 AGENTS.md 及包清单。实测报告 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/parallel-clones-20261203-144754/sync-results.json。

## 涉及文件

- 脚手架/验收/run_unity_tests.py
- 脚手架/测试/test_runner_results.py
- Install-Codex.py
- AGENTS.md
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- 脚手架/README.md

## 后续事项

（无）

<!-- input-sha256: 7fef35f46f5e3bf54f8ee5604136247c84620536cc448045d7909df6a31378c6 -->
