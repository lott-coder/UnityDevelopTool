## TOPIC 归档
## UPSERT 主题目录的维护入口
从 spec/<module>.md 或 knowledge/<module>.md 的索引打开正文。首次收录可预见会扩展的内容，在相应增量中先写 `## TOPIC <主题名>`，再写规则编号或知识章节。沿用已有条目时，按模块内的编号或章节名定位。archive_topics.py 负责主题归属与模块基线，archive_markdown.py 合并页内正文。若 validate 提示基线改变，用 status 核对当前版本和主题页，再复核工作材料并 rebase。
