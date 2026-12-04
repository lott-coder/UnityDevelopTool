# 可独立查阅或预计扩展的归档从首条起建立主题目录

- 任务 ID：archive-topic-directories-20261204
- 模式：direct
- 状态：done

## 完成情况

为单页与主题目录建立选择标准，将其写入发行包和安装工程的指引。归档器支持规格与知识独立选择布局，按模块检查编号、标题和基线。将 tooling 既有规格和维护知识按主题整理，保留原模块入口、规则编号及任务材料。安装器支持旧版升级和主题链接自检。

## 验证记录

- [passed] 发行包全量回归
  python -B -m unittest discover -s 脚手架/测试：70 项全部通过。覆盖首条分目录、原单页部分转入主题、旧增量路由、冲突回滚、预览、基线校验、重试、跨模块更新和已安装检索。
- [passed] 临时最小工程安装与兼容升级
  使用项目安装测试夹具替代 Unity 编译进程。用上一发行版本的受管文件和模板复原安装状态，验证从发行根升级、从 UnityDevelopTool~ 复装并执行 --doctor；另验证主题页缺失后自检准确报告路径。
- [passed] 现有正文与索引
  将拆分前 20 条规格、9 个知识章节与主题页逐段比对，核对正文和编号。8 个规格主题与 5 个知识主题均可从原模块路径访问，正式归档前再次核对索引。

## 涉及文件

- AGENTS.md
- README.md
- AI工具链/归档/格式.md
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-knowledge-get/SKILL.md
- AI工具链/skills/unity-knowledge-set/SKILL.md
- AI工具链/skills/unity-workflow/references/specs.md
- AI工具链/归档/archive_topics.py
- AI工具链/归档/archive_layers.py
- AI工具链/归档/archive_markdown.py
- AI工具链/归档/archive_store.py
- AI工具链/归档/task.py
- Install-Codex.py
- 脚手架/测试/test_three_layers.py
- 脚手架/测试/test_project_integration.py
- spec/tooling.md
- spec/tooling/归档.md
- spec/tooling/工程安装.md
- spec/tooling/Unity测试.md
- spec/tooling/配置表.md
- spec/tooling/两阶段启动.md
- spec/tooling/SVN提交.md
- spec/tooling/Prefab检查.md
- spec/tooling/性能基准.md
- knowledge/tooling.md
- knowledge/tooling/归档.md
- knowledge/tooling/工程安装.md
- knowledge/tooling/Unity测试.md
- knowledge/tooling/SVN提交.md
- knowledge/tooling/脚手架接入.md

## 后续事项

（无）

<!-- input-sha256: b802f4b94637ff7ee2ca4d3709336cccd6209bd3f9c6fecae002ff0748d0b51d -->
