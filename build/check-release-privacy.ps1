#requires -Version 7.0
<#
.SYNOPSIS
    出包隐私闸：检查产物目录里是否混入了个人路径、个人账号或本机环境痕迹。

.DESCRIPTION
    PyInstaller 会把 site-packages 里的 dist-info 元数据原样带进产物，
    而 *.dist-info\RECORD 记录的是安装时的绝对路径。若打包机上的 Python
    装在某个带用户名的目录下，RECORD 就会把用户名和整条路径写进发行包。

    本脚本只读，不修改任何文件。命中任一条即退出码 1，出包流程应当中止。

.EXAMPLE
    pwsh -File build\check-release-privacy.ps1 -DistDir '<输出目录>\无线麦MH-mic 1.1.4'
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$DistDir
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $DistDir -PathType Container)) {
    Write-Host "产物目录不存在：$DistDir"
    exit 2
}

# 禁用串。只列会造成本机环境泄露的片段；许可证文本里的人名
# （如 Python 许可证里提到的 Richard Stallman）不在其列。
#
# 刻意不在这里写死任何具体邮箱地址：一旦写死，隐私闸自己的源码就成了泄露源，
# 脚本本身变成下一个要被清除的对象。个人邮箱改用下面的域名正则识别。
# 同理不写死本机盘符：只拦「某盘符下的源码目录名」这一特征片段。
$forbidden = @(
    'sandbox_runtime'
    'pyc-cache'
    ':\代码\'
)

# 常见个人邮箱域名。命中即视为个人邮箱进了产物。
$personalMailPattern = '(?i)[A-Za-z0-9._%+\-]+@(?:qq|163|126|sina|sohu|foxmail|yeah|aliyun)\.(?:com|cn|net)'

# 形如 Users\<某个名字>\AppData 的绝对用户目录痕迹（正斜杠与反斜杠都算）。
# 尖括号、星号这类占位符写法（文档里的“Users\<用户名>\AppData”）不算泄露，排除掉。
$userDirPattern = '(?i)Users[\\/][^\\/\s"'']+[\\/]AppData'
$placeholderPattern = '(?i)Users[\\/][<*%]'

$textExtensions = @(
    '', '.txt', '.md', '.rst', '.json', '.py', '.pyi', '.pyc', '.cfg', '.ini',
    '.toml', '.yml', '.yaml', '.xml', '.html', '.css', '.js', '.csv', '.log'
)

$findings = New-Object System.Collections.Generic.List[string]
$scanned = 0
$skipped = 0

foreach ($file in (Get-ChildItem -LiteralPath $DistDir -Recurse -File -ErrorAction SilentlyContinue)) {
    if ($file.Length -gt 20MB) { $skipped++; continue }
    if ($textExtensions -notcontains $file.Extension.ToLowerInvariant()) { $skipped++; continue }

    try {
        $bytes = [System.IO.File]::ReadAllBytes($file.FullName)
    } catch {
        $skipped++
        continue
    }

    # 含 NUL 字节的按二进制处理，跳过
    if ([Array]::IndexOf($bytes, [byte]0) -ge 0) { $skipped++; continue }

    $text = [System.Text.Encoding]::UTF8.GetString($bytes)
    $scanned++

    foreach ($needle in $forbidden) {
        if ($text.Contains($needle)) {
            $findings.Add(('{0}  ← 命中禁用串「{1}」' -f $file.FullName.Replace($DistDir + '\', ''), $needle))
        }
    }

    $m = [regex]::Matches($text, $userDirPattern) | Where-Object { $_.Value -notmatch $placeholderPattern }
    if ($m.Count -gt 0) {
        $findings.Add(('{0}  ← 命中用户目录痕迹 {1} 处（示例：{2}）' -f $file.FullName.Replace($DistDir + '\', ''), $m.Count, $m[0].Value))
    }

    $pm = [regex]::Matches($text, $personalMailPattern)
    if ($pm.Count -gt 0) {
        $findings.Add(('{0}  ← 命中个人邮箱 {1} 处（示例：{2}）' -f $file.FullName.Replace($DistDir + '\', ''), $pm.Count, $pm[0].Value))
    }

    # dist-info\RECORD 的第一列必须是包内相对路径；出现盘符或前导斜杠即为绝对路径泄露
    if ($file.Name -eq 'RECORD' -and $file.DirectoryName -like '*dist-info*') {
        $bad = @($text -split "`n" | Where-Object {
                $t = $_.Trim()
                $t -and ($t -match '^[A-Za-z]:\\' -or $t -match '^/')
            })
        if ($bad.Count -gt 0) {
            $findings.Add(('{0}  ← RECORD 含 {1} 条绝对/上级路径（示例：{2}）' -f $file.FullName.Replace($DistDir + '\', ''), $bad.Count, $bad[0]))
        }
    }
}

Write-Host "扫描文本文件 $scanned 个，跳过 $skipped 个。"

if ($findings.Count -gt 0) {
    Write-Host ''
    Write-Host "隐私闸未通过，发现 $($findings.Count) 处问题："
    foreach ($f in $findings) { Write-Host "  - $f" }
    Write-Host ''
    Write-Host '这些内容不能进入发行包，先清洗再出包。'
    exit 1
}

Write-Host '隐私闸通过：未发现个人路径、个人账号或本机环境痕迹。'
exit 0
