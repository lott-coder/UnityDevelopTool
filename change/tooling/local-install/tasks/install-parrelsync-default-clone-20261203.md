# 脚手架为目标工程安装 ParrelSync，默认在副本验收

- 任务 ID：install-parrelsync-default-clone-20261203
- 模式：direct
- 状态：done

## 完成情况

发行包内置经固定摘要校验的上游插件。安装器识别已有的 UPM、嵌入包和 Assets 导入，仅为缺少插件的工程部署本机包。独立安装器支持复装和自检。自动测试和 MCP 交互验收统一默认副本，只有用户明确指定才使用主 Editor Play。并发继续按现有副本数量分配。

## 验证记录

- [passed] 新装、旧版升级、复装和独立自检
  最小工程 dry-run 无写入，全新安装后从 UnityDevelopTool~ 复装和 --doctor 均通过。已有上版工具的工程通过升级获得插件，团队 manifest 字节一致，复装无 INSTALL 项。
- [passed] Unity 2021.3.53f1 从已安装入口创建原生副本并运行 PlayMode
  安装后没有副本，首次执行 unity-test 创建 Game_clone_0。StartupDemoTests 2 项通过、0 失败、0 跳过，报告 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/parrelsync-install-20261203-143838/PlayMode-x8dwd0ls/results.xml。验收工程和副本已删除，Hub 最近工程无该条目。
- [passed] 安装和运行器回归
  python -B -m unittest discover -s 脚手架/测试，55 项全部通过。涵盖包来源复用、已有文件改动保护、缺件时只读诊断和复装修复、版本控制排除、首次副本复用及并发互斥。日志 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/parrelsync-install-20261203-143838/regression-final.log。

## 涉及文件

- Install-Codex.py
- AI工具链/Codex/parrelsync_install.py
- AI工具链/Codex/packages/ParrelSync-1.5.3.zip
- AGENTS.md
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- 脚手架/README.md
- Codex适配.md
- 脚手架/测试/test_project_integration.py

## 后续事项

（无）

<!-- input-sha256: 2bda16e8754e4566917d574d33769e894f4afd906b7b04f381d002a3e9de0e28 -->
