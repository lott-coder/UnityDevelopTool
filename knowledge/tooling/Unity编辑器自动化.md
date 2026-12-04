# Unity编辑器自动化

## 双通道的版本、实例与验收

MiddleAge 使用 MCP for Unity 10.3.0、非官方 Pipeline 0.7.0-exp.1-compat2021.6 和 Unity 2021.3.53f1。用 UnityCLI.ps1 明确选择稳定版客户端 1.0.0。该兼容包 README 中的 beta 0.1.0-beta.3 实测缺少 command。Windows 上的 unity.cmd 还可能指向 Editor 启动器。

在当前 Codex 连接读取 mcpforunity://instances，按 Name@hash 选择目标并核对 project/info 的 projectRoot。CLI 使用该路径运行 editor_status、list_open_scenes 或 get_performance_stats。两端读到相同场景路径与根对象数可验证同一实例。终端的 unity-mcp 如连接到不同端口，实例清单会不同。

## 默认部署与逐项目核验

脚手架的 pipeline_install.py 按目标 Editor 版本判断工程包，Windows x64 客户端按用户安装。已有客户端用 help command 核对 --project-path。随附 tgz 校验后在 .unity-tools 临时目录完整解包，再发布到 Packages/com.unity.pipeline。已有工程提供的包沿用原来源。

判断实际可用时，先核对本次编译回执的工程路径与 com.unity.pipeline@版本，再在运行中的目标执行 UnityCLI.ps1 --json command --project-path <工程绝对路径> editor_status。成功回执必须来自当前工程，CLI 回包应含相同路径和预期状态。ParrelSync 副本独立复制 Packages，验证副本时核对副本自身的路径。
