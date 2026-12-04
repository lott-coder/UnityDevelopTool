# Unity MCP 和 CLI 配置

安装脚手架时自动为目标工程部署 MCP for Unity 10.3.0。打开工程后即可通过本机 MCP 服务连接 Editor。以下命令在发行目录执行。[MCP for Unity 上游项目](https://github.com/CoplayDev/unity-mcp)

## 1. 连接 Editor

```powershell
.\Install-Codex.cmd --project 'D:\UnityProject\MyGame'
```

安装命令等待目标工程编译通过，并确认 Unity MCP、自动启动包和 ParrelSync 已加载。Unity 2021.3 还会自动接入 Pipeline 并回读包版本。成功时输出本次编译回执路径。工程已打开时保持编辑模式；工程关闭时自动选择匹配版本的 Editor，也可通过 `--editor` 指定。打开该工程后， Editor 启动包会复用正在监听的本机服务，或启动服务后连接。默认地址为 `http://127.0.0.1:8080`。普通批处理测试跳过自动连接，专用批处理 Editor 可设置 `UNITY_MCP_ALLOW_BATCH=1`。若本机曾显式选择其他传输方式，可在 **Window → MCP for Unity** 切回 **HTTP Local** 后重开工程。

新工程使用本机嵌入包。安装器优先读取 Unity 缓存，缺包时从 OpenUPM 下载并校验 SHA-256。已有工程声明或嵌入的 MCP 包沿用原来源，启动包使用 10.3.0 的 Editor API。工具目录和受管包目录均加入本机版控排除。Unity 解析依赖时可能更新工程的 `Packages/packages-lock.json`。首次启动服务需要 uv 和可用的 Python 包源，系统缺少 uv 时安装器通过 Python 的 venv 和 pip 将其装入 `.unity-tools/mcp-venv`。

用安装命令加 `--dry-run` 预览，加 `--doctor` 检查安装文件。实时连接状态可从下方 CLI 或 Codex 的 Unity 实例列表核对。

## 2. 配置 Codex

把模板中的服务段合入本机 Codex 的 `~/.codex/config.toml`（自定义 `CODEX_HOME` 时使用其下的 `config.toml`）。若已有同名段，核对其中的 URL 即可。也可以通过以下命令登记同一地址，再用 `get` 核对。新开 Codex 会话后，在 Unity MCP 工具中选择目标实例并读取活动场景。[Codex TOML 模板](codex-mcp.toml)

```powershell
codex mcp add unityMCP --url http://127.0.0.1:8080/mcp
codex mcp get unityMCP
```

## 3. 用 CLI 核对目标工程

从装有脚手架的工程根目录运行以下命令。若终端还没有 `unity-mcp`，可用 `uv tool install --python 3.12 "mcpforunityserver==10.3.0"` 安装独立 CLI，再用 `uv tool update-shell` 更新终端路径。脚本设置当前 PowerShell 会话的连接参数。

```powershell
.\.unity-tools\脚手架\UnityMCP\Set-UnityMcpCli.ps1
unity-mcp --format json instances
$instanceHash = Read-Host '输入目标工程的 hash'
unity-mcp --instance $instanceHash scene active
```

按工程名从列表中选取 `hash`，核对返回的场景路径。也可以给脚本传 `-Instance $instanceHash`，之后在该终端直接运行 `unity-mcp scene active`。若实例列表为空，回到目标 Editor 检查连接。自定义端口时，同步修改 Editor 地址、Codex URL，并给脚本传 `-Port <端口>`。

## 4. 直接调用 Unity Editor CLI（Windows）

需要对已打开的 Editor 运行 `command editor_status`、采集 JSON 或执行脚本时，使用 [Pipeline CLI 脚手架及 MCP 分工说明](../UnityCLI/README.md)。本节的 `unity.cmd` 用于启动 Editor 进程。

在当前终端把 `UNITY_EDITOR` 设为与工程 `ProjectSettings/ProjectVersion.txt` 匹配的 `Unity.exe` 完整路径。以下路径是示例。启动器会转发参数和 Editor 退出码，可以先用 `-version` 核对版本。[Unity CLI 启动器](unity.cmd)

```powershell
$env:UNITY_EDITOR = 'D:\Unity\Unity 2021.3.53f1\Editor\Unity.exe'
.\.unity-tools\脚手架\UnityMCP\unity.cmd -version
```

运行工程批处理测试时，可以直接将 `$env:UNITY_EDITOR` 传给 `unity-test --editor`。共享已打开的 Editor 执行 Play/Stop 时使用工程内的 `editor-lease`。[测试入口和运行示例](../README.md)
