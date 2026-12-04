# Unity Pipeline CLI 与 MCP

| 当前任务 | 优先入口 | 选择依据 |
| --- | --- | --- |
| 在 Codex 中找对象、看层级、查组件或控制台，决定下一步查什么 | Unity MCP | 可按实例直接查询，在同一次对话中沿对象或场景继续排查。 |
| 每次编译后检查 Editor、在多个副本重复采样、把结果交给脚本或 CI | Pipeline CLI | 指定工程路径，使用 `--json` 取得结构化结果，脚本可以检查退出码。 |
| 先还原问题，再记录同一现场 | 两者配合 | MCP 定位场景或对象，CLI 对同一副本读取场景、内存或其他指标。切场景、重编译、Play/Stop、写资源等操作依次执行。 |
| 正式 EditMode / PlayMode 验收，需要独占副本、用例结果 XML 和 Editor 日志 | 工程已有的 `UnityTools.ps1 unity-test` | 运行器负责分配副本和检查测试结果。 |

MCP 的终端客户端叫 `unity-mcp`。本目录的 `UnityCLI.ps1` 调用 Unity 发布的 CLI，支持 `command` 子命令。`UnityMCP/unity.cmd` 用于启动指定版本的 Unity Editor。[MCP 配置](../UnityMCP/README.md) · [测试运行器](../README.md#默认在-parrelsync-副本验收)

## 准备客户端和工程

运行发行根的 `Install-Codex.cmd --project <工程路径>` 即可同时准备客户端和工程包。以下命令从已安装开发工具的工程根运行，查看当前用户的 CLI 版本。

```powershell
$tools = '.\.unity-tools\脚手架\UnityCLI'
& "$tools\UnityCLI.ps1" --version
```

Windows x64 首次安装缺客户端时，脚手架调用 `Install-UnityCLI.ps1` 从 Unity CDN 获取 Windows x64 稳定版 **1.0.0**，校验 SHA-256 后放入当前用户的 `%LOCALAPPDATA%\Unity\bin\unity.exe`。重复安装会复用同一文件。已有客户端支持 `command --project-path` 时，工程安装器沿用该版本。命令入口使用完整路径，可与 PATH 上原有的 Editor 启动器共存。包 README 所列 beta 渠道中的 `0.1.0-beta.3` 会对 `command` 返回未知命令。[Unity 稳定版清单](https://public-cdn.cloud.unity3d.com/hub/prod/cli/latest.json)

工程已装 `com.unity.pipeline` 时沿用现有来源。Unity **2021.3** 缺包时，安装器校验随附归档并将包解到本机 `Packages/com.unity.pipeline`，加入本机版控排除。归档来自 MiddleAge 使用的非官方兼容版 **0.7.0-exp.1-compat2021.6**，保留了原包的许可证及第三方声明。安装器以本次目标工程的脚本编译和 `com.unity.pipeline@版本` 加载回执验收。工程其他 Unity 版本按项目已验证的包来源接入。2021.3 的兼容包应保留固定版本，执行上游 `pipeline upgrade` 可能替换它。[兼容包](com.unity.pipeline-0.7.0-exp.1-compat2021.6.tgz)

兼容包 SHA-256 为 `5a84eaf4cfc48f8a546afb02818467bf29e2983bf6603e082913d0c44fc3df8b`。`--dry-run` 预览缺项，`--doctor` 检查客户端和工程安装状态。ParrelSync 会复制 Packages，已有副本应核对自己的依赖和编译结果。

## 在同一个副本上使用

1. 在 Codex 读取 `mcpforunity://instances`，用返回的 `Name@hash` 选择目标副本。读取 `mcpforunity://project/info` 的 `projectRoot`，再调用 `manage_scene(get_active)` 查看活动场景。
2. 把同一 `projectRoot` 填入下方 `$clone`。CLI 按路径发现该副本的 Pipeline 服务。需要排查连接时，检查副本的 `Library/Pipeline/.unity-pipeline-port` 是否已生成。
3. 状态命令应返回 `ready` 和该副本路径。`list_open_scenes` 中 `isActive` 为真的场景应与 MCP 返回的场景一致。

```powershell
$cli = '.\.unity-tools\脚手架\UnityCLI\UnityCLI.ps1'
$clone = 'D:\UnityProject\MiddleAge_clone_0'  # 换成 MCP 返回的工程根
& $cli --json command --project-path $clone editor_status
& $cli --json command --project-path $clone list_open_scenes
$sample = & $cli --json command --project-path $clone get_performance_stats
if ($LASTEXITCODE -ne 0) { throw "读取性能数据失败，CLI 退出码 $LASTEXITCODE" }
($sample | ConvertFrom-Json).data.result.memory
```

MiddleAge 副本实测使用 Windows x64、Unity 2021.3.53f1 和 MCP for Unity 10.3.0。MCP 加载启动场景后，两端读回 `Assets/Scenes/StartScene.unity` 和 3 个根对象。CLI 返回了内存数据，发送不存在的命令时返回退出码 13。批处理 Editor 的帧时间可用性以 `frameTiming.available` 为准。
