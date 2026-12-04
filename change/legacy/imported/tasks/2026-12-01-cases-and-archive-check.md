# 核对案例可用范围与三层归档规则

- 任务 ID：2026-12-01-cases-and-archive-check
- 模式：direct
- 状态：done

## 完成情况

四个案例是从 Roblox 实践提炼的 Markdown 设计参考和 Unity 验收演练，未交付对应的可运行 Unity 项目或这四项业务的实测结果。现行实现要求所有任务保存一份档案；可选规格差异与知识维护各有独立入口，尚未实现原包 change/spec/knowledge 三层归档与规格自动合并。Caesar 当前未安装项目级归档脚本。

## 验证记录

- [passed] 案例与 Unity 实测范围
  核对系统设计下四个项目案例的全部文件，以及原迁移验收记录。已验证的表转换 Edit Mode 测试与四项案例分开。
- [passed] 归档规则与路径
  对照原包 workflow/SKILL.md 和 archive.json，与现版归档脚本、workflow/specs.md、unity-knowledge-set 规则及 Caesar 目录实况。

## 涉及文件

（无）

## 后续事项

（无）

<!-- input-sha256: 4ffd7680f8308fa0ebc91b56bc51c22874c39f14605eae2a6446ff798dda7e66 -->
