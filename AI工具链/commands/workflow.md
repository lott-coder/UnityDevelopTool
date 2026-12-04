# 执行工作流

在 Codex 点选 `$unity-workflow`，或明确要求“这项任务走完整 Unity 工作流”。init/plan/verify/archive 是给 Codex 的操作，init/status/validate/spec-diff 由三层归档命令实际执行，实际修改项目程序代码时，在收尾归档前校验工作区，按增量合并已证实的规则。--direct 和 --unattended 是已选择工作流内的会话选项。询问工作流、仅用某个专项 skill 或仅要求归档均不自动启动它。
