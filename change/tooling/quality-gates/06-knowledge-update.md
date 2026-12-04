## UPSERT 核对 Unity Test Framework 的程序集证据
Unity 2021.3.53f1、Test Framework 1.1.33 的实际 PlayMode XML 使用 type="Assembly" 的 test-suite。name 是带 .dll 的文件名，fullname 可含副本的完整路径；测试用例通常位于其子级 TestFixture 内。可在同一批次指定真实和不存在的两个程序集来复核：引擎可能报告整体成功，运行器必须指出没有通过用例的目标。对照时把 XML 解析与 Editor 启动分别计时。
