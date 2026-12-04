# 在同一 ParrelSync 副本配合使用 MCP 和 Pipeline CLI

- 任务 ID：pipeline-cli-mcp-20261204
- 模式：direct
- 状态：done

## 完成情况

为需要重复执行和 JSON 采样的工程分发 Windows Unity CLI 1.0.0 校验安装器、显式启动入口及 Unity 2021.3 Pipeline 兼容包。工程指引按任务选择 MCP、Pipeline CLI 或原测试入口。升级自检忽略安装时观察到的短暂 .ldenc 文件。

## 验证记录

- [passed] 目标副本的双通道
  Windows x64，MiddleAge_clone_0，Unity 2021.3.53f1。MCP for Unity 10.3.0 返回副本路径，加载启动场景后 MCP 和 Pipeline CLI 1.0.0 返回 Assets/Scenes/StartScene.unity、3 个根对象及无未保存修改。CLI editor_status 为 ready，get_performance_stats 返回内存数据，未知命令退出 13。副本正常退出。
- [passed] UPM 发布包
  归档内 466 个文件逐一匹配 MiddleAge 兼容包的源文件，SHA-256 为 5a84eaf4cfc48f8a546afb02818467bf29e2983bf6603e082913d0c44fc3df8b。Unity 2021.3.53f1 在临时工程解析 local-tarball、编译 Unity.Pipeline.Editor.dll 并退出 0。
- [passed] 命令入口与下载
  Windows PowerShell 5.1 在临时用户目录从固定 CDN 下载并校验，版本回读 1.0.0。重复安装保留文件，遇到不同的现有客户端会保留原件并报告，缺少可执行文件的启动器退出 4。
- [passed] 工程安装、升级与复装
  通过上一发行快照的安装、升级、复装和工程独立 --doctor。检查两个安装副本的脚手架文件均与发行内容一致，普通部署不会向 Packages 自动加入 Pipeline。另在使用工程现行 Test Framework 1.1.33 的最小工程实际完成安装与复装，两次编译均确认 MCP 10.3.0、启动包 1.0.0 和 ParrelSync 1.5.2 加载，独立 --doctor 退出 0。
- [passed] 回归
  python -B -m unittest discover -s 脚手架/测试 通过 77 项，包含分发包内容、自检及短暂 .ldenc 文件。

## 涉及文件

- 脚手架/UnityCLI/Install-UnityCLI.ps1
- 脚手架/UnityCLI/UnityCLI.ps1
- 脚手架/UnityCLI/com.unity.pipeline-0.7.0-exp.1-compat2021.6.tgz
- 脚手架/UnityCLI/README.md
- 脚手架/README.md
- 脚手架/UnityMCP/README.md
- AGENTS.md
- AI工具链/Codex/project-guidance.md
- AI工具链/Codex/upgrade-history.json
- Install-Codex.py
- 脚手架/测试/test_capabilities.py
- 脚手架/测试/test_project_integration.py

## 后续事项

（无）

<!-- input-sha256: cb95301a9c68cb9609df2ef868898d4d4d751c79c1b8390cada9cca7808dc750 -->
