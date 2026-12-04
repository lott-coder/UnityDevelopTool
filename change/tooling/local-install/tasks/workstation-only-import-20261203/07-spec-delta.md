## MODIFIED R8 — 项目导入使用本机独立安装与归档
### 场景: 首次导入 Unity 工程
- 当 从发行包向目标 Unity 工程安装开发工具
- 则 团队 AGENTS.md 保留原文。本机 AGENTS.override.md 引用团队约定，.unity-tools 持有归档标记及三层档案，UnityDevelopTool~ 内的独立安装副本支持复装和 --doctor。

### 场景: 在版本控制工作副本导入
- 当 目标工程位于 Git 或 SVN 工作副本
- 则 Git 使用本机 info/exclude 排除工程内的安装路径，SVN 在当前用户的 global-ignores 中保留原有模式并补齐工具名称。已受版本控制的工具目标报告冲突。工程的共享忽略规则与已跟踪文件保持原样，--dry-run 与 --doctor 不改动安装内容或用户配置。

### 场景: 升级和查阅本机档案
- 当 工程原有根目录三层归档，或已使用 .unity-tools/LOCAL-ARCHIVE.md
- 则 首次切换时复制旧三层档案并保留原件。已有本机标记与个性化指引沿用，归档、自检、旧工作流回执查询及模块知识检索使用本机档案。

### 场景: 索引无法解析或结构错误
- 当 已安装文件齐备但所选归档根的 change/versions.json 无效、模块或任务字段结构不符
- 则 doctor 以非零退出并定位索引，保留原文件。
