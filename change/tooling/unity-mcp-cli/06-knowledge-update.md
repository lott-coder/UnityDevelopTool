## TOPIC Unity编辑器自动化
## UPSERT 默认部署与逐项目核验
脚手架的 pipeline_install.py 按目标 Editor 版本判断工程包，Windows x64 客户端按用户安装。已有客户端用 help command 核对 --project-path。随附 tgz 校验后在 .unity-tools 临时目录完整解包，再发布到 Packages/com.unity.pipeline。已有工程提供的包沿用原来源。

判断实际可用时，先核对本次编译回执的工程路径与 com.unity.pipeline@版本，再在运行中的目标执行 UnityCLI.ps1 --json command --project-path <工程绝对路径> editor_status。成功回执必须来自当前工程，CLI 回包应含相同路径和预期状态。ParrelSync 副本独立复制 Packages，验证副本时核对副本自身的路径。
