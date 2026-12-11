# PSD 分析与切图

目标项目已有可用的 PSD 工具和资源导入约定时，优先复用。需要读取 PSD 图层或导出独立切图时，从工程根调用随技能安装的脚本。依赖由 `uv` 按需准备，安装 Unity 工具时直接分发脚本文件。

```powershell
$tool = '.\.agents\skills\unity-ui-design\scripts\psd_layers.py'
uv run --script $tool inspect 'D:\设计稿\商店.psd' -o "$env:TEMP\shop-layers.json"
uv run --script $tool export 'D:\设计稿\商店.psd' --layer '0/1' --layer '3' -o "$env:TEMP\shop-slices"
```

将示例里的 PSD 路径、图层 ID 和输出路径替换为本次任务的实际值。`inspect` 默认向标准输出写 UTF-8 JSON，`-o` 写入新文件。报告记录文档宽高和扁平图层列表，`id` 和 `parent_id` 表示 PSD 树路径，兄弟节点按从底到顶排列。ID 只对当前图层顺序有效，PSD 变更后重新分析。`bbox` 为文档左上角起算的 `[left, top, right, bottom]` 像素坐标，`opacity` 是图层自身的 `0–255` 值，`effective_visible` 包含祖先组的可见性。文字记录原文、仿射变换、段落对齐及各样式段的字体、设计字号和 ARGB 填充色。

1. 对照设计稿的合成预览定位实际窗口和区域。空组、标注、场景背景及替代状态的处理由界面的实际用途决定。显式选择隐藏图层 ID 可以切出所需变体。
2. 先在 Unity 查找可复用的 Sprite，并核对候选的实际图样、子资源和九宫格边框。再按 ID 导出缺少的独立图层。多个同名层会生成不同的 `layer-*.png`。导出目录应为尚未存在的路径，成功后才发布整组 PNG。
3. `export_issue` 标出需要其他处理的层，例如文本、空组或依赖底图的剪贴层。独立导出的 PNG 与报告中的 bbox 对应，图层自身透明度已合入 PNG。祖先蒙版、组透明度、剪贴链、跨层混合和部分 Photoshop 效果需要用参考合成图确认。依赖相邻层的装饰可请设计师提供局部合成切图。可编辑标签按项目字体、换行、描边和文本实际占用范围校准，保留本地化与动态内容所需的文本组件。
4. 确认取舍后将切图放进项目相应目录，由 Unity 导入为 Sprite。检查纹理类型、像素尺寸、边框及 Sprite 子资源，按项目目录和命名接入图集或加载系统。
