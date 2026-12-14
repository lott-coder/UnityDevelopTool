# Codex 项目适配

**受管插件自检**　`--doctor` 和 `--dry-run` 离线核对受管 MCP、Pipeline 包的发行文件清单与 SHA-256，缺件标记 MISSING，本地修改标记 MODIFIED。两者都会使自检返回非零。复装仅补缺件，保留本地修改、额外文件以及团队提供的包。升级固定插件版本时，维护者在发行根用 `python -B AI工具链/Codex/generate_package_inventory.py` 刷新清单，加 `--check` 可核对。生成器复用校验过的 Pipeline 随包文件和 MCP 缓存，MCP 缓存缺失或校验失败时才请求固定版本。

发行目录按开发活动组织。安装器根据 [catalog.json](AI工具链/Codex/catalog.json) 把角色和技能部署到 Codex 本机支持的项目发现位置；项目工具仅供当前开发者在本机使用。安装器将受管规则写入 AGENTS.override.md，并要求先读取同目录的团队 AGENTS.md。已有 override 中的个人约定保留。

| 发行来源 | 安装到 Unity 工程 | 生效方式 |
| --- | --- | --- |
| AI工具链/agents/*.toml | .codex/agents/*.toml | 每个文件声明 name、description、developer_instructions；模型与实际权限随宿主。 |
| AI工具链/skills/<名称>/ | .agents/skills/<名称>/ | 专项技能可按任务选择；unity-workflow 单独配置 allow_implicit_invocation=false。 |
| AI工具链/Codex/project-guidance.md | 项目根 AGENTS.override.md 的受管段 | 普通任务收尾、工作流边界、角色协作与知识检索约定。 |
| AI工具链/归档、commands 启动器、mcp-lock | .unity-tools/ 中的脚本与说明 | 代码改动按项目规则归档，租约可单独查询。 |
| 脚手架、开发规范、设计文档、系统设计 | .unity-tools/ 下同名目录 | 手册、样例和工具可离开原下载目录使用。脚手架自身的回归测试留在发行包中。 |

安装器会识别目标工程通过 UPM、嵌入包或 Assets 导入的 ParrelSync。缺少插件时，从发行包离线安装到 `Packages/com.veriorpies.parrelsync`，保留团队的 manifest 并将本机包排除在版本控制之外。随包分发上游标签 1.5.3 的插件源码及许可证，该标签的 package.json 版本为 1.5.2。`--doctor` 检查本机包文件，复装可补齐缺失文件；团队在 manifest 声明的依赖由 Unity 解析。[上游版本](https://github.com/VeriorPies/ParrelSync/releases/tag/1.5.3)

安装、升级和独立复装都以目标工程的编译回执为成功条件。已打开的目标由其 Editor 在编辑模式解析包、刷新并请求脚本编译。关闭的目标由匹配版本的 Editor 批处理导入并编译，优先使用 `--editor`、`UNITY_EDITOR` 或 Unity Hub 记录。命令核对本次回执中的工程路径、Unity 版本、编译状态和插件加载结果。Unity 2021.3 的回执还须包含 `com.unity.pipeline` 的实际版本。`--compile-timeout` 以秒设置等待上限，默认 600 秒。编译错误、超时或缺少回执均返回非零；查看目标 Console 或命令给出的日志，修复后可复装。回执与批处理日志保存在目标工程的 `.unity-tools/compile/`。

每个工程的 UnityDevelopTool~ 包含独立复装和自检所需的安装器及发行文件。Git 使用仓库本机的 info/exclude，按工程相对路径排除工具、归档、已安装的角色和技能。SVN 使用当前用户配置中的 global-ignores，补齐 .agents、.codex、.unity-tools、AGENTS.override.md、UnityDevelopTool~。该配置对本机该用户的 SVN 工作副本生效。已被版本控制跟踪的工具目标会在安装前提示具体路径，团队的 .gitignore 和 svn:ignore 属性保持原样。无版本控制的工程使用同样的本机布局，日后接入 Git 或 SVN 时重新运行安装器。

安装到仓库后从工程根新开任务，尤其是 SVN 工作副本。示例：“用 unity-plan-reviewer 审查战令计划，找出会影响旧存档的假设”；“用 $unity-systematic-debugging 排查切场景时重复结算”。实际委派还取决于宿主是否开放子 Agent；未开放时可在主会话读取相应角色说明，按同一检查口径完成工作。命令映射是技能用法，未注册自定义斜杠菜单。

**升级与冲突。** 同内容重复安装保持文件不变。对已发布的标准文件和受管规则，匹配已知原文指纹后升级。其他同名不同内容在写入前列为冲突；保留定制版并比对合并。当前版本的受管 MCP 或 Pipeline 包缺少必需文件时，`--doctor` 报告待修复的包，复装从已校验的包补齐缺失文件并保留现有文件。`--doctor` 核对发行文件与目标路径，不执行 Unity。要移除时按安装清单移除工具自己的文件与受管段，历史档案由项目保管。

`--doctor` 将已登记模块的版本文件与总索引双向对账，检查模块索引 JSON、在途子分类、状态和子分类记录，并逐份核验任务正文是否存在、SHA-256 是否与回执一致。规格和知识索引中指向缺失模块文档的受管链接会报告错误，尚未链接的模块文档仅提示。跨模块任务可以只为次要模块发布规格或知识。新安装自动建立 `.unity-tools/LOCAL-ARCHIVE.md`，已有的本机标记沿用。升级旧版根目录归档时，先复制三层档案到 `.unity-tools/`，保留原件和已有任务 ID。

维护者发布新版前，从新版发行根运行 `python -B AI工具链/Codex/generate_upgrade_history.py --previous "<上一标准发行包的独立快照>"`，再以相同参数加 `--check` 验证。命令从旧发行文件生成路径对应的指纹，合并至 `AI工具链/Codex/upgrade-history.json`，保留历次兼容记录。输入使用改动前留存的标准发行包，团队工程里的定制副本由安装器按冲突处理。

**验收和归档。** 从项目根运行 `.\.unity-tools\UnityTools.ps1 workflow status --module <module>` 查看显式任务材料；`python .unity-tools/task.py archive --project . --input <UTF-8记录.json>` 在项目程序代码改动已通过 Play 验证和其他必需验收项后使用一次。导入的工程在 `.unity-tools/` 内维护 change、spec、knowledge。安装或升级会建立三层索引并导入旧档，原件保留。状态查询、单独调用 Agent 或专项 skill 都不自动开启完整工作流。
