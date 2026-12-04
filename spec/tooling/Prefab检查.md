# Prefab检查

> 最后归档：v0.0.1 @ 2026-12-04

## R19 — 手动扫描所选目录和 Prefab
### 场景: 混选父目录、子目录和单个 Prefab
- 当 在 Project 窗口运行 Audit Selected Prefabs
- 则 对选中目录树内的 .prefab 和显式选中的 Prefab 按资产路径去重，逐一检查所有节点的缺脚本和标注必填引用。空目录报告零个资源。
