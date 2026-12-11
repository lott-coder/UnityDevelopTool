# Unity 开发工具

按原开发工具的五层目录发布。可以单独使用某个 Agent、专项 skill、技术规范或 Unity 脚手架。完整 workflow 只响应明确调用。普通任务与显式 workflow 改动 Unity 项目程序代码后，默认待编译完成，从受影响的实际入口进行 Play 验证。Play 和其他必需验收项全部通过后归档一次。

| 目录 | 内容 |
| --- | --- |
| [脚手架](脚手架/README.md) | 可运行的 C# 模块、性能采集与比较、Prefab 检查、Unity Test Runner 与工具回归测试。 |
| [开发规范](开发规范/README.md) | 工程实施、审核和交付约定，以及从七个 Unity 工程提炼的[属性与方法设计惯例](开发规范/Unity项目源码惯例.md)。 |
| [设计文档](设计文档/README.md) | 6 篇架构决策指南，从模块通信、两阶段启动到数据恢复和拆分。 |
| [系统设计](系统设计/README.md) | 通用系统设计、四个原案例的 Unity 演练，以及[七个 Unity 工程的源码案例](系统设计/20-Unity项目源码案例/README.md)。 |
| [AI工具链](AI工具链/README.md) | 5 个 Codex 自定义 Agent、10 个 skill、4 个命令映射、Editor 协作租约和独立归档。 |

## 在 Unity 项目中启用

~~~powershell
Set-Location 'D:\DevelopTools\UnityDevelopTool'
.\Install-Codex.cmd --project 'D:\UnityProject\Caesar' --dry-run
.\Install-Codex.cmd --project 'D:\UnityProject\Caesar'
.\Install-Codex.cmd --project 'D:\UnityProject\Caesar' --doctor
~~~

导入默认仅供本机使用。团队 `AGENTS.md` 由本机 `AGENTS.override.md` 引用，项目档案写入 `.unity-tools/`。工程内的 `UnityDevelopTool~` 保存独立安装副本。在工程根运行 `python UnityDevelopTool~/Install-Codex.py --project . --doctor` 可检查本机安装。

安装器为目标工程部署 Unity MCP、自动启动包和 ParrelSync，Unity 2021.3 同时补齐 Pipeline，Windows x64 自动准备 CLI 客户端。安装成功会返回本工程脚本编译和插件加载的回执。已打开的工程使用当前 Editor，关闭的工程使用匹配版本的 Unity 批处理。可用 `--editor` 指定 Unity 可执行文件。`--doctor` 检查安装文件和 Windows x64 客户端的命令支持。打开工程后 Editor 自动连接本机服务。可用 `unity-mcp instances` 核对工程名。[Unity MCP 和 CLI](脚手架/UnityMCP/README.md)

在 Codex 中从目标工程根开启新聊天。普通任务可以直接说“查一下旧档迁移规则”；完整流程明确使用 `$unity-workflow`。查询直接答复。代码改动记录进入 `change/<module>/<subcategory>/`，已确认的行为规则合并到 `spec/<module>.md`，可复用经验从 `knowledge/<module>.md` 进入。按功能可独立查阅或预计将扩展到多条的内容，从第一条起在模块目录内按主题归档，原模块文件作为索引。[三层归档操作与示例](AI工具链/归档/格式.md)。代码改动的档案需要保存在工程外时，使用用户目录归档。

[快速启动指南](快速启动指南.md) · [Codex 适配](Codex适配.md) · [逐项迁移对照](适配说明.md) · [三层归档验收](change/tooling/three-layer-archive/tasks/three-layer-archive.md) · [迁移前交付记录](change/legacy/imported/tasks/unity-toolkit-nonvisual-migration.md)
