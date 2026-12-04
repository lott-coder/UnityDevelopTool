# 脚手架提供 Unity MCP 和 CLI 本机配置

- 任务 ID：unity-mcp-cli-20261203
- 模式：direct
- 状态：done

## 完成情况

为接入现有 Editor 的 Codex 和命令行提供匹配的包版本、HTTP 地址和实例选择入口；Windows 批处理可按工程选择 Unity.exe。安装器识别上一发行版原件，已有工程可升级。

## 验证记录

- [passed] 全新安装、升级、重复安装和自检
  两个临时 Git Unity 工程分别从空工程、上一发行版安装。核对五个配置与说明文件的一致性，独立副本复装无写入，--doctor 返回 0，git status 仅列工程版本文件。
- [passed] Codex 与 Unity MCP 连接
  隔离的 CODEX_HOME 读取 TOML 并显示 streamable_http 地址。用该地址完成 MCP 握手，列出 49 个工具，包含 manage_scene。UPM 配置与运行工程的 OpenUPM 包 10.3.0 一致。
- [passed] CLI 实例选择和 Editor 版本
  设置 PowerShell 会话参数后按两个实例的 hash 分别调用 scene active，得到当前场景及各自不同的根对象计数。unity.cmd -version 返回 2021.3.53f1，缺 UNITY_EDITOR 返回 2。
- [passed] 发行包回归
  python -B -m unittest discover -s 脚手架/测试，48 项通过。

## 涉及文件

- 脚手架/UnityMCP/manifest.fragment.json
- 脚手架/UnityMCP/codex-mcp.toml
- 脚手架/UnityMCP/Set-UnityMcpCli.ps1
- 脚手架/UnityMCP/unity.cmd
- 脚手架/UnityMCP/README.md
- 脚手架/README.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: f836b5482eeb227445eae46eadf78f6ed1e6a14bc71a2d5c852c9ad5dd827a64 -->
