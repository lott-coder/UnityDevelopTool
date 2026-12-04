# 从现有 Unity 项目选择属性和方法

设计一个属性时，先找宿主中语义最接近的一项，沿着“配置从哪来、谁持有当前值、谁能改变它、怎样保存、谁读取结果”走一遍。例如同是血量，表里的单位模板、战场里的当前生命和血条比例各有不同的所有者。这个顺序也适合代码评审。[七个工程的样本、源码位置和覆盖矩阵](../系统设计/20-Unity项目源码案例/README.md)

## 定位框架和修改入口

| 要改的行为 | 源码观察 | 在宿主内如何落点 |
| --- | --- | --- |
| 接一个需要读表或读档的模块 | 5/7 的 `GameLoader.initData` 有棋盘和相机等多个调用入口。两个 Caesar 先解析配置并初始化生成表，再读玩家档；NPL2、SD 先解析配置再读档；SG 在生产模式还要等本地恢复流程允许业务读取。SG2 有独立的启动状态机，预加载配置和资源后才切换到业务初始化。MiddleAge 在自己的程序集内注册 Model/System。 | 从实际场景调用追到读表、读档及模块就绪的位置。复用宿主的接线点，考虑同一个入口可能被相机和棋盘再次调用，以及恢复中的早退。 |
| 加一项配置 | 7/7 都集中访问生成的 `cfg.Tables`。Caesar 依据构造参数选择 JSON 或 ByteBuf 加载器；NPL2、SD、SG 的 `Tables` 首次读取时从 Resources 构表；SG2 的初始化传 JSON 加载器；MiddleAge 的 `TableManager` 经 YooAssets 取表。 | 找到同类行、生成类型和真正读取它的业务入口，再沿现有生成链增加列或行。规则扩展写在宿主已有的扩展位置。SG2 的 `PieceCfg` 生成部分保存 `Id`、`Type`、`Hp`，手写的 `PieceCfg.Ex` 提供 `TypeOf` 和本地化名称。 |
| 给棋盘单位增加运行状态 | 6/7 的 `PiecesData` 持有实例数据，`PiecesLogic.createByPiecesData` 接入场景，`PieceManager` 分组管理，`PieceState` 读取数据更新显示。SG2 接收 `CellController/HexMapController`，其余五个接收 `BoardTileLogic/BoardLogic`。 | 在实例数据上确定状态与读写格式，在动作入口修改它，显示层读取结果。恢复时用配置 ID 找模板、用实例 ID 恢复关系，然后再绑定场景组件。 |
| 增加跨系统战斗属性 | MiddleAge 由 QFramework 的 `Global` 注册 Model/System，实体上的 `AttributeComponent` 按 `AttributeType` 找数值，效果组件负责施加和移除。 | 在具有这种组合机制的工程加入相应属性或修饰项。普通棋盘工程先查已有的 buff、技能字典或数据属性。引用计数、公式分层等机制在确实需要重叠或可撤销效果时引入。 |
| 新增面板的初始化与刷新 | 6/7 可见 `BaseUI` 和具体面板的 `initView(uiParam)`。NPL2 的任务面板从记录读进度；SG2 顶栏在启用时订阅、停用时解除，收到事件后读钱包。 | 沿同域页面的打开入口传参数，区分初次绑定、重新显示、事件刷新和关闭。在复用的面板上检查同一通知处理了几次。 |

启动接线可对照 Caesar 的 `Assets/Scripts/MianCamera.cs:87` 与 `Assets/Scripts/Common/Common.cs:121`、SG 的 `Assets/Scripts/Common/Common.cs:25`，以及 SG2 的 `Assets/Scripts/Procedure/Launch/ProcedurePreload.cs:31`。生成表与手写扩展的对照在 SG2 的 `Assets/Scripts/Tables/GenerateCode/Data/PieceCfg.cs:16`、`Assets/Scripts/Tables/Tables.Ex/PieceCfg.Ex.cs:9`。框架接线、UI 调用点及分支差异见[棋盘与关卡](../系统设计/20-Unity项目源码案例/棋盘与关卡.md)和[战斗组合与持久化](../系统设计/20-Unity项目源码案例/战斗组合与持久化.md)。

