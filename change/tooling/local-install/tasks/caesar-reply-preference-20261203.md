# 导入工程时沿用 Caesar 的回复称呼

- 任务 ID：caesar-reply-preference-20261203
- 模式：direct
- 状态：done

## 完成情况

将 Caesar 的本机回复偏好随安装模板分发。安装器复用已有同款段落，升级旧版受管规则，并同步更新工程内可独立复装的模板和安装器。

## 验证记录

- [passed] 临时最小工程的首次安装、复装与自检
  安装后的 AGENTS.override.md 含一份完整回复偏好，复装前后字节一致，团队 AGENTS.md 原样保留，--doctor 成功。
- [passed] 旧版单独成行规则升级
  临时工程使用旧版受管模板并保留自定义段落，升级后旧规则移除，原有同款偏好只出现一次，BOM、CRLF 和本机约定保留，工程内安装副本的 --doctor 成功。
- [passed] 发行工具回归
  python -B -m unittest discover -s 脚手架/测试 运行 58 项，全部通过。
- [passed] 现有本机安装
  Caesar、NPL2、SG 已同步，每个工程的 AGENTS.override.md 仅含一条同款称呼规则。分别从各工程的 UnityDevelopTool~ 运行 --doctor，均返回 0。

## 涉及文件

- AGENTS.md
- AI工具链/Codex/project-guidance.md
- Install-Codex.py
- 脚手架/测试/test_project_integration.py

## 后续事项

（无）

<!-- input-sha256: 392b329a9111e4c8863d891913bca097f3a7957d51f95efd6f81e809fe9d16e7 -->
