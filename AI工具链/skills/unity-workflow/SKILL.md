---
name: unity-workflow
description: 仅在用户明确要求用工作流处理 Unity 项目任务，或要求继续、查询此工作流时使用。支持从 PRD 到验收、规格增量和任务归档。
---

# Unity 项目工作流

以用户**本次的行动意图**为准。「用工作流实现每日奖励」或「用工作流继续昨天的存档迁移」进入本流程。单独选择 `$unity-workflow` 后根据用户给出的任务操作。讨论用法、引用命令、日志／源码里出现 `workflow`、说「别走工作流」或普通任务要求「做完归档」，都按原意直接处理。一次选用只对该任务生效。普通任务不创建工作流材料。仅当本次任务实际修改了项目程序代码，才在收尾时归档一次。

## 开始和恢复

当计划涉及并行修改，读在途任务的设计与规格增量，核对五种共享对象：对外方法/事件、持久化字段、配置表列、序列化资源键、跨模块所有者。记录冲突双方的路径、预期签名和解决方式；归档前再读正式规格，避免覆盖其他任务新确认的规则。

读取项目自己的 AGENTS.md、Unity 版本、测试／构建入口和相关实现。用项目归档规则允许的稳定任务 ID；继续已有任务时复用其 ID。仅规划、评审或状态查询时，直接交付所需材料或结论。需要建立实施迭代时执行 `task.py init --module <module> --subcategory <feature> --id <id>`，在 change/<module>/_tmp/ 保存阶段材料。每模块同时仅一个在途迭代。已有需求、设计、缺陷记录或测试方案可以直接引用，避免抄写。

| 阶段 | 具体作法 | 可按需保留的材料 |
| --- | --- | --- |
| PRD 与需求 | 有原始文档时提取玩家行为、边界和成功条件，标注来源和未决项。只有一句需求也可直接写成可核对的验收条件。 | `01-requirements.md` |
| 技术设计 | 对照现有场景、Prefab、脚本和数据入口，说明改动的数据流、生命周期、失败与兼容行为。涉及 SDK、平台或存档时写清适用平台和旧数据。 | `02-design.md` |
| 计划 | 把任务拆成能独立验证的步骤，落到实际文件／Unity Editor 操作及验收点。保留影响决策的依赖与回退方式。 | `03-plan.md` |
| 实施 | 从项目正常入口实现，遵守现有 Unity 资产与生成数据管线。用工作区实际采用的 `svn status/diff` 或 `git status/diff` 查看变更，分别识别原有用户改动。不自动提交、推送或部署。 | 状态可直接标在计划上 |
| 评审与验收 | 对照每个验收条件走相应的 Edit Mode、Play Mode 或真机路径。记录环境、输入、实测与证据；未执行项写清原因。 | `04-review-report.md` 或直接记在终态档案 |
| 规格与知识 | 有可观察行为变更且需要维护规格时，按下方方式对照现状和新规则。把会复用的接入要点、特殊存档或回归步骤写入 06 知识增量；归档合并到 knowledge/<module>.md。 | 07-spec-delta.md / 06-knowledge-update.md |
| 收尾 | 实际修改项目程序代码时，由主任务归档一次，记录原因、改动、影响和验证依据。部分完成、阻塞或取消也按实际改动判断。未改代码直接交付结果，无需附归档摘要。 | 项目统一任务档案 |

工作流内的 `--direct` 表示需求已清楚，直接从已有说明提炼验收条件并推进，可将设计和计划合在一页。它仍是用户选择的工作流，终态记录的 `mode` 为 `workflow`。普通直接执行用 `direct`。按用户授权推进；仅在缺少会改变结果的信息或超出授权时再询问。

用户在显式调用中指定 `--unattended` 时，利用已有需求连续执行可完成的步骤和验证。缺设备或账号就记录待测条件；遇到无法安全决定的产品问题则保存实际进展并收尾。该模式同样按实际代码改动决定归档。这些是给 Codex 的会话参数。查看在途任务状态时，直接答复查询结果并保留该任务的进行中状态。

## 辅助操作

需求不明确时可复用 [玩法探索](../unity-gameplay-discovery/SKILL.md)，渠道或存档契约需选型时复用 [技术设计](../unity-technical-design/SKILL.md)。对 PRD、设计、代码分别可选 unity-prd-reader、unity-plan-reviewer、unity-code-reviewer，玩法与实现可交给 unity-gameplay-designer、unity-systems-engineer。宿主允许委派且能提供独立价值时才分工，主任务负责交付。没有委派能力时按同一职责核对。验收用 [完成核验](../unity-verify-completion/SKILL.md)，知识沉淀用 [模块维护](../unity-knowledge-set/SKILL.md)。

以下是给 Codex 的操作名，可用「用工作流查看状态」「用工作流校验规格」或 `$unity-workflow status` 等方式提出。安装后的技能目录包含三层归档操作入口。Windows 上也可从项目根执行 `.\.unity-tools\UnityTools.ps1 workflow status --module <module>`，支持 init、status、validate、spec-diff 和明确复核后的 rebase。

| 操作 | 行为 |
| --- | --- |
| `init` / `plan` | 定位或创建任务 ID，init 建立原包六份标准材料，用旧子类最近的方案作为起点。按范围记录设计、计划或直接实施。 |
| `status` | `python "<技能目录>/scripts/workflow.py" status --module <module>` 查看当前迭代、版本和基线；结合用例结果说明还缺什么。文件存在只能说明有记录。 |
| `verify requirements\|design\|plan\|acceptance` | 按[评审与验收模板](references/stages.md)复核指定材料，给出具体问题、依据及未验证项。独立的只读评审直接在答复中交付结论和证据。 |
| `validate` / `spec-diff` | `python "<技能目录>/scripts/workflow.py" validate --module <module>` 检查规格，换成 `spec-diff` 显示有效变更前后的逐规则差异。spec-diff 只读；validate 失败时将原因记到工作材料。格式见[规格示例](references/specs.md)。 |
| `archive` | 本次任务实际修改项目程序代码时，使用项目的统一命令归档一次。 |

## 终态归档

需要归档时填写 UTF-8 JSON，放在临时文件里，把输出的 Markdown 视为归档结果。在项目根运行：

```text
python .unity-tools/task.py archive --input "<临时记录.json>"
```

从别处调用时，使用脚本的完整路径并加 `--project "<项目根目录>"`。维护工具包自身时使用 `AI工具链/归档/task.py`。各字段和验收示例见[终态模板](references/stages.md)。Unity 工程归档器将 _tmp 资料合入 change/<module>/<subcategory>/，更新三层版本索引，并自动更新有增量的 spec/<module>.md 与 knowledge/<module>.md。任务链接在其 tasks/<id>.md，需要保持工程只读时可加 `--store user`。按脚本输出核对实际路径。同一份记录可用原 ID 重试。已有终态记录后再恢复工作时，下一份记录使用新的关联 ID，并在摘要注明原 ID。
