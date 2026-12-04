## TOPIC Unity编辑器自动化
## UPSERT 双通道的版本、实例与验收
MiddleAge 使用 MCP for Unity 10.3.0、非官方 Pipeline 0.7.0-exp.1-compat2021.6 和 Unity 2021.3.53f1。用 UnityCLI.ps1 明确选择稳定版客户端 1.0.0。该兼容包 README 中的 beta 0.1.0-beta.3 实测缺少 command。Windows 上的 unity.cmd 还可能指向 Editor 启动器。

在当前 Codex 连接读取 mcpforunity://instances，按 Name@hash 选择目标并核对 project/info 的 projectRoot。CLI 使用该路径运行 editor_status、list_open_scenes 或 get_performance_stats。两端读到相同场景路径与根对象数可验证同一实例。终端的 unity-mcp 如连接到不同端口，实例清单会不同。
