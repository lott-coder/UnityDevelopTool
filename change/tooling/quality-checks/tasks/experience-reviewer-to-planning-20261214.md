# 独立体验评审转入策划工作区

- 任务 ID：experience-reviewer-to-planning-20261214
- 模式：direct
- 状态：done

## 完成情况

按用户指定将 unity-experience-reviewer 原样移入 Unity资深策划/.codex/agents，移除程序发行清单、角色源及相应调用说明。保留程序侧联调核验和既有工程中的本地文件，补充旧版升级指纹及安装回归。

## 验证记录

- [passed] 角色发现与工作区边界
  源文件迁移前后 SHA-256 一致。Codex debug prompt-input 在策划根的 Available roles 列出该角色，在程序发行根没有列出。策划入口及引用通过，未实际委派评审。
- [passed] 安装、升级与回归
  程序工具 91 项和策划工具 23 项通过。临时最小工程验证新装仅 5 个程序角色、重复安装、由迁移前版本升级、保留本地自定义角色、发行及独立副本 doctor。升级指纹 --check 通过。安装测试使用现有夹具模拟 Unity 进程，未改真实游戏工程。

## 涉及文件

- AI工具链/agents/unity-experience-reviewer.toml
- AI工具链/Codex/catalog.json
- AI工具链/Codex/upgrade-history.json
- AI工具链/Codex/项目工具.md.in
- AI工具链/README.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- 开发规范/skill-agent-usage.md
- README.md
- 适配说明.md
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/test_capabilities.py

## 后续事项

（无）

<!-- input-sha256: b698a823c6b50dd625a1e5c9d5cc7fe91843ca6ce5c070faf34aec34f5360504 -->
