# Unity 工程默认仅本机独立导入

- 任务 ID：workstation-only-import-20261203
- 模式：direct
- 状态：done

## 完成情况

在本机 override 加载团队约定，部署可独立复装与自检的安装副本，将工程档案放入 .unity-tools。根据 Git 或 SVN 工作副本配置本机忽略，保留项目规则与已发布的旧档案，原有工作流查询和知识检索能定位本机归档。

## 验证记录

- [passed] Git 状态和本机独立安装
  隔离 Git 工程新装、从 UnityDevelopTool~ 复装、--doctor 均通过。团队 AGENTS.md 保持原文，工具不出现在未跟踪清单，.codex/team.toml 仍可见。强制暂存的 override 被检测。含空格、方括号的嵌套工程亦验证通过。
- [passed] SVN 真实工作副本
  用本机 TortoiseSVN 的 Subversion 客户端库创建临时版本库并检出，在隔离用户配置下新装、从本机副本复装及自检。svn_client_status5 返回 .agents、.codex、.unity-tools、AGENTS.override.md 和 UnityDevelopTool~ 均为 ignored；Assets、ProjectSettings 仍为 unversioned。Caesar 原工程仅作安装预演。
- [passed] 回归和兼容
  python -B -m unittest discover -s 脚手架/测试 共 48 项通过，覆盖旧版归档与知识迁移、工作流回执查询、配置保留和冲突保护。
- [passed] 临时 Unity 工程 Play Mode
  从 SVN 临时工程已安装的脚手架入口使用 Unity 2021.3.53f1 运行 StartupDemoTests，2 项通过、0 失败、0 跳过。

## 涉及文件

- Install-Codex.py
- AI工具链/Codex/local_install.py
- AI工具链/Codex/project-guidance.md
- AI工具链/Codex/项目工具.md.in
- AI工具链/归档/task.py
- AI工具链/skills/unity-workflow/scripts/workflow.py
- AI工具链/skills/unity-knowledge-get/scripts/find_notes.py
- 脚手架/测试/test_project_integration.py
- AGENTS.md
- README.md
- Codex适配.md
- 快速启动指南.md

## 后续事项

（无）

<!-- input-sha256: 0a7fb2c3a777abc1e71feaa58fb6e760c087358f5b74af60ab942c2456403fb4 -->
