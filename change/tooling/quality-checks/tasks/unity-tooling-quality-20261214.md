# 补齐受管插件自检、测试日志诊断与成品体验评审

- 任务 ID：unity-tooling-quality-20261214
- 模式：direct
- 状态：done

## 完成情况

受管 MCP 和 Pipeline 包只看少数入口会漏掉运行时缺件。安装器按固定包清单离线核对文件，缺失时补件，本地修改只提示。批量复用目录元数据，减少重复文件属性访问。unity-test 保留原测试判定，另报托管异常，支持严格模式。增加可独立调用的体验评审角色和接入复验指引。

## 验证记录

- [passed] 发行回归与独立安装
  Python 3.12.14 在工作区和系统临时目录分别运行 91 项测试，最终两轮通过。早期回归中个别复装和自检用例出现过间歇失败，增加了诊断及缺件复查。最小临时工程覆盖旧版安装、升级、复装、独立 doctor、改动保留和两类自检问题共存。测试夹具模拟客户端与编译边界，未启动真实 Editor。
- [passed] 库存与兼容
  固定 MCP 744 个文件、Pipeline 466 个文件，generate_package_inventory.py --check 与上一版 09c5816 的 generate_upgrade_history.py --check 均通过。6 个 Agent TOML 与登记名称一致。
- [passed] 日志诊断
  只读回放驮春记的 12 份既有 Editor.log，11 份同时具有指定转换异常和 Pipeline 调用栈，对应 XML 均通过。严格与默认模式、未知异常、空日志和原测试失败优先级有回归覆盖。
- [passed] 同机工具耗时
  Windows 临时工程，按旧版安装后原地升级，各预热一次后每项测 5 次，含 Python 进程启动。旧版与新版自检中位数 0.566 秒与 0.481 秒，重复安装 0.618 秒与 0.559 秒。使用安装夹具，排除 Unity 编译与客户端下载。

## 涉及文件

- AI工具链/Codex/catalog.json
- AI工具链/Codex/mcp_install.py
- AI工具链/Codex/upgrade-history.json
- AI工具链/Codex/项目工具.md.in
- AI工具链/README.md
- AI工具链/skills/unity-verify-completion/SKILL.md
- Codex适配.md
- Install-Codex.py
- README.md
- 开发规范/skill-agent-usage.md
- 脚手架/README.md
- 脚手架/测试/test_project_integration.py
- 脚手架/测试/test_runner_results.py
- 脚手架/验收/run_unity_tests.py
- 适配说明.md
- AI工具链/Codex/generate_package_inventory.py
- AI工具链/Codex/packages/embedded-files.json
- AI工具链/agents/unity-experience-reviewer.toml

## 后续事项

- 真实工程升级时仍需按目标工程验收。日志分类没有修复上游 Pipeline 异常，独立评审未验证游戏手感或设备帧率。

<!-- input-sha256: ce0afea32ad11f244a4b4282a3e9388fad4daff52138bd9b80498ff5ad815845 -->
