---
name: unity-project-setup
description: 盘点或接入 Unity 工程。用户要求项目补档、补全系统档案或建立现有功能基线时，按项目实现补写规格、维护知识和系统导航。
---

# unity-project-setup

从项目根运行本技能 scripts/inspect_project.py --project .。读取 ProjectVersion、manifest/lock、启用场景与 VCS；报告中的“声明依赖”和“已锁定版本”需分别理解。再查工程指南中真正的配表、打包和测试入口。用户只要求盘点时给出结果。

盘点列出 manifest 中直接声明的非内置模块包，并保留测试、输入、Addressables 和 MCP 的锁定依赖线索。`projectFiles` 列出工程内 `Tables` 的配置和脚本；Unity 工程嵌在工作副本内时，也查看上一级的 `Tables`。团队指定了其他配表目录时传 `--table-dir "<目录>"`，可重复。脚本列表用于定位候选入口，须核对脚本的目标、输出位置和业务加载代码。打包入口按团队说明找构建脚本、CI 或 Editor 菜单。

用户说“为本项目做一次补档”时，按[项目补档方法](references/project-baseline.md)执行。从项目的功能入口盘点覆盖缺口，补齐有依据的行为规则、维护说明和导航。用户指定模块时按指定范围补，要求预览时先交付候选主题、差异及依据。

用户要求部署时从工具发行根执行 Install-Codex.cmd --project "<工程>" --dry-run 核对目标，再安装并用 --doctor 检查。部署保留原有项目约定。需要设置回复偏好时，仅记录用户主动指定的内容。迁移其他项目时替换场景、数据权威与版本管理来源；Caesar 的 Luban 和渠道宏仅作为实例。

交付包含工程版本、运行入口、适用平台、可用验证方法、已发现的团队规则以及材料缺口。区分已安装的包、正在运行的 Editor 和已连接的 MCP；不能由包名直接推出连接状态。
