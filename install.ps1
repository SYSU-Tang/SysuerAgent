#Requires -Version 5.1
<#
.SYNOPSIS
    把 sysuer-assistant Agent Skill 安装到 Agent 的 skills 目录，并装齐 Python 依赖。

.DESCRIPTION
    在仓库根目录执行：
        powershell -ExecutionPolicy Bypass -File install.ps1
        powershell -ExecutionPolicy Bypass -File install.ps1 -Global

.PARAMETER Target
    安装目录，默认为当前项目的 .agents\skills\sysuer-assistant。

.PARAMETER Global
    安装到用户主目录下的 .agents\skills\sysuer-assistant，所有项目可用。

.PARAMETER Python
    指定 Python 解释器，需 3.11+，默认自动选择 py -3.11 / py -3 / python / python3。

.PARAMETER NoDeps
    跳过 Python 依赖安装。

.PARAMETER NoCheck
    跳过安装后的自检。

.PARAMETER WithPrompt
    同时把 agents\AGENTS.md 复制为指定的系统提示词文件。

.PARAMETER Force
    目标目录已存在且内容不属于本 Skill 时强制覆盖。

.PARAMETER Help
    显示帮助。
#>
param(
    [string]$Target,
    [switch]$Global,
    [string]$Python,
    [switch]$NoDeps,
    [switch]$NoCheck,
    [string]$WithPrompt,
    [switch]$Force,
    [switch]$Help
)

$SkillName = 'sysuer-assistant'
$RepoDir = $PSScriptRoot
if (-not $RepoDir) { $RepoDir = (Get-Location).Path }

function Show-Help {
    Write-Host @'
用法：powershell -ExecutionPolicy Bypass -File install.ps1 [选项]

选项：
  -Target <目录>      安装目录（默认 .\.agents\skills\sysuer-assistant）
  -Global             安装到 $HOME\.agents\skills\sysuer-assistant
  -Python <命令>      指定 Python 解释器（默认自动选择，需 3.11+）
  -NoDeps             跳过 Python 依赖安装
  -NoCheck            跳过安装后的自检
  -WithPrompt <文件>  同时把 agents\AGENTS.md 复制为指定的系统提示词文件
  -Force              目标目录已存在且内容不属于本 Skill 时强制覆盖
  -Help               显示本帮助

安装内容：
  <目标目录>\SKILL.md                Skill 入口
  <目标目录>\references\             业务参考
  <目标目录>\README.md               模块使用指南
  <目标目录>\scripts\                Python 包 sysuer_assistant 及其依赖声明
'@
}

function Stop-Install {
    param([string]$Message)
    Write-Host "错误：$Message" -ForegroundColor Red
    exit 1
}

function Write-WarningLine {
    param([string]$Message)
    Write-Host "注意：$Message" -ForegroundColor Yellow
}

if ($Help) {
    Show-Help
    exit 0
}

if ($Target) {
    $targetDir = $Target
} elseif ($Global) {
    $targetDir = Join-Path $HOME (Join-Path '.agents\skills' $SkillName)
} else {
    $targetDir = Join-Path (Get-Location).Path (Join-Path '.agents\skills' $SkillName)
}

$srcSkill = Join-Path $RepoDir 'skill'
$srcPkg = Join-Path $RepoDir 'script'
$srcPrompt = Join-Path $RepoDir 'agents\AGENTS.md'

if (-not (Test-Path -LiteralPath (Join-Path $srcSkill 'SKILL.md'))) {
    Stop-Install "缺少 $srcSkill\SKILL.md，请在仓库根目录运行本脚本"
}
if (-not (Test-Path -LiteralPath (Join-Path $srcPkg 'requirements.txt'))) {
    Stop-Install "缺少 $srcPkg\requirements.txt，请在仓库根目录运行本脚本"
}
if (-not (Test-Path -LiteralPath (Join-Path $srcPkg 'sysuer_assistant\__main__.py'))) {
    Stop-Install "缺少 Python 包源码 $srcPkg\sysuer_assistant"
}

# 解析 Python 解释器：返回解释器绝对路径、是否 free-threaded、是否满足版本要求
function Get-PythonInfo {
    param([string[]]$Command)
    $exe = $Command[0]
    $pre = @()
    if ($Command.Count -gt 1) { $pre = $Command[1..($Command.Count - 1)] }
    $probe = "import sys, sysconfig; print(sys.executable); print(int(bool(sysconfig.get_config_var('Py_GIL_DISABLED')))); print(int(sys.version_info[:2] >= (3, 11)))"
    $out = @(& $exe @pre -c $probe 2>&1)
    if ($LASTEXITCODE -ne 0 -or $out.Count -lt 3) { return $null }
    $tail = @($out | Select-Object -Last 3)
    return [pscustomobject]@{
        Exe          = ([string]$tail[0]).Trim()
        FreeThreaded = (([string]$tail[1]).Trim() -eq '1')
        Supported    = (([string]$tail[2]).Trim() -eq '1')
    }
}

