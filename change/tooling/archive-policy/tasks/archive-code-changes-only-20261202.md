# 按项目程序代码改动统一归档规则并支持旧安装升级

- 任务 ID：archive-code-changes-only-20261202
- 模式：direct
- 状态：done

## 完成情况

发行模板、工作流和专项技能按本次实际代码改动决定是否归档。安装器识别上一版受管规则及发行文件的指纹，可将旧安装升级到新规则，保留团队自定义内容并对冲突报错。

## 验证记录

- [passed] 发行包与本机副本工具回归
  两个版本分别执行 unittest discover，各 37 项通过，含全新安装、重复安装、归档命令及冲突保护。安装测试先检查没有任务档案，再通过代码变更样例调用归档。
- [passed] 从旧版受管文件升级
  在两个隔离工程用各自的旧发行文件执行预演、升级、重复安装和 --doctor；原有自定义首尾文本保留，均未产生任务档案。对手改过的受管段，安装器在写入前报告冲突。
- [passed] Caesar 安装自检
  Caesar 本机版 Install-Codex.cmd --project . --doctor 返回 0。

## 涉及文件

- AI工具链/Codex/project-guidance.md
- AGENTS.md
- README.md
- Codex适配.md
- 适配说明.md
- 快速启动指南.md
- AI工具链/README.md
- AI工具链/Codex/项目工具.md.in
- AI工具链/commands/brainstorm-design.md
- AI工具链/commands/workflow.md
- 开发规范/README.md
- 开发规范/workflow-execution.md
- 开发规范/skill-agent-usage.md
- AI工具链/归档/格式.md
- AI工具链/skills/unity-workflow/SKILL.md
- AI工具链/skills/unity-knowledge-get/SKILL.md
- AI工具链/skills/unity-knowledge-set/SKILL.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- AI工具链/agents/unity-code-reviewer.toml
- AI工具链/agents/unity-prd-reader.toml
- AI工具链/agents/unity-plan-reviewer.toml
- AI工具链/agents/unity-gameplay-designer.toml
- AI工具链/agents/unity-systems-engineer.toml
- 脚手架/测试/test_project_integration.py
- Install-Codex.py
- spec/tooling.md

## 后续事项

（无）

<!-- input-sha256: 4ffb6fa4089c5d687e5d8d52a7bd6dc2668b92454859883dbd1df173d2eda892 -->
