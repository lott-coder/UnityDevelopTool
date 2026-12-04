# 各 Unity 工程按源表和加载格式选择出表入口

- 任务 ID：project-specific-luban-20261204
- 模式：direct
- 状态：done

## 完成情况

把日常配表规则写入发行根与安装后的工程指引，并在脚手架、构建规范和配置表桥接说明中说明如何选择 Luban 生成目标。Caesar 的宏表和多语言操作保留为实例。安装器识别前一版安装副本、受管指引与手册的指纹，允许升级并保护用户修改。

## 验证记录

- [passed] SG 与 SG2 的生成入口和实际加载格式
  只读核对 SG/Assets/Scripts/Tables/GameTables.cs:24、SG2/UnityPro/Assets/Scripts/Tables/GameTables.cs:34 与各自 Tables/luban.conf、gen_json.bat 和 gen_bytes.bat。两工程客户端均加载 JSON，SG2 的 Tables 与 UnityPro 同级。没有运行业务工程出表脚本。
- [passed] 临时目标工程安装、升级、独立复装和自检
  Unity 2021.3.53f1 临时工程三次目标编译均成功并确认三个插件加载。前一版内容升级后核对两处手册、工程指引与原有个人段落；独立复装无文件变更、--doctor 返回 0，自定义手册返回冲突并保留原文。日志和三份回执保存在 D:/Test/UnityDevelopTool-Evidence/project-table-generation-b9b83fc9。
- [passed] 发行回归
  70/70 通过。首轮 Git 工程独立安装的自检未通过，单项复测通过，全套重跑耗时 55.286 秒通过。证据见 D:/Test/UnityDevelopTool-Evidence/project-table-generation-b9b83fc9/regression-final.log。

## 涉及文件

- AGENTS.md
- AI工具链/Codex/project-guidance.md
- 脚手架/ExcelToUnity/README.md
- 脚手架/README.md
- 开发规范/build.md
- 系统设计/16-配置表桥接.md
- Install-Codex.py

## 后续事项

（无）

<!-- input-sha256: 66cd40b856ddeb526b00dc239223e70ec3b31d476c6ba1c6071ff60072452fb4 -->
