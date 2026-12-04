# 升级配表说明并保留项目人工出表入口

- 任务 ID：caesar-table-authoring-guides-20261204
- 模式：direct
- 状态：done

## 完成情况

纠正发行手册只以 Luban 概括 Caesar 配表的表述，分别记录原有 Excel 宏表、Luban 批处理和多语言收集入口。TSV 转换限于旧表迁移或独立原型。安装器补充对应旧手册与安装副本的标准内容指纹，使已有工程可正常升级；安装冲突处理、数据格式与人工出表流程沿用原行为。

## 验证记录

- [passed] Caesar 人工入口核对
  只读检查三份原始 .xlsm 的控件名及宏绑定，与 Luban 配置、批处理、原有多语言操作说明和收集工具交叉核对；项目知识页已补充，文档引用皆可定位。D:/Test/UnityDevelopTool-Evidence/table-guide-1796348626080/entry-verification.txt
- [passed] 安装、旧版升级、重复安装与 --doctor
  Unity 2021.3.53f1 两个临时目标工程。干净安装、旧版升级及独立复装都完成目标编译，Unity MCP、自动启动包和 ParrelSync 加载确认。两处工具副本中四份新版手册与发行文件一致，独立自检通过，自定义内容得到冲突保护。D:/Test/UnityDevelopTool-Evidence/table-guide-1796348626080/clean-install.log、upgrade.log、reinstall.log、doctor.log、custom-protection.log
- [passed] 发行包 Python 回归
  70/70 通过。D:/Test/UnityDevelopTool-Evidence/table-guide-1796348626080/regression.log

## 涉及文件

- Install-Codex.py
- 脚手架/README.md
- 脚手架/ExcelToUnity/README.md
- 系统设计/16-配置表桥接.md
- 开发规范/build.md

## 后续事项

（无）

<!-- input-sha256: 44799e7adc7db1bc37a182655b7538bce416d41958f615afd024236e881dbcd3 -->
