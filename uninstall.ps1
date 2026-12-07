#Requires -Version 5.1
<#
.SYNOPSIS
    卸载已安装的 sysuer-assistant Agent Skill，可选清除账号与数据。

.DESCRIPTION
    在仓库根目录执行：
        powershell -ExecutionPolicy Bypass -File uninstall.ps1
        powershell -ExecutionPolicy Bypass -File uninstall.ps1 -Global
        powershell -ExecutionPolicy Bypass -File uninstall.ps1 -Purge

    默认只删除 Skill 目录，账号凭据与数据目录保留。

.PARAMETER Target
    卸载目录，默认为当前项目的 .agents\skills\sysuer-assistant。

.PARAMETER Global
    卸载用户主目录下的 .agents\skills\sysuer-assistant。

.PARAMETER Python
    指定 Python 解释器，仅 -Purge 删除凭据时需要。

.PARAMETER WithPrompt
    同时删除 install.ps1 -WithPrompt 复制出的提示词文件。

.PARAMETER Purge
    连同系统凭据库中的账号与用户数据目录一起清除。

.PARAMETER KeepData
    与 -Purge 连用，只删凭据、保留数据目录。

.PARAMETER Force
    目录存在但内容不属于本 Skill 时仍执行删除。

.PARAMETER Help
    显示帮助。
#>
[CmdletBinding()]
param(
    [string]$Target,
    [switch]$Global,
    [string]$Python,
    [string]$WithPrompt,
    [switch]$Purge,
    [switch]$KeepData,
    [switch]$Force,
    [switch]$Help
)

$SkillName = 'sysuer-assistant'
$AppDirName = 'SysuerAssistant'

function Show-Help {
    Write-Host @'
用法：powershell -ExecutionPolicy Bypass -File uninstall.ps1 [选项]

选项：
  -Target <目录>      卸载目录（默认 .\.agents\skills\sysuer-assistant）
  -Global             卸载 $HOME\.agents\skills\sysuer-assistant
  -Python <命令>      指定 Python 解释器（默认自动选择，仅 -Purge 需要）
  -WithPrompt <文件>  同时删除 install.ps1 -WithPrompt 复制出的提示词文件
  -Purge              连同账号凭据与数据目录一起清除
  -KeepData           与 -Purge 连用，只删凭据、保留数据目录
  -Force              目录存在但内容不属于本 Skill 时仍执行删除
  -Help               显示本帮助

默认行为：
  删除 <目标目录> 整个目录（SKILL.md、references、knowledge、scripts 与 .venv）。
  系统凭据库中的账号与用户数据目录不受影响，需显式加 -Purge。
'@
}

function Stop-Uninstall {
    param([string]$Message)
    Write-Host "错误：$Message" -ForegroundColor Red
    exit 1
}

function Write-WarningLine {
    param([string]$Message)
    Write-Host "注意：$Message" -ForegroundColor Yellow
}

