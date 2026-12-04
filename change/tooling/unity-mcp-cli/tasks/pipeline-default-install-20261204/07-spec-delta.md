## TOPIC Unity编辑器自动化
## MODIFIED R30 — 安装开发工具时准备 Pipeline CLI 并支持与 MCP 配合

### 场景: Windows x64 客户端
- 当 安装或复装开发工具
- 则 客户端缺失时下载经过 SHA-256 校验的 Windows x64 客户端，已有支持 command --project-path 的客户端可复用。不支持该命令的现有客户端会保留并报告。UnityCLI.ps1 使用该用户的 CLI 路径并传播退出码。

### 场景: Unity 2021.3 工程接入
- 当 Unity 2021.3 工程缺少 Pipeline
- 则 从随附的校验归档部署本机嵌入包并纳入本机版控排除。工程已有声明或嵌入包时沿用原来源。其他 Editor 版本沿用项目的依赖选择。

### 场景: 预览和自检
- 当 使用 --dry-run 或 --doctor 检查缺少客户端或工程包的工程
- 则 两者报告缺项并保留原文件，doctor 返回非零。安装后可以从工程独立副本复装或自检。

### 场景: 对同一副本连续排查与采集
- 当 用 MCP 按实例读取工程，再用 Pipeline CLI 指定同一工程路径
- 则 两者访问同一 Editor。交互查询优先 MCP，自动化命令、JSON 与退出码优先 CLI。正式测试使用 unity-test 分配副本并输出证据。

## TOPIC 工程安装
## MODIFIED R14 — 本机工具导入以目标工程编译通过为完成条件

### 场景: 安装、升级或使用独立副本复装
- 当 安装器完成文件部署
- 则 已打开的目标在编辑模式解析依赖并编译。关闭的目标由匹配版本的 Editor 导入并编译。回执须与本次请求、工程路径和 Unity 版本一致，确认 Unity MCP、MCP 自动启动包和 ParrelSync 已加载。Unity 2021.3 还须确认 Unity.Pipeline.Editor 属于 com.unity.pipeline 并记录实际包版本。

### 场景: 编译错误、目标错误或超时
- 当 目标脚本编译失败、必需插件未加载、Editor 版本不匹配，或没有按时取得匹配回执
- 则 安装返回非零并提示诊断入口。再次安装时重新验证。doctor 和 dry-run 可在关闭 Editor 时运行。
