# 随脚手架默认安装 Pipeline CLI 并在目标工程验证

- 任务 ID：pipeline-default-install-20261204
- 模式：direct
- 状态：done

## 完成情况

此前开发工具只分发客户端安装脚本和 Pipeline 归档，普通同步后工程可能仍没有可连接的 Pipeline 服务。现在 Windows x64 自动准备用户客户端，Unity 2021.3 默认补齐本机嵌入包并沿用工程已有来源，目标编译回执核对包的实际加载版本。

## 验证记录

- [passed] 默认安装、独立复装与自检
  在临时 Unity 2021.3.53f1 工程运行预览、真实安装、独立复装及 --doctor。预览未写入，复装保留嵌入包；两次独立编译回执均含 com.unity.pipeline@0.7.0-exp.1-compat2021.6。测试工程已清理。
- [passed] 缺客户端的 Windows x64 用户
  隔离 LOCALAPPDATA，仅对本用例替代 Unity 编译边界。dry-run 与 doctor 都未写入缺失客户端，doctor 报缺失。默认安装从 Unity CDN 下载经校验的版本 1.0.0。复装保留原 EXE，最后 doctor 通过。
- [passed] 工具回归与发布入口
  python -B -m unittest discover -s 脚手架/测试 通过 78 项，包含宿主依赖保留、版本边界及旧回执拒绝。Install-Codex.cmd --project Caesar --doctor 和旧版升级指纹 --check 通过。
- [passed] 目标工程 Caesar
  D:\UnityProject\Caesar 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/37c52a5cee67431d9f01f69109ef84fa.json。
- [passed] 目标工程 Caesar2026
  D:\UnityProject\CaesarRemaster\Client\Caesar2026 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/393cca21c1274e9692a84f5428df0686.json。
- [passed] 目标工程 MiddleAge
  D:\UnityProject\MiddleAge 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/f877346db7c44070a15828aa8aa4af1e.json。
- [passed] 目标工程 NPL2
  D:\UnityProject\NPL2 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/3604d3c4e0e54caaa6472da02502caef.json。
- [passed] 目标工程 SD
  D:\UnityProject\SD 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/f51d8dd5f6ec448aa3fd3fe4e44dd395.json。
- [passed] 目标工程 SG
  D:\UnityProject\SG 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/3b6936aba120400dbcb19ae8d88814a2.json。
- [passed] 目标工程 UnityPro
  D:\UnityProject\SG2\UnityPro 在 Unity 2021.3.53f1 编译并确认 com.coplaydev.unity-mcp@10.3.0, com.unitydeveloptool.mcp-startup@1.0.0, com.veriorpies.parrelsync@1.5.2, com.unity.pipeline@0.7.0-exp.1-compat2021.6。独立 --doctor 通过。CLI editor_status 按同一路径返回 ready。编译回执 .unity-tools/compile/e11eeb39566f41a68b10657fa8be19ea.json。

## 涉及文件

- Install-Codex.py
- AI工具链/Codex/mcp_install.py
- AI工具链/Codex/install_compile.py
- 脚手架/UnityCLI/pipeline_install.py
- 脚手架/UnityMCP/Startup/Editor/InstallCompilation.cs
- 脚手架/UnityCLI/README.md
- 脚手架/UnityMCP/README.md
- 脚手架/README.md
- AGENTS.md
- AI工具链/Codex/project-guidance.md
- AI工具链/Codex/upgrade-history.json
- README.md
- Codex适配.md
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/test_install_compile.py
- 脚手架/测试/test_capabilities.py
- 脚手架/测试/install_fixture.py

## 后续事项

（无）

<!-- input-sha256: 345d7dc14d7db270b5034b3fb78ab135c310f3300cc3cae639a14986ca844759 -->
