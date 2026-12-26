# MH-mic 构建后处理：把随包必须提供的许可证、版权声明与第三方许可
# 汇集到产物根目录的“说明与许可”文件夹。
#
# 用法：
#   pwsh -File build\stage-notices.ps1 -DistDir 'D:\MH-MIC\MH-mic 1.0.5'
#
# 设计原则：
# 1. 许可证与声明一律从仓库现有位置复制，不在这里另存副本，避免两份内容漂移；
# 2. 任何一项缺失都直接报错退出，不允许“少带一个也能出包”；
# 3. 只写文字与许可证，不含任何联系方式、收款码或上游支持渠道。

param(
    [Parameter(Mandatory = $true)]
    [string]$DistDir
)

$ErrorActionPreference = 'Stop'

$Here = $PSScriptRoot
$RC003Root = Split-Path -Parent $Here
$RepoRoot = (Resolve-Path (Join-Path $RC003Root '..\..\..')).Path
$TargetRoot = Join-Path $DistDir '说明与许可'

if (-not (Test-Path -LiteralPath $DistDir)) {
    throw "产物目录不存在：$DistDir"
}

# 仓库内源文件 -> 产物内文件名（null 表示保持原名）
$Files = @(
    @{ Source = (Join-Path $RepoRoot 'LICENSE.md');              Name = 'LICENSE.txt' },
    @{ Source = (Join-Path $RepoRoot 'COPYRIGHT.md');            Name = 'COPYRIGHT.txt' },
    @{ Source = (Join-Path $RepoRoot 'ASSET_LICENSES.md');       Name = 'ASSET_LICENSES.md' },
    @{ Source = (Join-Path $RepoRoot 'THIRD_PARTY_NOTICES.md');  Name = 'THIRD_PARTY_NOTICES.md' },
    @{ Source = (Join-Path $RepoRoot 'THIRD_PARTY_SOURCE.md');   Name = 'THIRD_PARTY_SOURCE.md' },
    @{ Source = (Join-Path $RC003Root 'ATTRIBUTION.md');         Name = 'ATTRIBUTION.md' },
    @{ Source = (Join-Path $RC003Root '说明与许可\使用说明.txt'); Name = '使用说明.txt' }
)

$ThirdPartyLicenses = Join-Path $RepoRoot 'THIRD_PARTY_LICENSES'

foreach ($item in $Files) {
    if (-not (Test-Path -LiteralPath $item.Source)) {
        throw "缺少必须随包提供的文件：$($item.Source)"
    }
}
if (-not (Test-Path -LiteralPath $ThirdPartyLicenses)) {
    throw "缺少第三方许可证目录：$ThirdPartyLicenses"
}

if (Test-Path -LiteralPath $TargetRoot) {
    Remove-Item -LiteralPath $TargetRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $TargetRoot | Out-Null

foreach ($item in $Files) {
    Copy-Item -LiteralPath $item.Source -Destination (Join-Path $TargetRoot $item.Name) -Force
}
Copy-Item -LiteralPath $ThirdPartyLicenses -Destination $TargetRoot -Recurse -Force

$count = (Get-ChildItem -LiteralPath $TargetRoot -Recurse -File).Count
Write-Output "说明与许可 已就绪：$TargetRoot（$count 个文件）"
