## TOPIC Unity测试
## UPSERT 业务通过与工具异常分别定位
Editor.log 中 ExecutionEngineException 的 String conversion error 只有在同一异常栈出现 Unity.Pipeline.RuntimePipelineDriver.ShouldScanForCodeReload 时才归为已知类别。先按行号确认异常所在阶段，再结合实际调用判断影响。只凭非英文目录或一条错误消息无法确定根因。严格模式适用于要求日志未发现托管异常的场合。

## TOPIC 工程安装
## UPSERT 固定插件清单与升级
发行者变更 MCP 或 Pipeline 固定版本时，先更新包和摘要，再运行 python -B AI工具链/Codex/generate_package_inventory.py 并用 --check 核对。准备升级指纹时同时保留旧清单。检查成本应在同一台机器、同一临时工程上分开测自检与复装，编译时间单列。
