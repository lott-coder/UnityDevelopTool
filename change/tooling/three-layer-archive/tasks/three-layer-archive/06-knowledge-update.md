## UPSERT 分层职责与入口
AI工具链/归档/task.py 是发行入口，安装后使用 .unity-tools/task.py。archive_layers.py 管理模块、子分类、工作材料和版本；archive_markdown.py 解析原格式 Rn 增量与知识章节；archive_store.py 负责项目锁、写前日志和原子发布。查询当前规则先查 spec，维护方法查 knowledge，当时的范围、证据和遗留问题查 change。

## UPSERT 升级与证据检查
在隔离工程运行 Install-Codex.cmd --project <目录>，再用 --doctor 核对文件和三层索引。migrate 将旧报告按原字节保存到 change/legacy/imported/tasks/，保留原件。旧报告本身不能证明某条业务规格仍有效。检查一次迁移可比较 SHA-256、change/versions.json 及子类版本数，重复迁移不应新增版本。

## UPSERT 验证与中断恢复
python -B -m unittest discover -s 脚手架/测试 可覆盖直接归档、在途迭代、原格式 Markdown、跨模块整批校验、知识合并、并发和恢复。用 status 查看在途状态，validate 检查，spec-diff 预览。归档中断先运行 recover；若报外部修改，保留现场、对照日志和现行文件核对冲突，再重试。未完成任务中的提案保留在 change。