function Write-Info {
    param([string]$Message)
    Write-Host $Message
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

$exists = Test-Path -LiteralPath $targetDir

# 归属校验：只卸载本 Skill 的目录，避免误删其他内容
if ($exists) {
    $skillFile = Join-Path $targetDir 'SKILL.md'
    $owned = $false
    if (Test-Path -LiteralPath $skillFile) {
        $head = Get-Content -LiteralPath $skillFile -TotalCount 5 -Encoding UTF8 -ErrorAction SilentlyContinue
        if ($head -match "^name:\s*$SkillName") { $owned = $true }
    }
    if (-not $owned) {
        if ($Force) {
            Write-WarningLine "$targetDir 内容不属于 $SkillName，按 -Force 继续删除"
        } else {
            Stop-Uninstall "$targetDir 存在但内容不属于 $SkillName；确认删除请加 -Force"
        }
    }
}

# 凭据与数据目录需要在删除模块代码之前处理，否则无法调用 account delete
if ($Purge) {
    if (-not $Python) {
        foreach ($candidate in @('python.exe', 'python3.exe', 'py')) {
            if (Get-Command $candidate -ErrorAction SilentlyContinue) {
                $Python = $candidate
                break
            }
        }
    }

    $scriptsDir = Join-Path $targetDir 'scripts'
    $purgePy = $null
    $purgePre = @()
    if (Test-Path -LiteralPath $scriptsDir) {
        $venvPy = Join-Path $scriptsDir '.venv\Scripts\python.exe'
        if (Test-Path -LiteralPath $venvPy) {
            $purgePy = $venvPy
        } elseif ($Python -and (Get-Command $Python -ErrorAction SilentlyContinue)) {
            $purgePy = $Python
            if ($Python -eq 'py') { $purgePre = @('-3') }
        }
    }

    if ($purgePy) {
        $listOutput = $null
        Push-Location -LiteralPath $scriptsDir
        try {
            $listOutput = & $purgePy @purgePre -m sysuer_assistant account list 2>$null
        } catch {
            $listOutput = $null
        } finally {
            Pop-Location
        }

        $profiles = @()
        if ($listOutput) {
            try {
                $parsed = ($listOutput -join "`n") | ConvertFrom-Json
                $profiles = @($parsed.profiles | ForEach-Object { $_.profile } | Where-Object { $_ })
            } catch {
                $profiles = @()
            }
        }

        if ($profiles.Count -gt 0) {
            foreach ($profile in $profiles) {
                Push-Location -LiteralPath $scriptsDir
                try {
                    & $purgePy @purgePre -m sysuer_assistant account delete --profile $profile 2>$null | Out-Null
                    $code = $LASTEXITCODE
                } catch {
                    $code = 1
                } finally {
                    Pop-Location
                }
                if ($code -eq 0) {
                    Write-Info "已删除账号凭据：$profile"
                } else {
                    Write-WarningLine "删除账号凭据失败：$profile"
                }
            }
        } else {
            Write-Info '未发现已保存的账号凭据'
        }
    } else {
        Write-WarningLine '目标目录缺少模块代码或找不到 Python，跳过凭据删除；可先运行 account delete 再卸载'
    }

    if (-not $KeepData) {
        # 与模块 storage.resolve_home 的解析顺序保持一致
        if ($env:SYSUER_ASSISTANT_HOME) {
            $dataDir = $env:SYSUER_ASSISTANT_HOME
        } elseif ($env:LOCALAPPDATA) {
            $dataDir = Join-Path $env:LOCALAPPDATA $AppDirName
        } elseif ($env:XDG_DATA_HOME) {
            $dataDir = Join-Path $env:XDG_DATA_HOME $AppDirName
        } else {
            $dataDir = Join-Path $HOME ".local\share\$AppDirName"
        }

        if (Test-Path -LiteralPath $dataDir) {
            Remove-Item -LiteralPath $dataDir -Recurse -Force
            Write-Info "已删除数据目录 $dataDir"
        } else {
            Write-Info "未找到数据目录 $dataDir（可能从未生成）"
        }
    } else {
        Write-Info '按 -KeepData 保留数据目录'
    }
}

if (Test-Path -LiteralPath $targetDir) {
    Remove-Item -LiteralPath $targetDir -Recurse -Force
    Write-Info "已删除 $targetDir"
} else {
    Write-Info "未找到 $targetDir，跳过目录删除。"
}

if ($WithPrompt) {
    if (Test-Path -LiteralPath $WithPrompt) {
        Remove-Item -LiteralPath $WithPrompt -Force
        Write-Info "已删除提示词文件 $WithPrompt"
    } else {
        Write-WarningLine "提示词文件不存在：$WithPrompt"
    }
}

Write-Host ''
Write-Host '卸载完成。'
Write-Host ''

if (-not $Purge) {
    Write-Host '账号凭据与数据目录已保留。确认不再使用时执行：'
    Write-Host ''
    Write-Host '  powershell -ExecutionPolicy Bypass -File uninstall.ps1 -Purge'
    Write-Host ''
}
