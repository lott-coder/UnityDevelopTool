# 现行规格及迭代增量

现行行为保存在 spec/<module>.md，维护经验在 knowledge/<module>.md。两者各自按维护主题判断，能独立定位或预期扩展到多条的内容，从首条起用 `## TOPIC <主题名>` 分组，模块入口链接到主题正文。计划阶段把已确定的变化写入 change/<module>/_tmp/07-spec-delta.md。每项用二级标题 ADDED、MODIFIED 或 REMOVED 和稳定编号 Rn，新增或修改必须写可复现的场景与“当/则”。

~~~markdown
## ADDED R1 — 跨重启保留领取记录
### 场景: 同日再次请求
- 当 玩家已领后冷启动，又在同一奖励日请求领取
- 则 奖励服务保留原领取记录和余额
~~~

先运行 workflow validate --module <module>，再运行 workflow spec-diff --module <module> 查看正式文档将发生的变化。校验失败会保留草稿。用户确认的行为通过终态 archive 合并；更新已有 R1 用 MODIFIED，撤销 R1 用 REMOVED。其他迭代若改变了基线，读现行规格、调整增量后调用 rebase。离线检查旧版 JSON 可用 --run <旧目录>；它不能发布到正式规格。
