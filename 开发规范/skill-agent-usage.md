# Agent 与技能路由

提炼 PRD 找 unity-prd-reader，玩法与经济选型找 unity-gameplay-designer，接口/生命周期实现找 unity-systems-engineer，审计划和审代码分别找 unity-plan-reviewer、unity-code-reviewer。将任务范围、读写权限、输入路径、预期返回物交代清楚。由主任务汇总结论，实际修改项目程序代码时统一归档一次。

## 工程检查

技能可单独使用。例如先用 unity-knowledge-get 查周期契约，再用 unity-technical-design 比较迁移；这两个操作均不启用完整 workflow。宿主允许委派且需要独立意见时才派角色。
