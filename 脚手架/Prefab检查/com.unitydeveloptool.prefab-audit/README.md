# Prefab Audit

Unity 2021.3+ 的可选本地 UPM 包。菜单检查选中的 Prefab 及所选目录内的 Prefab，将结果写入 Console。

## 安装与运行

1. 在 Unity 打开 **Window → Package Manager → + → Add package from disk…**，选择本目录的 `package.json`。团队共用时把包放到可通过统一相对路径引用的位置，将宿主工程的依赖清单及锁文件按工程约定提交。
2. 在 **Project** 窗口选中一个或多个 `.prefab` 或文件夹，运行 **Tools → Unity Develop Tool → Audit Selected Prefabs**。文件夹包含所有子目录；同时选中父目录、子目录和其中的 Prefab 时，每个资产路径只扫描一次。空文件夹汇总为零。单独选中场景对象或 FBX 模型时菜单不可用。
3. Console 会列出资产路径、节点名和同级索引，以及缺失的组件数量或字段名。每次扫描会输出汇总，可用 `[Prefab Audit]` 筛选。执行过程使用编辑器当前已导入的资源，保留 Prefab 文件、实例覆盖和场景状态。

## 两类检查

- **丢失脚本**。递归访问根节点和子节点，包括未激活节点和已解析的嵌套 Prefab 内容；通过 Unity 的 Missing Script 计数 API 检查组件槽。
- **显式必填引用**。在 MonoBehaviour 的顶层序列化对象引用字段添加 `[PrefabRequired]`。字段值为空或引用目标丢失时报告警告。普通可空引用保持可选。

批量检查 UI 面板时，可直接选择项目的 UI Prefab 目录。对 Spine 骨骼资源绑定等项目约定，继续运行项目已有的专项菜单；通用扫描只根据缺脚本和字段标注报告问题。

```csharp
using UnityEngine;
using UnityDevelopTool.PrefabAudit;

public sealed class RewardRow : MonoBehaviour {
    [SerializeField, PrefabRequired] private Transform iconAnchor;
}
```

若 `RewardRow` 位于自定义 asmdef，在其 Assembly Definition References 中添加 `UnityDevelopTool.PrefabAudit`。扫描菜单位于 Editor 专用程序集，标注所在的轻量程序集仅依赖 .NET。字段的必填标注仅在编译 Editor 版本时写入元数据。卸载包前先移除宿主脚本中的标注、using 和 asmdef 引用。

## 范围与结果解释

- 扫描资产已保存的状态。Prefab Mode 中的未保存编辑、场景实例覆盖和运行时赋值应在相应环境下检查。嵌套资源的问题会在每个被选中的宿主 Prefab 路径下出现；同名节点以零基的同级索引区分。
- 支持 MonoBehaviour 自身及其基类中的可序列化顶层 `UnityEngine.Object` 派生实例字段。静态字段、数组、列表、嵌套数据成员、属性及 `SerializeReference` 不在本版规则范围内。标注在被扫描组件的顶层实例字段上但类型或序列化方式不支持时，会在 Console 提示标注不受支持。
- 动态 Resources/Addressables 键、缺失的嵌套 Prefab 资源、Shader、实际运行行为各有独立验证手段。未标注项目仍可以直接使用丢失脚本检查。扫描会同步执行，建议从本次改动涉及的 Prefab 开始。

## 已验证

在 Windows 上使用 Unity **2021.3.53f1**，隔离空项目通过本地 `file:` 依赖安装并编译。以 batchmode 调用上述真实菜单，对三个 Prefab 的六个节点进行断言：已绑定必填字段与普通可空字段通过，未激活子节点上的必填空引用及 Missing Script 各报告一次，汇总为 **2 个问题，0 个资源检查未完成**。其他 Unity 版本需要在目标项目复验。

第二次检查选择一个含嵌套 Prefab 的资源，以及一个用实例覆盖补齐必填引用的 Variant。五个节点中仅嵌套资源的未绑定字段被报告。扫描前后读取三个相关 Prefab 文件，内容一致。
