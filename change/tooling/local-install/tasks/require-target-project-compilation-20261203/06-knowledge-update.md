## UPSERT 定位本机插件导入的编译结果
从目标工程的 .unity-tools/compile/ 核对安装输出指向的回执，其中 token、project、unity 和 passed 必须对应本次请求。已打开的目标在编译事件结束并恢复空闲后检查整个工程的脚本编译状态及三个插件；关闭的目标由匹配版本的 Editor 批处理验证。批处理缺少回执或退出失败时查对应 .log 的首个编译错误。Windows 上批处理编译失败后 Temp/UnityLockfile 可能仍存在；以操作系统的共享占用判断 Editor 是否仍运行，保留锁文件原件。
