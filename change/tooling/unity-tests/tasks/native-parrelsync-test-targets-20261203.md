# Unity 验收限定为主 Editor Play 和原生 ParrelSync 副本

- 任务 ID：native-parrelsync-test-targets-20261203
- 模式：direct
- 状态：done

## 完成情况

此前首次运行需要人工创建副本，--direct 还可在任意独立工程执行测试。发行运行器现直接调用 ParrelSync，复用首个副本，协调并发创建与使用，并验证显式副本确实链接原工程。同步维护指引、验收技能及安装器的旧版升级识别。

## 验证记录

- [passed] 关闭的主工程首次创建与副本 PlayMode
  Unity 2021.3.53f1 / Windows，已安装入口从关闭的最小原工程调用插件创建 Game_clone_0，StartupDemoTests 两项通过，失败与跳过均为零。证据 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/parrelsync-20261203-142147/PlayMode-8m1i_m11/results.xml。
- [passed] 主 Editor 保持 Play，并发首次创建和复用
  精确选择本机 MCP 工程并取得租约。主 Editor 进入 Play 后并行发起两次 unity-test，仅创建一个 Game_clone_0，两次运行均在该副本得到一项通过、零失败、零跳过。play-after-clone.json 确认主 Editor 仍在 Play，之后停止并释放租约。同目录报告 PlayMode-lx6ujkpt/results.xml 和 PlayMode-gwywro45/results.xml。
- [passed] 安装、升级、重复安装与 doctor
  最小工程全新安装、复装及 --doctor 成功；上一发行版就地升级、再安装与 --doctor 均成功。核对安装后的运行器与发行源码一致，并用安装后的 PowerShell 入口执行实测。
- [passed] 发行工具回归
  python -B -m unittest discover -s 脚手架/测试 运行 53 项，全部通过。覆盖拒绝独立工程 --direct、无效副本识别、锁和等待、创建失败、目录链接延迟以及复用。

## 涉及文件

- AGENTS.md
- 脚手架/验收/run_unity_tests.py
- 脚手架/测试/test_runner_results.py
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- 脚手架/README.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: 7b1fcc17e86d2bc94c84886fe398d72577b33e73be8854e45184a4bffa51575f -->
