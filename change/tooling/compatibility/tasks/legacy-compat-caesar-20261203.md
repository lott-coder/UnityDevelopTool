# 兼容原包旧档、结束设计草稿并升级 Caesar 工具

- 任务 ID：legacy-compat-caesar-20261203
- 模式：direct
- 状态：done

## 完成情况

修复旧规格编号与子分类版本的识别，增加 close-draft、索引结构自检及旧 KT 迁移选项。新增可运行两阶段场景和 Play Mode 回归。将 Caesar 已有的本机归档标记纳入发行版支持，同步工程内发行副本并升级实际工具。

## 验证记录

- [passed] 工具回归
  最终发行版用 Python -B -m unittest discover -s 脚手架/测试 运行 42 项，全部通过。覆盖旧规则修改、重复编号拒绝、旧版本接续、草稿释放与重试、损坏索引和 KT 对照。
- [passed] 原始版本文件核对
  读取 robloxdeveloptool 四个案例中的 51 份子分类版本文件，保留现行版本并计算下一版本，含 10 份无 versions 数组的快照。永久夹具取自 fill-hole-with-ducks 的 unlock 规格及 box-per-part-collision 版本记录。
- [passed] Unity 场景与生命周期
  Unity 2021.3.53f1 / Test Framework 1.1.33 隔离工程。Edit Mode 1 项通过，Play Mode 3 项通过，含实际加载 StartupDemo.unity 后失败重试、账号切换、迟到回调与晚订阅。
- [passed] 两种旧安装与 Caesar 升级
  普通及本机归档布局各自从旧版升级并复装、自检；临时 Unity 工程全新安装、复装和 doctor 通过。Caesar 预演与安装均为 26 项，复装 0 项，发行根与工程内安装器分别 doctor 成功。升级前后核对 141 份项目档案、AGENTS.md 和受管块以外的团队规则，内容相同。

## 涉及文件

- Install-Codex.py
- AI工具链/归档/
- AI工具链/Codex/project-guidance.md
- AI工具链/skills/unity-knowledge-get/scripts/find_notes.py
- 脚手架/ExcelToUnity/
- 脚手架/两阶段启动/
- 脚手架/测试/
- 脚手架/README.md
- 设计文档/03-两阶段加载.md
- Codex适配.md

## 后续事项

（无）

<!-- input-sha256: ec2f4c48c72f8278b713e4282824e6ab32b9b6d47b2c050b6e9e399e4e547d18 -->