## 按业务含义选类型

下表中“六个棋盘工程”含 Caesar 与其 Remaster。同源工程的高频写法首先用于保持既有接口兼容。新业务的量纲、取值范围和存档契约仍需在宿主确认。

| 属性含义 | 样本里的类型与组织 | 设计时要确定什么 |
| --- | --- | --- |
| 配置、实例和位置标识 | 六个棋盘工程的 `mPiecesIdx`、`m_guid`、`TileId` 均为 `int`。MiddleAge 的 `PlayerItem.ItemId` 为 `int`，同一个道具堆栈的 `Guid` 却为 `string`。 | 在参数名中区分配置 ID、实例 ID、格子 ID、玩家 ID 和阵营 ID。两个同配置单位读档后仍要各自找回原实例。沿用每种键已有的缺省值和查找入口。 |
| 当前值、上限和派生比例 | 六个棋盘工程用 `float CurHp/AllHp`，二进制读端是 `ReadSingle()`。SG2 另有 `ShieldValue`、普通血量比例和含盾比例。MiddleAge 用 `FloatNumeric` 计算，对外的生命读数与伤害入参为 `int`。 | 明确何时取整、谁维护上限、过量治疗和护盾在哪层处理。比例从当前值推导；为上限为零、含盾超过 100% 分别定义显示行为。若已有二进制档，更改精度要同时设计旧字段读取。 |
| 次数、回合、资格和阶段 | 六个棋盘工程的经验、士气、攻击次数为 `int`，是否消耗移动或攻击权使用 `bool`。NPL2 还区分 `IsMoved` 与 `HasMoved`。NPL2 任务用 `TaskState`、SD 天气 AI 用 `WAiState` 描述互斥阶段。Caesar 护盾的剩余回合为 `float`。 | 先问字段回答的是“几次”“是否有资格”“是否真的发生过”还是“当前在哪一阶段”。允许半回合时保留最小步长。将分子分母分别记为计数，星标与成败分开。 |
| 固定槽位、变长集合和按键记录 | 六个棋盘工程均用三个槽位的 `bool[]` 表示三条夹击轴，用 `List<int>` 保存被装载单位的实例 ID，用 `Dictionary<int,int>` 保存每个技能的使用记录。管理器另有按整型键分组的 `List<PiecesLogic>`。 | 固定槽位写清每个下标的含义。变长有序项写清顺序与重复规则。查询字典时写清整数键和值各自的业务含义，尤其是记录某一回合、剩余回合或累计次数的区别。 |
| 货币和道具数量 | 六个棋盘工程 `PlayerData.Money` 对外均为 `int`。MiddleAge 的 `PlayerItem.Count` 为 `double`，`GoldCoin` 按道具 ID 查询，`MaxStack` 从表派生。 | 从余额接口一直查到数量的权威存储。保留宿主的精度、堆栈语义、存档字段和通知时机。局部 UI 的整数显示不足以决定存储类型。 |
| 百分比与时间单位 | MiddleAge 的修饰组用百分数参与公式，标记为百分比的属性在取出时又按万分数换算。两个 Caesar 的服务器时间读属性使用 `FromUnixTimeMilliseconds`，SG2 使用秒偏移叠加 `Time.unscaledTime`。 | 对照生产、存储、读取三个位置写明单位。Caesar 的初始化回退值来自 `ToUnixTimeSeconds()`，与其毫秒读属性有单位差异，迁移时应覆盖服务器值返回前的首次读取。 |
| Inspector 引用和派生值 | NPL2 的任务面板保存具体的 `Text`、`SkeletonGraphic` 引用和持续时间，引用可在 Prefab 找回。SG2 通过 `[SerializeField]` 保存棋子私有字段，`[FormerlySerializedAs("m_rank")]` 标注等级字段的旧名。MiddleAge 用 `[JsonIgnore]` 排除派生的 `MaxStack`。 | 在类中区分供设计者填写的参数、Prefab 引用、局内可变状态与临时缓存。改字段名分别检查 Inspector/Prefab、手写二进制流、JSON 的真实读写方，每种通道各自决定兼容方式。 |

