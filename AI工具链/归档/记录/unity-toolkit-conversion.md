# 将 robloxdeveloptool 转为 Unity 开发工具并接入 Codex

- 任务 ID：unity-toolkit-conversion
- 模式：direct
- 状态：done

## 完成情况

2026-12-01 完成独立工具包。将功能脚手架、需求与评审、验收、归档、预制体检查、性能采集及 UI 备料迁移到 Unity。制作工作流技能本身属于普通任务。显式调用与普通任务共用独立档案；普通任务不会创建阶段目录。发布位置为 D:/DevelopTools/UnityDevelopTool。Caesar 已完成安装预演。

## 验证记录

- [passed] 核心工具、可选 PSD 和安装回归
  Windows / Python 3.12，启用 tools/ui/requirements.txt，运行 python -B -m unittest discover -s tests，20/20 通过。覆盖并发归档、冲突保护、中文和 BOM、外部归档、保留项目指令、规格差异、测试结果解析、性能比较和嵌套 PSD 导出。Windows 短时共享冲突修复后，八进程同 ID 竞争连续 32 轮通过。
- [passed] Codex 触发边界
  skill-creator quick_validate 通过。在临时工程从 Codex app-server skills/list 查到 repo 范围的 unity-workflow，enabled=true。用 codex debug prompt-input 对照，默认普通请求可见项目归档规则、不可见工作流的自动技能描述。仅在临时副本启用隐式调用后，描述才出现在同一探针中。
- [passed] 普通与显式任务归档
  在临时项目从安装后的入口写入 direct 档案，未创建 docs/workflow。显式任务验证 spec-before 与 spec-delta、查看差异后归档；status 找到对应终态记录。只读项目模式写入按项目隔离的外部档案。
- [passed] 实际 Unity 测试运行
  Windows / Unity 2021.3.53f1 / Unity Test Framework 1.1.33。隔离工程运行 RuleAcceptance.Ready、RuntimeAcceptance.AdvancesAFrame、脚手架 StepProgressTests 各通过一项。故意失败用例返回 1；零匹配返回 2。每次保留独立 NUnit XML 和 Editor.log。
- [passed] Prefab Audit
  在独立工程通过真实 Editor 菜单扫描选中资源，未激活节点的空必填字段和 Missing Script 各报一次。嵌套 Prefab 与 Variant 的第二轮验证通过。两个 Unity batchmode 日志分别包含 AUDIT_SMOKE_PASS 与 AUDIT_NESTED_SMOKE_PASS。
- [passed] 性能采集与比较
  隔离 Play Mode 获得两份 run_id 不同的实际采集（每份 2 帧预热、20 帧样本），perf compare 返回 0。frame_ms / work_ms 都给出中位数、P95 和 RSD。这里只验证采集链路，样本不作为 Caesar 或手机性能基线。
- [passed] Windows 接入与目标工程边界
  已核对安装器在临时工程的重复安装、冲突处理和 doctor；Windows PowerShell 5.1 下 .cmd 安装预演可用。对 Caesar 使用 --dry-run，仅列出预计新增文件及已有 AGENTS.md 的追加段。
- [not-applicable] 平台与业务范围
  本次交付为工具转换；Android/iOS 真机、Caesar 业务回归与其他 Unity 版本未测试。首次用于相应设备或版本时按项目用例验收。

## 涉及文件

- README.md
- AGENTS.md
- Install-Codex.cmd
- UnityTools.ps1
- codex/
- .agents/skills/unity-workflow/
- tools/
- guides/
- samples/feature/
- samples/performance/
- unity-package/com.unitydeveloptool.prefab-audit/
- tests/

## 后续事项

（无）

<!-- input-sha256: b91d567ffaa5b56f75388cef4a1fe664650d93042d915ef64a225bdff4b8c4cf -->
