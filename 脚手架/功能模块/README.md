# 最小 Unity 功能脚手架

这个可选样例用计数目标演示原脚手架的三项职责。StepGoal 保存设计参数，StepCounter 持有本场景的进度，StepCounterView 订阅变化并在重新打开时读取一次当前值。它只依赖 Unity 核心与 UnityEvent；测试目录使用 Unity Test Framework。

1. 将本目录的 Runtime、Tests 一起复制到测试工程的 `Assets/Examples/Progress/`。Unity 导入后，在 Project 窗口用 **Create → Unity Develop Tool → Step Goal** 创建配置并设置目标值。
2. 给场景中的一个对象挂 StepCounter 并指定 Step Goal。在 UI 面板上挂 StepCounterView，指定同一个 StepCounter，将 Label Changed 的动态 string 回调绑定到文字组件的 text 属性。按钮 On Click 绑定 StepCounter.Advance。
3. Play 时点击按钮。起始显示 0／目标值，到达目标后继续点击，数字保持不变。暂时关闭视图对象，从别的按钮推进，再打开视图，应立即看到当前进度。进度的生命周期取决于持有 StepCounter 的场景对象。
4. 在 Edit Mode Test Runner 运行 `StepProgressTests`，或从目标工程根执行 `.\.unity-tools\UnityTools.ps1 unity-test --project . --editor "<匹配版本的 Unity.exe>" --platform EditMode --filter StepProgressTests`。断言检查监听者读到已更新的值，达到目标后的请求不再触发通知。

已有战令或每日任务时，由项目的任务模块处理事件、封顶、领奖与存档，界面订阅该模块并在打开时立即读取当前值。以达标需要三次的任务为例，关闭面板后推进第三次，重开应显示 3/3；再触发同一事件，检查进度、领奖状态和奖励流水。孤立的场景计数器适合原型。
