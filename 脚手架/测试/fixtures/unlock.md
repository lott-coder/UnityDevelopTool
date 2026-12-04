# 规格: unlock（UnlockService 解锁树）

> 活规格层（what）——由 `/workflow archive` 的 delta 合并维护，禁手改。
> 模块: unlock ｜ 能力来源: change/unlock/ 各迭代 07-spec-delta.md ｜ 基线: v0.1.0 → v1.0.0 (terminal-rework: R1 重写 StageGate)

## 能力清单

### R1 — StageGate 门控（terminal-rework v1.0.0，2026-09-02 合入）
`UnlockService:IsUnlocked(player, category, key, subkey)` 数据源改为：`round.stage` 已达阶段的 `Stages.UnlockFunction` 累积集（全员同权，数字行ID 经 RoundConfig.UnlockMap 映射）∪ 该玩家 `extraUnlocks`（Reward Tool/LevelUp 类型发放的个人解锁）包含该项 → true；Tools 类目直通保留（UnlockFunction 阶段 1 全集默认含 8 件工具，双保险）。签名不变，Buy 门（EconomyService）调用点零改动；**Craft 制造门已删**（v1.1.0：基础制造 0 级不锁——鸭线三轨阶段 2 解锁的是购买升级，制造门曾误伤「进游戏造不了鸭」）；无局（大厅）除 Tools 外一律拒绝。
#### 场景: 未解锁购买拒绝
round.stage=1 时玩家尝试购买 Crown 线 CraftSpeed（不在任何阶段的 UnlockFunction），**则**服务端 IsUnlocked 返回 false，EconomyService.Client:Buy 拒绝收款返回失败码；即使客户端伪造请求也不扣款（服务端权威）。
#### 场景: 阶段解锁即时生效
窗口判定达标 AdvanceStage 后 round.stage=2（该阶段 UnlockFunction 含 Duck 三轨），**则**全员 IsUnlocked(Products,Duck,*) 即刻 true，购买放行；中途入局者随全局单值天然同权。

## 非目标

- 解锁树机制本身（Check 全表扫描 / MilestoneUnlocked 通知链 / UnlockAll 测试正门）的行为规格化——推迟到 unlock 模块首个全流程迭代
- Toys/Upgrades/Products/Combos 免解锁（用户仅定规 Tools；后续扩展另起迭代）
