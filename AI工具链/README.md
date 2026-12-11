# AI 工具链

## Agent

| 原角色 | Unity 角色 | 输入与交付 |
| --- | --- | --- |
| prd-reader | [unity-prd-reader](agents/unity-prd-reader.toml) | 原文需求 → FR、出处、AC、未决问题 |
| plan-reviewer | [unity-plan-reviewer](agents/unity-plan-reviewer.toml) | 需求/设计/计划 → 分歧、阻断和复验条件 |
| code-reviewer | [unity-code-reviewer](agents/unity-code-reviewer.toml) | 代码差异 → 位置、触发条件、影响、修复方向 |
| roblox-experience-designer | [unity-gameplay-designer](agents/unity-gameplay-designer.toml) | 玩家循环 → 经济演算、可衡量假设和试验 |
| roblox-systems-scripter | [unity-systems-engineer](agents/unity-systems-engineer.toml) | 工程入口 → 状态所有者、实现及验证 |

## Skill

| 原技能 | Unity 技能 | 用途 |
| --- | --- | --- |
| roblox-ui-design · SG3 PSD 拼 UI | [unity-ui-design](skills/unity-ui-design/SKILL.md) | 依据需求、设计稿、参考图或已有界面搭建与验收 UGUI Prefab |
| brainstorm-design | [unity-gameplay-discovery](skills/unity-gameplay-discovery/SKILL.md) | 比较玩家规则和可观察目标 |
| brainstorm-develop | [unity-technical-design](skills/unity-technical-design/SKILL.md) | 比较实现、兼容、工期和回退 |
| knowledge-get | [unity-knowledge-get](skills/unity-knowledge-get/SKILL.md) | 按路径/关键词查当前知识，按需纳入历史 |
| knowledge-set | [unity-knowledge-set](skills/unity-knowledge-set/SKILL.md) | 预览或更新模块文档和索引 |
| perf-benchmark | [unity-perf-benchmark](skills/unity-perf-benchmark/SKILL.md) | 采样、比较、解释噪声与退化 |
| project-setup | [unity-project-setup](skills/unity-project-setup/SKILL.md) | 盘点与接入工程，按业务系统补建项目档案 |
| systematic-debugging | [unity-systematic-debugging](skills/unity-systematic-debugging/SKILL.md) | 定位、对照、验证假设、修复后复测 |
| verification-before-completion | [unity-verify-completion](skills/unity-verify-completion/SKILL.md) | 按结论取证，标记覆盖与待测 |
| workflow | [unity-workflow](skills/unity-workflow/SKILL.md) | 唯一的完整工作流入口，显式启动 |

## 调用与收尾

[玩法探索](commands/brainstorm-design.md) · [技术设计](commands/brainstorm-develop.md) · [接入项目](commands/setup.md) · [完整工作流](commands/workflow.md)。这些命令可以用自然语言或对应的 Codex 技能选择。

有独立复核需要时，将任务目标、已有决策、实际输入路径和验收问题交给相应 Agent；由主任务汇总结论，实际修改项目程序代码时统一[归档](归档/格式.md)一次。多会话使用同一 Editor 时参阅[协作租约](mcp-lock/README.md)。安装以 [Codex 清单](Codex/catalog.json) 为准。