查时间单位时，对照 Caesar 的 `Assets/Scripts/Common/PlayerData/ServerTimeManager.cs:14` 与同文件 37 行，以及 SG2 的 `Assets/Scripts/GameLogic/ServerTimeManager.cs:10` 与同文件 27 行。查序列化字段时，对照 SG2 的 `Assets/Scripts/GameLogic/PiecesData.cs:245` 与 MiddleAge 的 `Assets/Scripts/Game/Models/PlayerDataModel/PlayerItem.cs:12`。

## 从调用者倒推方法契约

| 场景 | 已核对的实现 | 复用惯例 |
| --- | --- | --- |
| 按归属查一组对象 | 六个棋盘工程的分组查询在缺键时返回新的空列表，命中时返回内部列表。五个用 `getPiecesByPlayerId(playerId)`，SG 用 `getPiecesByCountry(countryId)`。 | 选对归属维度。只读调用直接遍历；需要排序、删除或延迟使用时明确是否应取快照。对命中结果调用 `Clear()` 会改动管理器持有的集合。 |
| 查询一个技能能否再次使用 | 六个实现把未用过或冷却已结束表示为 `-1`，其余返回剩余回合。NPL2 多传 `skillLevel`；SG 先查技能专属冷却覆盖。 | 保留调用者依赖的哨兵值、参数与取值优先级。用“从未使用、最后一回合、刚好到期、等级或覆盖值变化”推演返回值。 |
| 查询还是修改 | Caesar 的 `GetShieldCTotalNum()` 汇总盾值，`GetRemainDamage(float)` 会消耗盾并返回余伤；SG2 的 `CheckHpZero()` 在命中时把生命写为 0。`TryReserveFollowUpAttack` 成功时也会登记预约。 | 看方法体、返回值的消费者和有无写入。预测或 UI 提示走只读路径。新 API 用能够说明动作的名称；沿用旧签名时把副作用放进调用约定。 |
| 完成、无变化和失败 | SG 的 `TryRead` 返回成功与否，另给摘要和错误；`Commit` 遇到相同字节返回 `false`；`Install` 的 `false` 则需要读取错误。SG2 的 `TryGetLatestRoundAttackMode(out AttackMode)` 仅在返回 `true` 时提供有效轮次结果。 | 调用代码要能区分无数据、无需变更、操作失败和真正成功。对能重入或重试的动作定义去重键、状态提交点及清理时机。 |
| 把状态交给存档与界面 | 六个棋盘工程由 `PieceManager` 调棋子的成对写读方法。Caesar 写棋子块长，读端在块内按相同顺序恢复，部分新增尾段有剩余长度判断。SG2 写钱包后广播，顶栏监听并重新读值。 | 每个持久字段同时审查写端、读端、旧档缺字段时的初值。输出给 UI 的派生值在权威数据更新之后计算。写 setter 前先查其广播和埋点，避免调用方重复发送。 |

## 用一个需求练习选型

假设要“给同一棋子叠加两层限时护盾，战斗预览显示余伤，重开关卡仍能继续”。先问每层是否独立到期、是否按施加顺序吸收。如果只有一个总量，SG2 的 `float ShieldValue` 可供对照；若来源、顺序与到期时间都要可恢复，Caesar 的层记录更贴近需求。MiddleAge 已有可撤销修饰组，适合表达最大生命加成；护盾会被伤害逐层消耗，此时还要给每层保存剩余值。

按分层需求实现时，配置提供初始盾量和持续时间，单位实例持有各层当前盾量，界面读取合计值。预览从同一组层值计算余伤而不消费，正式结算扣层一次；存档保留层顺序和剩余时间。用“3 点盾、4 点盾、8 点伤害”检查预览后两层都还在，正式结算余伤为 1。再在半回合后存读档，核对盾层归属、顺序和到期时刻。这个例子区分了属性怎么表示、哪个入口能写，以及是否需要存储派生结果。[两套护盾实现的逐步对照](../系统设计/20-Unity项目源码案例/棋盘与关卡.md)
