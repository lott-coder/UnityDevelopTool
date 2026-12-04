# Unity 项目代码改动通过 Play 和其他必需验收后归档

- 任务 ID：play-before-archive-20261203
- 模式：direct
- 状态：done

## 完成情况

将 Caesar 的 Play 验证、自测采信和暂缓归档条件纳入发行包的工程指引。安装器识别上一版正式指引和六份受管文件，可将规则交付到现有工程并保留团队自定义内容。

## 验证记录

- [passed] 临时工程新装、旧版升级、复装及自检
  分别验证新工程 AGENTS.md 和既有工程 AGENTS.override.md。安装后的受管段包含编译后 Play、自测采信、补测与暂缓归档规则，重复安装和 --doctor 均成功，旧版工程的自定义首尾文本保留。
- [passed] 发行工具回归
  python -B -m unittest discover -s 脚手架/测试，45 项全部通过。
- [passed] Unity 2021.3.53f1 临时工程 Play Mode
  升级后的临时工程使用随包 unity-test 执行 StartupDemoTests，2 项通过，失败和跳过均为 0。覆盖两阶段启动的重试、切号和快照验证。

## 涉及文件

- AI工具链/Codex/project-guidance.md
- AGENTS.md
- 开发规范/workflow-execution.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- AI工具链/skills/unity-workflow/references/stages.md
- AI工具链/归档/格式.md
- 系统设计/19-GM与Play验证.md
- AI工具链/Codex/项目工具.md.in
- README.md
- 快速启动指南.md
- Codex适配.md
- Install-Codex.py
- 脚手架/测试/test_project_integration.py

## 后续事项

（无）

<!-- input-sha256: e6e94cf18cbb64a4e2a9a877167d7fb97f7b1fd3bb37c220b0bcf5536d057259 -->
