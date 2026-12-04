# 项目接入技能支持按业务系统补档与核验

- 任务 ID：unity-project-baseline-guide-20261204
- 模式：direct
- 状态：done

## 完成情况

用户明确请求项目补档时，工程接入技能引导维护者从目标工程的功能清单识别缺口，按主题补写规格、维护知识和系统导航，最后留存本次基线核验记录。发行安装器可升级前一版的受管文件。方法正文见[项目补档方法](../../../../AI工具链/skills/unity-project-setup/references/project-baseline.md)。

## 验证记录

- [passed] 技能和发行回归
  技能 quick_validate 检查通过。发行包 unittest discover 共 70 项通过。
- [passed] 上一版升级与独立复装
  在临时 Unity 工程使用旧版独立副本安装，以新版升级并从更新后的独立副本复装。两处指南与发行稿逐字节相同，doctor 通过。工程指引自定义后缀保留，手动改过的技能仍受升级保护。编译调用使用现有测试替身。
- [passed] 文档基线核验与记录去重
  临时工程建立装备主题、两个索引和系统导航，通过技能脚本检索源码符号。使用 behavior_changed=false 和公开 archive 入口重复提交同一输入，两次均返回同一文件，仅产生一个任务。重装后档案字节一致，doctor 通过。
- [passed] 既有 SG2 安装计划
  对现有 SG2 只运行 --dry-run。计划列出项目技能和独立发行副本的指南新增路径。

## 涉及文件

- AI工具链/skills/unity-project-setup/SKILL.md
- AI工具链/skills/unity-project-setup/references/project-baseline.md
- AI工具链/Codex/project-guidance.md
- AI工具链/归档/格式.md
- 快速启动指南.md
- AI工具链/README.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: f75bb90e633686548fbf375d0ed08703845946cfe5352355f305824ada6d147d -->
