# 七个 Unity 工程的源码案例

维护棋盘、战斗、背包、任务或界面时，先在下表找相似的业务入口，再按宿主源码核对类型、写入方和恢复路径。新功能的选型见[属性与方法设计惯例](../../开发规范/Unity项目源码惯例.md)。

| 工程 | 相对 `D:\UnityProject` 的工程根 | 脚本清点数 | 可以从该工程学什么 |
| --- | --- | ---: | --- |
| Caesar | `Caesar` | 593 | [多层护盾如何消耗，哪些新盾应跳过本次扣时](棋盘与关卡.md#caesar) |
| CaesarRemaster | `CaesarRemaster/Client/Caesar2026` | 556 | [区分章节进度和配置容量，识别同源代码的行为分歧](棋盘与关卡.md#caesarremaster) |
| MiddleAge | `MiddleAge` | 2,016 | [战斗属性的修饰顺序、整数生命接口与背包派生值](战斗组合与持久化.md#middleage) |
| NPL2 | `NPL2` | 419 | [任务状态、进度计数与待显示提示如何分别恢复](棋盘与关卡.md#npl2) |
| SD | `SD` | 269 | [同一天气配置怎样驱动上阵筛选和回合 AI](棋盘与关卡.md#sd) |
| SG | `SG` | 315 | [云档替换如何验证、回滚，怎样判断重试已完成](战斗组合与持久化.md#sg) |
| SG2 | `SG2/UnityPro` | 1,466 | [追加攻击如何防重入，临时限制如何恢复原值](战斗组合与持久化.md#sg2) |

### 哪些结论有多数工程的依据

下表的行号均相对于各自工程的 `Assets`。一行是一项可重查的观察，表格中的“六个”指 Caesar、CaesarRemaster、NPL2、SD、SG、SG2。

| 观察 | Caesar | CaesarRemaster | NPL2 | SD | SG | SG2 | MiddleAge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 生成表统一访问，见下方入口 | 19 | 19 | 12 | 12 | 12 | 29 | 33 |
| `PiecesLogic.createByPiecesData` 在场景棋子上绑定数据 | 732 | 707 | 627 | 642 | 509 | 609 | 战斗 `Entity` 上取组件 |
| `PiecesData.CurHp` 采用 `float` | 166 | 166 | 205 | 161 | 163 | 174 | `HealthPointComponent.Value` 暴露 `int` |
| 读棋子块时以 `ReadSingle` 恢复当前生命 | 891 | 891 | 1089 | 1200 | 1356 | 1341 | 另见该工程的数值模型 |
| `PieceManager` 分组查询，键缺失返回空列表 | 273 | 273 | 227 | 288 | 232 | 262 | — |
| `PiecesData.getMainSkillIsInCd` 查询剩余回合 | 512 | 512 | 728 | 603 | 1126 | 965 | — |
| `PlayerData.Money` 对外为 `int` | 2299 | 2331 | 1536 | 2456 | 2523 | 1828 | `PlayerDataModel.GoldCoin` 为 `double` |
| 派生界面覆盖 `initView(uiParam)` | 465 | 465 | 419 | 693 | 672 | 462 | `GameStartEntry` 中使用 UIKit |

表入口在两个 Caesar 的 `BaseScripts/Common/GameTables.cs`，NPL2、SD、SG、SG2 的 `Scripts/Tables/GameTables.cs`，以及 MiddleAge 的 `Scripts/Game/LubanGen/TableManager.cs`。棋子三类位于 `Scripts/GameLogic`，钱包位于 `Scripts/Common/PlayerData/PlayerData.cs`。界面行号取自 `Scripts/UI/View/ui_general.cs`，SG2 取自 `Scripts/UI/View/BattleView/GameUI.cs`。破折号表示该比较未计入。案例正文以“工程相对路径 + 行号 + 符号”定位，行号随工程迭代会移动。

### 样本与同源关系

按 `ProjectSettings/ProjectVersion.txt` 定位工程，七个工程的 Editor 版本均为 `2021.3.53f1`。三个顶层副本以及 `SG2/UnityPro_clone_0` 都有 `.clone` 标记，`Assets` 指向原工程，已排除。脚本清点覆盖各主工程现存的 `Assets/Scripts`、`Assets/ScriptsNew`、`Assets/BaseScripts`，共 5,634 个 `.cs` 路径，包含这些目录中的生成代码。这是定位范围；案例结论来自逐项读取的声明、方法体、调用点及部分序列化资产。

为估计同源程度，在上述目录中再剔除路径段为 `Editor`、`Tables`、`LubanGen`、`Tests`、`TalkingDataScripts` 的文件，按相对 `Assets` 的路径比对，统一 UTF-8 BOM 与 CRLF 后比较内容。Remaster 剩余的 372 个脚本在 Caesar 都有同路径文件，其中 332 个内容相同。两者各算一个维护现场；六个棋盘工程的相似做法可说明家族兼容面，同一份实现的多个副本不能证明多个团队独立选出了它。本文记录静态源码行为，案例中的验证场景供实际变更时使用。