function Test-PipAvailable {
    param([string]$Exe)
    & $Exe -m pip --version 2>&1 | Out-Null
    return ($LASTEXITCODE -eq 0)
}

if ($Python) {
    if (-not (Get-Command $Python -ErrorAction SilentlyContinue)) {
        Stop-Install "指定的解释器不可用：$Python"
    }
    $pyInfo = Get-PythonInfo @($Python)
    if (-not $pyInfo) {
        Stop-Install "指定的解释器不可用或版本过低：$Python"
    }
    if (-not $pyInfo.Supported) {
        Stop-Install "$Python 版本过低，需要 Python 3.11 或更高版本"
    }
    if ($pyInfo.FreeThreaded) {
        Stop-Install "$($pyInfo.Exe) 是 free-threaded 构建，导入本模块会崩溃，请改用常规（GIL）版本，或用 -Python 指定其他解释器"
    }
} else {
    $candidates = @()
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        foreach ($tag in @('-3.14', '-3.13', '-3.12', '-3.11', '-3')) {
            $candidates += , @('py', $tag)
        }
    }
    foreach ($name in @('python.exe', 'python3.exe')) {
        if (Get-Command $name -ErrorAction SilentlyContinue) { $candidates += , @($name) }
    }

    $found = @()
    $seen = @{}
    foreach ($candidate in $candidates) {
        $info = Get-PythonInfo $candidate
        if (-not $info) { continue }
        if ($seen.ContainsKey($info.Exe)) { continue }
        $seen[$info.Exe] = $true
        $found += $info
    }

    # free-threaded 构建（如 python3.14t）下导入本模块会崩溃，不作为候选
    $usable = @($found | Where-Object { $_.Supported -and -not $_.FreeThreaded })
    if ($usable.Count -eq 0) {
        if (@($found | Where-Object { $_.Supported }).Count -gt 0) {
            Stop-Install '只找到 free-threaded 构建的 Python，该构建下导入本模块会崩溃；请安装常规（GIL）版本，或用 -Python 指定解释器'
        }
        Stop-Install '未找到 Python 3.11 或更高版本，请先安装 Python 后重试，或用 -Python 指定解释器'
    }

    # 优先选带 pip 的解释器，避免装到没有 pip 的旧版本上
    $pyInfo = $null
    foreach ($info in $usable) {
        if (Test-PipAvailable $info.Exe) {
            $pyInfo = $info
            break
        }
    }
    if (-not $pyInfo) { $pyInfo = $usable[0] }
}

$pyExe = $pyInfo.Exe

$existingSkill = Join-Path $targetDir 'SKILL.md'
if ((Test-Path -LiteralPath $existingSkill) -and -not $Force) {
    $head = Get-Content -LiteralPath $existingSkill -TotalCount 5 -Encoding UTF8 -ErrorAction SilentlyContinue
    if (-not ($head -match "^name:\s*$SkillName")) {
        Stop-Install "$targetDir 已存在且内容不属于 $SkillName，确认覆盖请加 -Force"
    }
}

if ($WithPrompt -and (Test-Path -LiteralPath $WithPrompt) -and -not $Force) {
    Stop-Install "$WithPrompt 已存在，确认覆盖请加 -Force"
}

try {
    New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
    $targetAbs = (Resolve-Path -LiteralPath $targetDir).Path
    $tgtScripts = Join-Path $targetAbs 'scripts'
    $tgtRefs = Join-Path $targetAbs 'references'

    New-Item -ItemType Directory -Force -Path $tgtScripts | Out-Null
    if (Test-Path -LiteralPath $tgtRefs) {
        Remove-Item -LiteralPath $tgtRefs -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $tgtRefs | Out-Null

    Copy-Item -LiteralPath (Join-Path $srcSkill 'SKILL.md') -Destination (Join-Path $targetAbs 'SKILL.md') -Force
    Copy-Item -LiteralPath (Join-Path $srcPkg 'README.md') -Destination (Join-Path $targetAbs 'README.md') -Force
    foreach ($name in @('pyproject.toml', 'requirements.txt')) {
        Copy-Item -LiteralPath (Join-Path $srcPkg $name) -Destination $tgtScripts -Force
    }

    $refs = @(Get-ChildItem -LiteralPath (Join-Path $srcSkill 'references') -Filter '*.md' -File -ErrorAction SilentlyContinue)
    if ($refs.Count -eq 0) {
        Stop-Install "未找到业务参考文档 $srcSkill\references\*.md"
    }
    foreach ($ref in $refs) {
        Copy-Item -LiteralPath $ref.FullName -Destination $tgtRefs -Force
    }

    $tgtPkg = Join-Path $tgtScripts 'sysuer_assistant'
    if (Test-Path -LiteralPath $tgtPkg) {
        Remove-Item -LiteralPath $tgtPkg -Recurse -Force
    }
    Copy-Item -LiteralPath (Join-Path $srcPkg 'sysuer_assistant') -Destination $tgtPkg -Recurse -Force
    Get-ChildItem -LiteralPath $tgtPkg -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem -LiteralPath $tgtPkg -Recurse -File -Filter '*.pyc' -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue
} catch {
    Stop-Install "复制文件失败：$($_.Exception.Message)"
}

$venvDir = Join-Path $tgtScripts '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
$runPy = $pyExe
$usedVenv = $false

if (Test-Path -LiteralPath $venvPython) {
    $runPy = $venvPython
    $usedVenv = $true
}

if (-not $NoDeps) {
    & $pyExe -m pip --version 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Stop-Install "$pyExe 缺少 pip，无法安装依赖（可改用 -Python 指定其他解释器，或加 -NoDeps 自行安装）"
    }

    $requirements = Join-Path $tgtScripts 'requirements.txt'
    Write-Host '正在安装 Python 依赖……'
    & $pyExe -m pip install --disable-pip-version-check -r $requirements
    if ($LASTEXITCODE -eq 0) {
        $runPy = $pyExe
        $usedVenv = $false
    } else {
        Write-WarningLine '当前 Python 环境不允许直接安装依赖，改用虚拟环境'
        if (Test-Path -LiteralPath $venvDir) {
            Remove-Item -LiteralPath $venvDir -Recurse -Force -ErrorAction SilentlyContinue
        }
        & $pyExe -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { Stop-Install '创建虚拟环境失败' }
        $runPy = $venvPython
        $usedVenv = $true
        & $runPy -m pip install --disable-pip-version-check -r $requirements
        if ($LASTEXITCODE -ne 0) { Stop-Install '依赖安装失败，请检查网络或代理后重试' }
    }
}

