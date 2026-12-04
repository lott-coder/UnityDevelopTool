# 脚手架支持按目录检查 Prefab 和按固定面板负载采样

- 任务 ID：scaffold-adoption-20261204
- 模式：direct
- 状态：done

## 完成情况

已有任务、加载和配表系统的工程可以直接复用验收场景。Prefab 检查增加选中目录递归并按路径去重，保留原菜单；可选的面板负载用实际启停与 Canvas 更新生成可比较的采样。安装器识别上一版脚手架并升级工程内工具副本。

## 验证记录

- [passed] Unity 2021.3.53f1 ParrelSync 副本 Edit Mode
  2/2。通过实际菜单混选父目录、子目录和 Prefab，3 个文件、4 个节点，报告缺脚本与未激活子节点的必填空引用各一次。复验单个正常 Prefab、空目录、扫描前后资产一致和任务进度用例。D:/Test/UnityDevelopTool-Evidence/adoption-1796347709214/EditMode-nwnkek7m/results.xml
- [passed] Unity 2021.3.53f1 ParrelSync 副本 Play Mode 和采样比较入口
  4/4。面板两次采集各预热 2 帧、正式采样 20 帧，核对回调次数、开关恢复、中断及无效层级保护。启动用例覆盖切号、重试和晚订阅。比较器按默认阈值将两项指标标为 NOISE，未据此评估项目性能。D:/Test/UnityDevelopTool-Evidence/adoption-1796347709214/PlayMode-xul8y56q/results.xml 和 D:/Test/UnityDevelopTool-Evidence/adoption-1796347709214/compare.log
- [passed] 临时目标工程安装、上版升级、重复安装和独立自检
  新安装、升级和独立复装均完成目标脚本编译并确认三个插件加载。独立 --doctor 返回 0。D:/Test/UnityDevelopTool-Evidence/adoption-1796347709214/fresh.log、upgrade.log、fresh-reinstall.log、fresh-doctor.log
- [passed] 发行根运行 Python 全量工具回归
  65/65 通过。D:/Test/UnityDevelopTool-Evidence/adoption-1796347709214/regression-current.log

## 涉及文件

- Install-Codex.py
- 脚手架/README.md
- 脚手架/功能模块/README.md
- 脚手架/两阶段启动/README.md
- 脚手架/性能基准/README.md
- 脚手架/ExcelToUnity/README.md
- 脚手架/Prefab检查/com.unitydeveloptool.prefab-audit/Editor/PrefabAuditMenu.cs
- 脚手架/Prefab检查/com.unitydeveloptool.prefab-audit/README.md
- 脚手架/Prefab检查/com.unitydeveloptool.prefab-audit/package.json
- 脚手架/性能基准/UnityPerfPanelWorkload.cs

## 后续事项

（无）

<!-- input-sha256: d831bd3b8f174e84e3093f95c2164be137aaaf25ba3b328798c717e64b04e03c -->
