# 发行通用 UGUI 界面制作技能和 PSD 辅助脚本

- 任务 ID：unity-ui-design-20261211
- 模式：direct
- 状态：done

## 完成情况

依据目标工程的同类 UI 组织 Prefab，复用现有资源和验收入口。新增 PSD 分析与按图层 ID 导出命令，处理 SG3 旧导出方式按显示名去重的问题，支持文字样式读取和祖先可见性标记。通过发行清单分发，适用于安装或升级本工具的 UGUI 工程。

## 验证记录

- [passed] 技能格式与发行清单
  skill-creator quick_validate 通过，包内相对引用和清单条目均可解析。
- [passed] 最小工程安装、复装和自检
  使用工程安装夹具，在同一最小临时工程完成安装、复装和 --doctor，逐个确认已安装技能文件与发行源一致。安装夹具替代 Unity 进程边界。
- [passed] PSD 辅助脚本
  从安装副本验证 Unicode 路径、同名图层、隐藏组、bbox 与 RGBA。无效 ID 不发布目录，已有输出和源文件保留。SG3 战令实稿识别 53 个图层、16 个文字层，两张独立切片尺寸为 146×36 和 88×102，透明通道含有效像素。
- [passed] 发行工具全量回归
  uv Python 3.12 运行 python -B -X utf8 -m unittest discover -s 脚手架/测试 -v，83 项通过。
- [not-applicable] 业务界面 PlayMode
  本次维护发行工具及独立 PSD 命令，没有指定目标工程或编辑业务界面。

## 涉及文件

- AI工具链/Codex/catalog.json
- AI工具链/README.md
- AI工具链/skills/unity-ui-design/SKILL.md
- AI工具链/skills/unity-ui-design/references/psd.md
- AI工具链/skills/unity-ui-design/references/ugui.md
- AI工具链/skills/unity-ui-design/scripts/psd_layers.py

## 后续事项

（无）

<!-- input-sha256: 7e0fda9c19f20c89bcaeb302f566f383199161fb0b24305379e20b85e16cabb2 -->
