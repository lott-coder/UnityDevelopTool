# 核验测试副本依赖与归档回执，统一工程维护入口并生成升级指纹

- 任务 ID：release-validation-20261204
- 模式：direct
- 状态：done

## 完成情况

经用户通过 AskUserQuestion 确认，将五项改入发行工具。运行器在独占领取空闲副本后按 JSON 内容核对两份 UPM 清单，并与安装器共用系统锁判断。自检从登记索引反查模块文件、任务正文和 SHA-256。安装后的 PowerShell 启动器转发至同工程独立安装器。历史兼容指纹转存到 JSON，发版从标准旧发行快照生成并检查。

## 验证记录

- [passed] 目标工程编译、升级及定制保护
  Unity 2021.3.53f1 两个临时工程验证新装、从上一版升级、独立复装。对应目标回执逐次确认编译通过及 MCP、自动启动包和 ParrelSync 已加载。启动器默认工程、显式工程、两个子命令的帮助均通过；Windows PowerShell 5.1 自检也通过。自动升级保留本机附加段，定制手册触发冲突。证据 D:/Test/UnityDevelopTool-Evidence/release-tools-elo1_bnb。
- [passed] 副本版本与残留锁
  安装后的 unity-test 在 Upgrade_clone_0 首次 EditMode 1/1。只在该临时副本加入 team.example 后，运行器返回 2 并列出 manifest.json 和包名，未启动测试或多建副本。恢复清单后保留无人持有的 UnityLockfile，同一副本再次 EditMode 1/1。回归另覆盖带锁、缺失清单、锁定包差异及过期候选与可用候选并存。
- [passed] 归档损坏与历史兼容性
  隔离样本的有效回执通过；正文改动触发 SHA-256 错误；删除正文及已登记模块的 version.json 后一次报告两个缺失路径。改动前发行包的 25 份正文校验通过，迁移前 156 个不同历史指纹全部保留。生成器重复执行及 --check 通过。
- [passed] 完整工具回归
  最终全量 77/77 通过。回归期间一个临时文件读回遇到 Windows 权限占用，切换到测试套件已有的有界 I/O 重试后重新执行全套。日志 D:/Test/UnityDevelopTool-Evidence/release-tools-elo1_bnb/regression-verified.log。

## 涉及文件

- 脚手架/验收/run_unity_tests.py
- AI工具链/Codex/install_compile.py
- AI工具链/归档/archive_layers.py
- AI工具链/commands/UnityTools.ps1
- Install-Codex.py
- AI工具链/Codex/upgrade-history.json
- AI工具链/Codex/generate_upgrade_history.py
- Codex适配.md
- 脚手架/README.md
- AI工具链/Codex/项目工具.md.in
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/test_runner_results.py

## 后续事项

（无）

<!-- input-sha256: b8ab3b3b284d394b68f519b1774d25faeb23fd7f839cb1e056a13b65f15e5728 -->
