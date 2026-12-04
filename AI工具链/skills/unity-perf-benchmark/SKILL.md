---
name: unity-perf-benchmark
description: 在固定 Unity 场景和设备上采集可比较的性能样本，诊断中位数、P95 和波动。
---

# unity-perf-benchmark

先确定比较对象是一次同步操作、整帧时间、GC 分配还是 GPU。记录构建号、场景、设备、质量档、目标帧率、温控及固定负载。脚手架的采集器直接测 work_ms 与 frame_ms；GPU 或内存问题另用目标机 Profiler/快照。首次打开与预热后重复操作分别采样。

新接入时查看脚手架/性能基准/README.md（已安装项目位于 .unity-tools/脚手架/性能基准/），在独立测试场景连接真实业务操作。同一设备在基线构建和候选构建各抓一份原始 JSON。从项目根运行 `.\.unity-tools\UnityTools.ps1 perf compare --baseline <基线.json> --candidate <候选.json> --max-regression-pct <项目退化阈值> --max-noise-pct <项目噪声阈值>`。优先使用团队对当前机型和场景认可的阈值，在报告中注明来源。缺少项目阈值时，省略两个参数可用默认的 10% 和 15% 初筛。工具发行目录从 AI工具链/commands 下执行同名启动器。

输出样本数、环境一致性、中位数、P95、RSD、阈值和退出码。高波动或条件不一致需重测；首份捕获可作为候选基线，在确认负载、噪声和预期性能后按项目授权收录。一次优化不自动重写零点。
