# 配置、资源与构建

| 改动对象 | 编辑入口 | 验证入口 |
| --- | --- | --- |
| 设计表、枚举、键和本地化 | 沿用原有表源和导出入口。正式 Luban 出表由策划负责。 | 检查重复 ID、外键、空表、默认值和历史存档记录的旧键。源表与规定的生成物按团队约定一同提交。 |
| Prefab、场景、ScriptableObject | 用 Unity Editor 修改引用；资产移动时保持原有 `.meta` 的 GUID | 打开变更的场景，检查实例覆盖、嵌套 Prefab 和停用的子节点，进入 Play 实际调用加载入口。 |
| 资源打包与热更新 | 从项目的加载器确认资源系统，再查团队使用的 Editor 菜单、批处理或 CI 入口，核对平台、分组和输出目录 | 在候选包或部署位置用同一加载器打开资源，核对依赖及释放后的再次加载。 |
| 渠道宏、SDK、构建处理器 | 选定实际渠道、目标平台、符号和构建类型 | 记录构建号、渠道、资源版本和构建参数；在安装后的包中验证带条件编译的入口。 |

程序接入 Luban 表时核对策划提供的代码与数据，以及目标加载器读取的 JSON 或二进制格式。仅在测试需要时从副本运行匹配的生成命令，代码和数据均输出到测试目录。其他表沿用各自的导出方式。[项目配表说明](../脚手架/ExcelToUnity/README.md)

## 一个资源检查例子

例如 SG2 按平台使用 AssetBundle 构建菜单，MiddleAge 的热更新管线提供 YooAsset 增量打包。在当前工程的业务 Editor 目录查 `MenuItem` 或从 CI 配置追到构建方法，确认目标平台、包版本和加载位置后再选择入口。

1. 在 Project 窗口多选改过的 `.prefab`，运行 [Prefab Audit](../脚手架/Prefab检查/com.unitydeveloptool.prefab-audit/README.md)。先处理丢失脚本和业务显式要求的空引用。
2. 若某字段按设计在运行时注入，在实际实例化路径验证注入时机；若按字符串请求资源，再验证对应加载键。编辑器中的字段完整不能覆盖这两种情况。
3. 在目标平台打开实际入口，再退回并重新打开。对象池、依赖卸载和加载时序问题通常发生在第二次使用。将错误日志或短录屏和候选版本一并记录。

## Caesar 示例

Caesar 的 `XmlDoc` 宏表使用工作簿已有的导出按钮。`Tables/Datas` 的 Luban 表由策划从 `Tables` 目录运行对应批处理，程序核对 `Assets/Scripts/Tables/GenerateCode` 与配套数据。多语言收集按项目的 `Tables/基本规则.txt` 操作。[配表入口](../脚手架/ExcelToUnity/README.md)

Caesar 使用 Unity 2021.3.53f1。AssetBundle 使用现有菜单 `Window → BuildAssetsBundles` 或 `Tools → BuildPieceAssetBundle`。渠道构建从 `Assets/BaseScripts/Editor/ProjectBuild.cs` 和实际 `ChannelConfig` 核对。按项目约定成对处理 `Packages/manifest.json` 和 `Packages/packages-lock.json`。签名凭据和 SDK 本机路径由环境注入。

参考原包的 `设计文档/05-资源与rbxl协调.md` 与 `系统设计/16-配置活表桥接.md`。
