## UPSERT ParrelSync 副本就绪与并发验收
创建使用插件 ClonesManager.CreateCloneFromCurrent()。MCP for Unity 10.3 按 Application.dataPath 的 UTF-8 SHA-1 前 16 个十六进制字符标识实例；运行器同时校验 Editor 返回的实际 Assets 路径。Windows 下插件创建目录链接使用外部进程，创建方法返回时链接可能尚未可读。创建锁放在原工程 .unity-tools 中，等待副本 .clone、共享 Assets / ProjectSettings 和版本文件均就绪后再领取。副本的 .unity-test.lock 和 Temp/UnityLockfile 分别用于协调运行器和已打开的 Editor。
