# 定位与版本工具

先读 ProjectSettings/ProjectVersion.txt、根项目约定、Packages/manifest.json 和锁文件。检索从 Assets、Packages、ProjectSettings 和项目的表源开始，工程生成目录仅作为错误定位和编译证据。用 rg --files 确认文件，再查符号和调用者。Git 项目核对暂存、未暂存和新增文件；SVN 工作副本用 svn status、svn diff 并单独检查新增项。第三方与生成文件的改动追到实际源头。

## 工程检查

打开另一个渠道工作副本时，记录真实工程根、版本、启用场景与数据源；相同类名需用 asmdef 和命名空间消歧。

## SVN 提交说明

Windows 上实测 SVN 1.8.0 通过 `-m` 接收中文时，把本机 CP936（GBK）字节当作西文字符写进了 `svn:log`。例如“战斗”变成“Õ½¶·”。这种情况下，不同客户端读到的仓库原文已经是乱码，终端显示和提交退出码都不能验证说明。

用户要求提交时，先用 `svn status` 和 `svn diff` 核对本次路径。把说明写入工作副本外的 UTF-8 无 BOM 文件，以 UTF-8 严格读回并与原文比较，再指定文件编码提交。下面的 PowerShell 片段从工程根运行，替换说明和目标路径。若 `svn.exe` 未加入 PATH，给 `$svn` 指定其实际路径。

```powershell
$svn = (Get-Command svn.exe).Source
$message = '战斗：修复攻击范围提示'
$targets = @('Assets/Scripts/Battle.cs')
$utf8 = [System.Text.UTF8Encoding]::new($false, $true)
$file = [System.IO.Path]::GetTempFileName()
try {
    [System.IO.File]::WriteAllText($file, $message, $utf8)
    if (![string]::Equals([System.IO.File]::ReadAllText($file, $utf8), $message, [StringComparison]::Ordinal)) {
        throw 'SVN 提交说明写入后与原文不符'
    }
    & $svn commit --encoding UTF-8 --file $file -- @targets
    if ($LASTEXITCODE -ne 0) { throw '请检查 SVN 提交结果' }
} finally {
    [System.IO.File]::Delete($file)
}
```

记录提交命令返回的修订号。从同一工作副本按该号回读 `svn:log`，避免并发提交导致 HEAD 指向其他修订。以下 Python 片段中，`svn` 是本次客户端路径，`revision` 是修订号数字，`message` 是提交前的 Unicode 原文。直接解析 XML 字节，只统一换行符，保留空白和标点。

```python
import subprocess
import xml.etree.ElementTree as ET

xml = subprocess.check_output([
    svn, 'propget', '--revprop', '--xml', '-r', str(revision), 'svn:log', '--', '.',
])
props = ET.fromstring(xml).find('revprops')
if props is None or props.get('rev') != str(revision):
    raise ValueError(f'没有读到 r{revision} 的修订属性')
actual = props.findtext("property[@name='svn:log']")
if actual != message.replace('\r\n', '\n').replace('\r', '\n'):
    raise ValueError(f'r{revision} 提交说明不符：期望 {message!r}，仓库 {actual!r}')
```

只有回读相符才报告说明已验证。如果修订已生成而回读失败，记录修订号和错误，仅重试读取。纠正已发布的历史说明需要另行授权。
