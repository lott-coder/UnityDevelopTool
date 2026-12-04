# 导入工程时安装 MCP 并自动连接 Editor

- 任务 ID：auto-install-editor-mcp-20261203
- 模式：direct
- 状态：done

## 完成情况

将原来按需复制的 MCP 配置接入默认安装入口。本机嵌入包复用团队已有依赖，新工程校验上游 10.3.0 包后原子安装；Editor 编译后自动启动或复用本机 HTTP 服务。预检、独立复装和 doctor 识别受管包及运行环境。

## 验证记录

- [passed] 临时工程全新安装、缺 uv 与离线缓存、升级、幂等复装和 doctor
  空 PATH（保留系统命令）和空 Unity 缓存下从 OpenUPM 下载、校验包并安装私有 uvx，自检通过。另一临时工程从旧发行版安装升级，使用独立安装器重复安装无文件写入，打开并正常关闭 Editor 后 doctor 仍通过。
- [passed] Unity 2021.3.53f1 实际连接与 Play
  临时工程自动加入 8080 上已有服务。隔离原生 EditorPrefs，禁用插件全局自启动，普通 GUI Editor 打开 UDTMcpUpgrade1cd043f 后自动在 18433 冷启动，日志记录 Unity MCP connected，实例 hash 024cbff54a7668f9。定向查询活动场景、进入 Play、退出 Play 成功。
- [passed] 发行回归
  python -B -m unittest discover -s 脚手架/测试 共 51 项通过，包括 Git/SVN 排除、缺启动脚本的自检及修复、沿用既有依赖以及不兼容的已知版本保护。

## 涉及文件

- Install-Codex.py
- AI工具链/Codex/local_install.py
- AI工具链/Codex/mcp_install.py
- 脚手架/UnityMCP/Startup/package.json
- 脚手架/UnityMCP/Startup/Editor/McpStartup.cs
- 脚手架/UnityMCP/Startup/Editor/UnityDevelopTool.McpStartup.asmdef
- 脚手架/UnityMCP/README.md
- 脚手架/测试/test_project_integration.py
- README.md

## 后续事项

（无）

<!-- input-sha256: c0a97a0cb6f9e05f6cf35b0684c9cf6e3e44daecadc06918fe414cce24d01a2e -->
