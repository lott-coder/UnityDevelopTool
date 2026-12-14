# Unity测试

## ParrelSync 副本就绪与并发验收

创建使用插件 ClonesManager.CreateCloneFromCurrent()。MCP for Unity 10.3 以 Application.dataPath 的 UTF-8 SHA-1 前 16 个十六进制字符标识实例，运行器同时校验 Editor 的实际 Assets 路径。原工程 .unity-tools/parrelsync-create.lock 协调副本编号、扩容和领取，启动测试之前释放。每次运行单独持有副本 .unity-test.lock，并检查 Temp/UnityLockfile。Windows 的目录链接可能晚于创建方法返回，必须比较创建前后的有效目录集合，不能用之前已经存在的副本判断本次创建成功。验证真实并发可让两个用例分别原子发布本副本路径，在退出 Play 前各自断言已看到另一个不同的副本。

## 核对 Unity Test Framework 的程序集证据

Unity 2021.3.53f1、Test Framework 1.1.33 的实际 PlayMode XML 使用 type="Assembly" 的 test-suite。name 是带 .dll 的文件名，fullname 可含副本的完整路径；测试用例通常位于其子级 TestFixture 内。可在同一批次指定真实和不存在的两个程序集来复核：引擎可能报告整体成功，运行器必须指出没有通过用例的目标。对照时把 XML 解析与 Editor 启动分别计时。

## 确认旧副本是否能复用

在原工程同步依赖后，用 Clones Manager 同步副本 Packages。运行器依据系统是否真正占用 UnityLockfile 判断 Editor 状态，再在副本测试租约内比较 manifest.json 和 packages-lock.json。诊断提供文件与包名或配置项；这两份清单的核验范围不包括包内逐文件源码。

## 业务通过与工具异常分别定位

Editor.log 中 ExecutionEngineException 的 String conversion error 只有在同一异常栈出现 Unity.Pipeline.RuntimePipelineDriver.ShouldScanForCodeReload 时才归为已知类别。先按行号确认异常所在阶段，再结合实际调用判断影响。只凭非英文目录或一条错误消息无法确定根因。严格模式适用于要求日志未发现托管异常的场合。
