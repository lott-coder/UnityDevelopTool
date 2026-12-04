# 工程和分发目录

先遵循宿主工程的 Assets/Scripts、Editor、Resources、StreamingAssets、Packages 或自定义分层。平台 SDK、生成数据、编辑器工具与运行时代码分别确认归属。工具安装到工程后的 .agents/skills 与 .codex/agents 供 Codex 发现；.unity-tools 保存辅助程序与技术手册，均在 Assets 之外。

## 工程检查

验包时检查 Player 的程序集依赖、资源包和渠道宏。调试命令必须只出现在团队指定的调试构建路径中。
