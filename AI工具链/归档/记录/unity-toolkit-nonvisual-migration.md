# 按原包五层目录迁移 Unity 专项 AI 工具、规则和系统设计

- 任务 ID：unity-toolkit-nonvisual-migration
- 模式：direct
- 状态：done

## 完成情况

2026-12-01 按原包顶层组织重排发行版，迁移 5 个非 UI 专职 Agent、9 个非 UI skill、4 个命令、15 篇开发规范、6 篇架构设计、12 个系统主题和 4 个原项目案例。移出上一版的 UI 设计、PSD、界面还原内容。发布路径 D:/DevelopTools/UnityDevelopTool。目标 Unity 工程继续采用 Codex 原生项目级安装路径。上版任务档案逐字节保留，上一版工作目录另作可恢复备份。

## 验证记录

- [passed] 来源盘点与目录
  核对源 Git 工作副本 db645591a92e54e995efaa6b2965e927feaf7c53 及其未提交 workflow 版本、非视觉角色技能、15 项规则、结构/系统文档及四个案例。来源与 Unity 实现见适配说明和各层目录索引。正式发行根恰为五个目录；未发现视觉角色、PSD 工具或旧顶层文件夹。
- [passed] 工具与升级回归
  在最终发行位置 python -B -m unittest discover -s 脚手架/测试 共 27 项通过。验证普通与显式任务归档、文件保护、安装和 doctor、性能比较、用例解析、跨进程租约排队/续租/超时、知识检索、工程盘点、表转换等。另对实际首版临时快照完整升级并通过 doctor。
- [passed] Codex 项目适配
  9 份 SKILL.md 均通过 quick_validate；Codex app-server skills/list 在全新安装的临时工程发现 9 项 repo 技能；普通请求可见归档规则，看不到完整 workflow 的自动技能描述。5 份自定义 Agent 定义经 TOML 解析、必需字段检查和安装内容对比。本次验证未实际向模型付费派发五个角色任务。
- [passed] Unity 验证
  Unity 2021.3.53f1、Unity Test Framework 1.1.33，临时工程用迁移后的 unity-test 入口执行 MigratedTableTests.ReadsExportedTable。先实际导出 AT 表，再由 AssetDatabase 与 UnityConfigTable.Read 验证字段、稳定键 001、资源值及中文注释；1 项通过、0 失败。
- [passed] 现有工程与历史记录
  从 Caesar 只读识别 SVN、3 个启用场景、已声明与锁定包及 Luban 入口。仅执行最终安装器 --dry-run。历史档案迁移前后 SHA-256 一致。
- [not-applicable] 设备与业务范围
  本次交付为通用开发工具与工程手册；Android/iOS 真机、真实订单和 Caesar 游戏功能没有在此次任务中执行。

## 涉及文件

- README.md
- 快速启动指南.md
- 适配说明.md
- Codex适配.md
- Install-Codex.py
- Install-Codex.cmd
- AGENTS.md
- AI工具链/
- 脚手架/
- 开发规范/
- 设计文档/
- 系统设计/

## 后续事项

（无）

<!-- input-sha256: 77e2eac3db8228585a3ac65e15657d3e3b802c23440423d0fef29f5bf6a20568 -->
