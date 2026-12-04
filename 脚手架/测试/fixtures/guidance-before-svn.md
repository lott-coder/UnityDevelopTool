<!-- unity-develop-tool:begin v1 -->
## 本机独立安装

若工程根有 AGENTS.md，先读取并遵循其中的团队约定，再应用本文件的本机规则。工具只供当前开发者在本机使用。提交项目改动时排除本机的 AGENTS.override.md、UnityDevelopTool~、.unity-tools 以及本工具安装的角色和技能。归档路径 change、spec、knowledge 均相对于 .unity-tools。命令仍从工程根使用 --project .，自检可运行 `python UnityDevelopTool~/Install-Codex.py --project . --doctor`。

## Unity 任务的执行与收尾

1. 默认直接完成当前任务。仅当**当前用户明确要求执行 Unity workflow**（例如 `$unity-workflow` 或「对这个需求走完整工作流」），才读取并使用项目根的 `.agents/skills/unity-workflow/SKILL.md`。询问工作流是什么、评审它的文档、引用示例、请求归档、任务规模大或风险高，都按普通任务处理。用户明确停止工作流时按最新指示收尾。普通任务不初始化阶段目录，不生成计划或规格增量模板。
2. 仅当本次任务实际修改了项目程序代码，才执行以下验收与归档约定。普通任务和显式 workflow 均适用，本条优先于专项技能与工作流材料中的收尾示例。纯查询、只读审查、仅修改文档或约束、安装或使用本机工具等未改代码的任务，无需 Play 验证、建档或附归档摘要。
   - Unity Editor 验收默认使用目标工程的 ParrelSync 副本。通过 MCP 交互验证时按副本路径选择实例。仅当用户在当前任务中明确指定使用主 Editor Play 时，才选择主实例并取得协作租约。自动测试从原工程运行 `unity-test --project .`，领取已有空闲副本。副本缺少或全部占用时自动增加副本，各测试独立运行。显式指定某个副本时只使用该副本。等目标 Unity 工程编译完成后进入 Play，走受影响的实际入口，逐项核对验收条件。
   - 用户明确确认当前改动已自测通过时，记录结果来源和覆盖场景。立即停止本任务自行启动且仍持有租约的共享 Play，或结束本任务的独立 Play。取消已覆盖场景的重复验证，只补测其余必需项。
   - 归档前逐项核对验收条件、实际结果和证据。行为变化校验规格增量，显式 workflow 按原步骤校验在途材料。Play 验证及其他必需验收项全部通过后，按第 3 条归档一次。部分完成、阻塞或取消且尚未满足验收条件时，保留已有证据和待办，暂缓归档。
3. 需要归档时，按 `.unity-tools/archive-format.md` 生成一份 UTF-8 JSON（可用系统临时目录）。从项目根执行 `python .unity-tools/task.py archive --input <JSON文件> --project .`。Windows 也可执行 `& .\.unity-tools\UnityTools.ps1 archive --input <JSON文件> --project .`。按实际执行方式填 direct 或 workflow，以业务域填 module、以功能填 subcategory，声明 behavior_changed。成功后确认命令返回的 `change/<module>/<subcategory>/tasks/<id>.md` 存在，并在交付回复中链接它。复用同一任务 ID 重试。使用真实结果和证据，待测项写明缺的条件。归档面向项目维护者，记录程序改了什么、为何修改、影响范围及验证依据。不录入凭据或完整玩家数据。
4. 代码已改、用户要求将档案保存在工程外时，在同一归档命令加 `--store user`，按项目隔离保存在用户数据目录。如应归档但当前禁止写盘，在交付答复中保留同样的归档摘要（ID、目标、结果、验证、待办）并标明未落盘；后续获得写入许可时可用同一 ID 保存。工具失败时先修复可恢复的问题，仍失败则保留摘要并报告。归档本身不启动 workflow，也不触发另一次归档。
5. 沿用同一任务已选的模式，「继续」不另开档；新任务从默认模式重新判断。行为变更必须附 ADDED/MODIFIED/REMOVED Rn 规格增量，收尾校验并合入 spec/<module>.md；可复用经验用知识章节增量合入 knowledge/<module>.md。规格和知识库只收录已证实的程序行为与维护知识。显式迭代使用 change/<module>/_tmp/。历史 change 解释过去，判定当前规则以 spec 为准。

已初始化的显式迭代在未改程序代码时结束，运行 `workflow close-draft --module <模块> --id <任务ID>`，保留设计草稿并释放模块。

6. 工程所需的专项 skill 可单独使用。玩法需求与技术设计、知识查询与更新、根因调查、完成前验证、性能基准和工程盘点，都不自动升级为 workflow。需要独立意见且当前宿主允许时，用 .codex/agents 中的专职角色；子任务将证据返回主任务，由主任务按第 2 条收尾。
7. 依任务读取 .unity-tools/开发规范、设计文档和系统设计中的相关文件。对共享 Editor 的 Play/Stop 使用协作租约，先确认目标实例和当前 Play 所有者。安装手册与工具索引见 .unity-tools/README.md。
8. 查询发现已有知识或先前结论与项目实际行为不符时，先列出差异、依据和拟修正内容，再通过 AskUserQuestion（当前宿主的结构化提问工具）询问是否更新项目知识库。只有用户明确同意才写入更正。
9. 用户要求查看 C# 等项目源码时，默认在当前 Codex 聊天的右侧文件面板打开原文件并定位到相关行。若原生标签报 `File is not text`，用右侧内置浏览器只读显示磁盘原文件，核对文件路径和目标行后再交付。

