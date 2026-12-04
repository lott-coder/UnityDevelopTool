## TOPIC Unity测试
## UPSERT 确认旧副本是否能复用
在原工程同步依赖后，用 Clones Manager 同步副本 Packages。运行器依据系统是否真正占用 UnityLockfile 判断 Editor 状态，再在副本测试租约内比较 manifest.json 和 packages-lock.json。诊断提供文件与包名或配置项；这两份清单的核验范围不包括包内逐文件源码。

## TOPIC 工程安装
## UPSERT 生成发版兼容清单与核验正文
留存改动前标准发行包，从新版发行根运行 python -B AI工具链/Codex/generate_upgrade_history.py --previous <旧发行目录>，再加 --check 校验。安装器读取 upgrade-history.json；在临时工程同时验证干净安装、旧版升级和定制文件冲突。日常可从任意工作目录调用工程内 UnityTools.ps1 doctor，自检会沿回执核对任务正文。遇到正文缺失或摘要不符时按提示路径查找对应备份。
