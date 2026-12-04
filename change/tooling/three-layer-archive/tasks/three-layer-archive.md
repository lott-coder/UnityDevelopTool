# 启用原包 change / spec / knowledge 三层归档

- 任务 ID：three-layer-archive
- 模式：direct
- 状态：done

## 完成情况

归档、初始化、规则校验、差异、知识更新、版本索引和旧档迁移已经接入发行工具与 Codex 安装器。普通任务可直接归档；完整 workflow 保持显式启动。

## 验证记录

- [passed] 工具回归
  37 项测试通过。包括原格式规则新增/修改/删除、工作区归属、知识章节更新和删除、跨模块编号、失败保留草稿、旧基线、并发、崩溃恢复、工作计划和迁移重试。
- [passed] 原包兼容
  在隔离 Unity 工程依次读取原目录 world/plot-house 与 world/inside-teleport 的 07-spec-delta.md，通过 Codex 安装后的助手实际 init、validate、archive，spec/world.md 含 R1–R5。该验证针对档案格式。
- [passed] 历史记录与升级
  发行工具已有 3 份历史档案迁入 change/legacy/imported/tasks/，三份文件的 SHA-256 与旧原件一致。首版与五层版临时安装副本分别升级，通过 doctor。
- [passed] 使用范围
  9 个技能通过结构校验。Caesar 工程只运行安装预演；没有修改其规则、数据或业务代码。

## 涉及文件

- AI工具链/归档/
- AI工具链/skills/unity-workflow/
- AI工具链/skills/unity-knowledge-get/
- AI工具链/skills/unity-knowledge-set/
- AI工具链/Codex/
- Install-Codex.py
- AGENTS.md
- README.md
- 开发规范/workflow-execution.md
- 脚手架/测试/
- change/
- spec/tooling.md
- knowledge/tooling.md

## 后续事项

（无）

<!-- input-sha256: 6cdeac327dbaba12302f5959783313384356829a421d147ba1d099b18a36e124 -->
