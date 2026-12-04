# 按团队现有入口盘点工程，并在引入新做法前确认收益和成本

- 任务 ID：team-method-adoption-20261204
- 模式：direct
- 状态：done

## 完成情况

经用户通过 AskUserQuestion 确认，在发行根和安装指引写入团队采用规则。盘点新增团队直接依赖、同一工作副本内的相邻表目录和指定目录线索；知识检索支持显式指定的团队 Markdown 与 TXT。补全测试命令参数，构建、启动、性能手册按项目实际入口和基线取证。安装器补入上一版指纹，支持升级受管文件。业务项目仅作只读核验，现有 Luban 出表和 SVN 安装策略沿用。

## 验证记录

- [passed] 真实工程只读盘点与知识检索
  从安装后的技能盘点 SG2/UnityPro，返回 ../Tables/gen_json.bat；以 --source 检索 ../Tables/基本规则.txt，value_type 命中第 9 行。MiddleAge 盘点列出 Tables/导出数据表.bat、YooAsset 和 HybridCLR。没有运行项目的生成脚本。
- [passed] 干净安装、上一版升级、独立复装与自检
  在临时 Unity 2021.3.53f1 工程验证三次目标编译，回执均确认 Unity MCP、启动包及 ParrelSync 加载。两处受管副本与发行源一致，保留团队 AGENTS.md 和用户附加段落。独立复装没有待写文件，--doctor 返回 0，定制手册的升级冲突按预期保留原文。日志在 D:/Test/UnityDevelopTool-Evidence/team-adoption-9ed2a26d。
- [passed] 实际运行文档中的 Edit Mode 命令
  临时工程使用安装后的 UnityTools.ps1、匹配的 Editor、EditMode 和 StepProgressTests 筛选；运行器创建并领取 Project_clone_0，1 项通过。NUnit 原件 D:/Test/UnityDevelopTool-Evidence/team-adoption-9ed2a26d/results.xml。
- [passed] 工具回归
  最终代码全量 72/72 通过。首次回归与文档定稿交叠，同一 ParrelSync 安装用例有两个子场景未通过；文件定稿后完整重跑通过。日志 D:/Test/UnityDevelopTool-Evidence/team-adoption-9ed2a26d/regression-final.log。

## 涉及文件

- AGENTS.md
- AI工具链/Codex/project-guidance.md
- Install-Codex.py
- AI工具链/skills/unity-project-setup/SKILL.md
- AI工具链/skills/unity-project-setup/scripts/inspect_project.py
- AI工具链/skills/unity-knowledge-get/SKILL.md
- AI工具链/skills/unity-knowledge-get/scripts/find_notes.py
- AI工具链/skills/unity-perf-benchmark/SKILL.md
- 开发规范/build.md
- 开发规范/unity-模块模板顺序.md
- 设计文档/03-两阶段加载.md
- 脚手架/功能模块/README.md
- 脚手架/性能基准/README.md
- 脚手架/测试/test_capabilities.py
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/fixtures/guidance-before-svn.md

## 后续事项

（无）

<!-- input-sha256: 7a41a587dab0dd7dd0166025cc7c67c64ade9429eb894f3db2be1b9fe635c4c7 -->
