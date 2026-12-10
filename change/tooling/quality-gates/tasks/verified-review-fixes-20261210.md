# 修复 Unity 测试副本、工具复装和归档检查

- 任务 ID：verified-review-fixes-20261210
- 模式：direct
- 状态：done

## 完成情况

防止副本使用同版本的旧 MCP 启动包通过验收。主 Editor 已连接时复用本机缓存 CLI 创建首个副本。复装从校验过的分发包补齐受管 MCP 与 Pipeline 的缺件。自检解析模块索引并核对已有的登记字段，拆分旧归档页时保持相对链接目标。

## 验证记录

- [passed] 发行工具全量回归
  Python -B -m unittest discover -s 脚手架/测试，83 项通过。涵盖副本差异、缓存 CLI、复装、自检和归档链接。
- [passed] Unity 2021.3.53f1 临时工程安装、升级、独立复装及 doctor
  新装、旧版升级、独立复装以及修复缺件后的目标工程均完成脚本编译，并确认 MCP、MCP 启动包、ParrelSync 和 Pipeline 加载。doctor 准确报告 MCP 与 Pipeline 缺件，补齐后通过。证据 D:/Test/UnityDevelopTool-Evidence/verified-review-o3o6rjmp 和 D:/Test/UnityDevelopTool-Evidence/review-open-editor-86lrbzav/02-upgrade.log。
- [passed] Unity 正式测试入口领取副本
  EditMode 1 项通过。原工程仅更改启动包脚本后，清单相同的旧副本在运行前被拒绝。已打开的临时 Editor 配置本机 MCP 端口，测试进程 PATH 中移除独立 unity-mcp，缓存客户端创建副本并通过 2 项 PlayMode 测试。证据 D:/Test/UnityDevelopTool-Evidence/verified-review-o3o6rjmp/08-test-reject-old-clone.log 和 D:/Test/UnityDevelopTool-Evidence/review-fallback-mlegb7vr/02-open-editor-fallback-playmode.log。
- [passed] 升级指纹复核
  用 HEAD 的独立干净快照生成升级历史并执行 --check，随后在临时 Unity 工程从 HEAD 实装升级并通过 doctor。

## 涉及文件

- Install-Codex.py
- AI工具链/Codex/mcp_install.py
- 脚手架/UnityCLI/pipeline_install.py
- 脚手架/验收/run_unity_tests.py
- AI工具链/归档/archive_layers.py
- AI工具链/归档/archive_topics.py
- AI工具链/Codex/upgrade-history.json
- 脚手架/测试/test_runner_results.py
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/test_three_layers.py
- 脚手架/README.md
- Codex适配.md
- AI工具链/归档/格式.md

## 后续事项

（无）

<!-- input-sha256: 153fb2a3304170786f364153db55169fcc2d7cd345d586ddab2da9d7b986a7cd -->