if (-not $NoCheck) {
    $helpCode = 0
    $accountCode = 0
    $accountOut = @()
    Push-Location -LiteralPath $tgtScripts
    try {
        & $runPy -m sysuer_assistant --help | Out-Null
        $helpCode = $LASTEXITCODE
        if ($helpCode -eq 0) {
            # doctor 覆盖环境、依赖、凭据库与账号检查，替代原先零散的 account list 探测
            Write-Host '正在运行 doctor 环境自检……'
            $accountOut = & $runPy -m sysuer_assistant doctor
            $accountCode = $LASTEXITCODE
        }
    } finally {
        Pop-Location
    }

    if ($helpCode -ne 0) {
        if ($helpCode -lt 0) {
            Stop-Install "自检失败：解释器在启动模块时崩溃（退出码 $helpCode），常见原因是 free-threaded 构建或依赖与该解释器不兼容"
        }
        Stop-Install '自检失败：sysuer_assistant 模块无法启动（是否漏装依赖？）'
    }
    if ($accountCode -ne 0) {
        if ($NoDeps) {
            Write-WarningLine 'doctor 未通过；因指定了 -NoDeps，请自行安装依赖后重跑 doctor'
        } else {
            Stop-Install 'doctor 自检未通过，按输出中的 next_steps 处理后重试'
        }
    }

    Write-Host ($accountOut -join "`n")
    if (($accountOut -join "`n") -match '"ready": false') {
        if ($NoDeps) {
            Write-WarningLine 'doctor 报告环境未就绪（ready: false）；因指定了 -NoDeps，请自行安装依赖后重跑 doctor'
        } else {
            Stop-Install 'doctor 报告环境未就绪（ready: false），按上方 next_steps 处理后重试'
        }
    }
}

if ($WithPrompt) {
    try {
        $promptParent = Split-Path -Parent $WithPrompt
        if ($promptParent) {
            New-Item -ItemType Directory -Force -Path $promptParent | Out-Null
        }
        Copy-Item -LiteralPath $srcPrompt -Destination $WithPrompt -Force
    } catch {
        Stop-Install "写入系统提示词失败：$($_.Exception.Message)"
    }
}

Write-Host ''
Write-Host '安装完成。'
Write-Host ''
Write-Host "  安装目录：$targetAbs"
Write-Host "  解释器：  $runPy"
Write-Host "  参考文档：$($refs.Count) 份"
if ($usedVenv) {
    Write-Host "  依赖位置：$venvDir（虚拟环境）"
}
Write-Host ''
Write-Host "下一步（在 $tgtScripts 下执行）："
Write-Host ''
Write-Host '  python -m sysuer_assistant doctor                           # 首次检查 Python、依赖、凭据库与账号'
Write-Host '  python -m sysuer_assistant account set --netid <NetID>    # 首次设置账号，密码只写入系统凭据库'
Write-Host '  python -m sysuer_assistant login jwxt                    # 取得会话，验证连通性'
Write-Host ''
Write-Host '把该 Skill 交给支持 skills 目录的 Agent 使用即可；仓库 demo\AGENTS.md 是可直接作为系统提示词的样例。'

if ($usedVenv) {
    Write-Host ''
    Write-Host '依赖装在虚拟环境里，执行上面命令前先激活（或让 Agent 直接用该解释器）：'
    Write-Host ''
    Write-Host "  & '$venvDir\Scripts\Activate.ps1'"
}
