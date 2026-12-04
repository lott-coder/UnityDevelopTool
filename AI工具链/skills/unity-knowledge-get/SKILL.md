---
name: unity-knowledge-get
description: 按模块或关键词查找 Unity 工程既有规范、业务知识和历史任务，并核对其时效。
---

# unity-knowledge-get

先分辨用户在问当下行为、实现位置还是历史原因。已有明确路径就读相应章节。关键词可用本技能 scripts/find_notes.py：在项目根运行 python "<技能目录>/scripts/find_notes.py" --project . --query 战令；精确读取某份 Markdown 用 --file docs/模块.md；显式需要历史才加 --history。脚本也能配合 rg 使用。

用户或工程指引点名的团队说明可以用 `--source` 优先检索，接受项目相对或绝对路径，可重复指定 Markdown、TXT 或专门存放说明的目录。例如从 SG2 的 UnityPro 查配表约定，用 `--query value_type --source "../Tables/基本规则.txt"`。精确读取工程内部的 TXT 可用 `--file`；读取工程外文件时同时指定对应的 `--source`。TXT 支持 UTF-8、带 BOM 的 UTF-16 和 GB18030。

若知识文件沉淀较早，查实际符号、表源、项目版本或修订验证，在答复中注明冲突。先查 spec/<module>.md 的现行规则，knowledge/<module>.md 解释实现和已知边界，并与代码核对。若模块文件是索引，跟随链接打开对应的主题页，引用实际正文路径和行号；change/<module>/<subcategory>/ 仅解释当次决定。没有命中时说明查过的目录及下一处可能的数据源。交付项目相对路径、行号和支撑结论的原句或摘要。只读查询直接答复。查询发现已有知识或先前结论与项目实际行为不符时，先列出差异、依据和拟修正内容，再通过 AskUserQuestion（当前宿主的结构化提问工具）询问是否更新项目知识库。只有用户明确同意才写入更正。
