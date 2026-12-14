# Unity 脚手架

接入已有项目时，由人操作的步骤以该项目为准。保留团队惯用的文件、按钮、菜单和脚本，脚手架从现有入口或产物接入。

| 入口 | 作用与复验 |
| --- | --- |
| [功能模块](功能模块/README.md) | 独立原型可用计数样例。已有战令或任务系统时，让界面直接读项目进度，用样例检查封顶和重开界面。 |
| [两阶段启动](两阶段启动/README.md) | 已有读档和场景入口时，沿用项目启动顺序，用切号、失败重试、晚订阅三个场景验收。 |
| [性能基准](性能基准/README.md) | 在测试场景反复打开固定数据的业务面板，用 [perf.py](性能基准/perf.py) 比较同机两个版本的中位数和 P95。 |
| [项目配表与旧 TSV 迁移](ExcelToUnity/README.md) | 新项目自建玩法表默认用 Excel 和 Luban 生成 C# 类型与 JSON。现有工程和共用表沿用原工作簿与导出入口。Luban 表按当前目标读取的格式选择生成命令，宏表和多语言收集沿用各自入口。旧 TSV 可单独转换。 |
| [Prefab 检查 UPM](Prefab检查/com.unitydeveloptool.prefab-audit/README.md) | 从磁盘安装后可选 Prefab 或目录，递归查缺脚本、显式必填引用。项目专有的 Spine 等资源规则继续用原检查器。 |
| [Unity 测试入口](验收/run_unity_tests.py) | --editor、--project、--platform EditMode 或 PlayMode；每次创建独立 XML 和 Editor 日志，空用例或失败不会返回通过。 |
| [Unity MCP](UnityMCP/README.md) | 在 Codex 中按实例查看活动场景、层级和组件，根据结果继续操作。终端里的 `unity-mcp` 使用同一通道。 |
| [Unity Pipeline CLI](UnityCLI/README.md) | 用 PowerShell 对指定副本执行可重复的命令，读取 JSON 和退出码。Windows x64 缺客户端时自动安装。Unity 2021.3 自动补齐兼容包。 |

功能示例单独拷入测试工程；UPM 由需要它的工程主动安装。三方依赖、Luban 输出、生产存档均遵循宿主约定。发行包的 测试/ 用于验证工具本身。

## 默认在 ParrelSync 副本验收

自动化 PlayMode、EditMode 和 MCP 交互验收默认使用目标工程的 ParrelSync 副本。仅当用户在当前任务中明确指定使用主 Editor Play 时，才按主工程路径选择实例，取得 `editor-lease` 租约，结束时只停止自己启动的 Play。

1. 脚手架安装时沿用目标工程已有的 ParrelSync；缺少时安装随包提供的本机嵌入包。缺少空闲副本时调用插件的 `ClonesManager.CreateCloneFromCurrent()` 创建同级副本。原工程已打开时通过已连接的 Editor 和本机 `unity-mcp` 创建，保持主 Editor 的 Play 状态。终端找不到 `unity-mcp` 时，尝试从已准备的 `uv` 环境离线调用缓存中的客户端；缓存缺失时，按 [MCP 配置](UnityMCP/README.md#3-用-cli-核对目标工程)准备 CLI，或在 Clones Manager 建立副本。原工程关闭时由匹配版本的 Unity 批处理调用插件。副本共享 `Assets` 和 `ProjectSettings`，创建时复制 `Library` 和 `Packages`。依赖变更后，在 Clones Manager 同步 Packages，再关闭副本 Editor 以供批处理使用。
2. 每个会话从已安装工具的原工程根目录运行下列命令，将 `$editor` 设为匹配工程版本的 Unity 可执行文件，按会话替换 `--filter` 的测试名。省略筛选会运行整个 Play Mode 套件。

```powershell
$editor = 'D:\Unity\Unity 2021.3.53f1\Editor\Unity.exe'
.\.unity-tools\UnityTools.ps1 unity-test --editor $editor --project . --platform PlayMode --assembly UnityDevelopTool.Sample.Startup.Tests --filter OldCallbackCannotPublishAfterAccountSwitch
```

3. 核对输出的副本路径与 `Evidence` 目录，每次运行各有 `results.xml` 和 `Editor.log`。同时从原工程发起多个调用时，每个调用优先领取空闲副本；都在使用时自动创建下一份。创建和领取按顺序完成，测试随后并行运行。测试结束后释放占用并保留副本。达到插件上限或创建失败时，运行器报告错误。

已知目标测试程序集时，用 `--assembly` 指定 asmdef 的 name。多个目标可以重复传参，在同一次 Unity 运行中执行。每个目标的 XML 节点至少要有一个通过的用例；目标缺失或全部跳过时，运行器报告程序集名。全量回归可省略程序集和用例筛选。

每轮结束后，运行器单独扫描 `Editor.log`，汇总行首的托管异常类型、次数和首个行号。字符串转换异常只有在同一调用栈包含 `Unity.Pipeline.RuntimePipelineDriver.ShouldScanForCodeReload` 时才单列为已知 Pipeline 问题。其余异常、缺失或空日志也会提示。默认保留 NUnit 和进程的判定，自动化环境可追加 `--strict-log`，在用例通过且进程正常时，发现任何上述异常或日志不可用均返回 2。用例失败仍返回 1。预期异常也可能出现在日志中，请结合原文判断。日志摘要仅覆盖识别到的异常头。

领取副本时，运行器核对原工程与副本的 `Packages/manifest.json` 和 `Packages/packages-lock.json`，忽略 JSON 排版差异，并核对本工具 MCP 启动包的文件内容（跳过 Unity `.meta` 文件）。自动分配优先选择校验一致的空闲副本。空闲候选都需要同步时，错误中会列出副本、文件和差异包名；在 Clones Manager 同步后重试。Editor 是否占用以系统锁为准，异常退出留下的锁文件可保留。

指定某个副本时传 `--project <副本路径>`，运行器核对共享目录后只使用该副本。指定副本忙时默认立即报告，传 `--clone-wait <秒>` 可限时等待。已有命令中的 `--parrelsync` 仍可用于原工程。旧 CI 命令请移除 `--direct`，以便从检出目录创建或复用 ParrelSync 副本。
