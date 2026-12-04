# 在现有 Unity 测试、规格校验与自检入口复核目标和证据

- 任务 ID：quality-checks-without-extra-runs-20261204
- 模式：direct
- 状态：done

## 完成情况

解决包内无关用例可能成为业务验收证据、状态规则只描述界面反馈、归档索引链接失效的问题。unity-test 支持一次筛选并核对多个预期程序集，规格合并复用场景解析发出非阻断提示，模块索引只在 doctor 对账。已有评审中接受风险时注明理由、影响与复查条件。兼容旧发行升级，并过滤曾导致独立安装自检偶发失败的 .ldtmp 临时文件。

## 验证记录

- [passed] 真实 Unity PlayMode 与预期程序集
  Unity 2021.3.53f1 与 Test Framework 1.1.33，在最小工程的 ParrelSync 副本执行。基线发现两个程序集；单目标只执行目标的一例；同时要求不存在的程序集时，另一例通过但运行器以 2 退出并点名缺失项；安装后的入口指定两个程序集与名字筛选后通过两例。日志和 NUnit XML 位于 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/quality-5ec8367ec31c 下的 target、final-missing、final-targets。
- [passed] 安装、升级、独立复装与索引自检
  临时项目完成目标编译并加载 MCP、启动包和 ParrelSync，旧版升级、独立复装及 --doctor 通过。故意留下孤立模块登记并删除知识链接目标后自检返回 2，修复后返回 0。独立副本放置 .ldtmp 时旧发现逻辑报缺少受管文件，新版返回 0 并保留原临时文件。证据 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/quality-5ec8367ec31c/upgrade.txt、repeat.txt、doctor-broken-index.txt、doctor-temp-before.txt 与 doctor-temp-after.txt。
- [passed] 安装入口核对规格与反例
  同份增量包含重复领取、按钮样式与扣款幂等三条规格，仅只有 UI 结果的重复领取规则收到 shop/R1 提示，校验成功。回归另覆盖同规则其他场景有状态断言的情况。证据 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/quality-5ec8367ec31c/rules-validate.txt。
- [passed] 同机工具耗时
  Windows 上新旧版本各取 9 组、每组 5 次，交替顺序，比较中位数。1000 用例 NUnit XML 的旧版、默认新版、双目标新版分别为 3.846、3.867、4.139 毫秒；100 条规格由 1.902 到 2.139 毫秒；100 模块、200 份文档的自检索引步骤由 0.310 到 38.734 毫秒。均为工具步骤，未计 Unity 启动时间。原始样本 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/quality-5ec8367ec31c/timing.json。
- [passed] 发行工具回归
  python -B -m unittest discover -s 脚手架/测试，64 项通过。证据 C:/Users/Administrator/AppData/Local/UnityDevelopTool/TestEvidence/quality-5ec8367ec31c/regression.txt。

## 涉及文件

- 脚手架/验收/run_unity_tests.py
- 脚手架/README.md
- AI工具链/归档/archive_markdown.py
- AI工具链/归档/archive_layers.py
- AI工具链/归档/格式.md
- AI工具链/agents/unity-plan-reviewer.toml
- AI工具链/agents/unity-code-reviewer.toml
- Install-Codex.py
- AI工具链/skills/unity-verify-completion/SKILL.md
- Codex适配.md
- 脚手架/测试/test_runner_results.py
- 脚手架/测试/test_three_layers.py
- 脚手架/测试/test_project_integration.py

## 后续事项

（无）

<!-- input-sha256: 46449cc5aa73ec4339b408dffbca7933c3af8b15a453753e0d31a8a3cf01a12e -->
