$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$programFiles = (${env:ProgramFiles(x86)}, ${env:ProgramFiles} -ne $null)[0]
$installDir = Join-Path $programFiles 'Tencent\TIM'
$uninstaller = Join-Path $installDir 'TIMUninst.exe'

if (-not (Test-Path -LiteralPath $uninstaller)) {
	Write-Warning 'TIM is already uninstalled'
	return
}

if (Get-Process TIM -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$installDir\*" }) {
	throw 'TIM is running. Close it, then uninstall again.'
}

# The uninstaller has no silent mode, so AutoHotkey answers its messages
$autoHotkey = Join-Path $env:ChocolateyInstall 'lib\autohotkey.portable\tools\AutoHotkey.exe'
if (-not (Test-Path -LiteralPath $autoHotkey)) { throw "AutoHotkey is not at $autoHotkey" }

Write-Host 'Uninstalling TIM. This takes about a minute; leave its messages alone.'
$process = Start-Process $autoHotkey ('/ErrorStdOut "{0}" "{1}"' -f "$toolsDir\uninstall.ahk", $uninstaller) -PassThru
$null = $process.Handle
# uninstall.ahk gives up after 5 minutes. This longer limit is for when AutoHotkey itself hangs.
if (-not $process.WaitForExit(360000)) {
	$process | Stop-Process -Force -ErrorAction SilentlyContinue
	Get-Process TIMUninst -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $uninstaller } | Stop-Process -Force -ErrorAction SilentlyContinue
	throw "TIM's uninstaller did not finish within 6 minutes"
}
if ($process.ExitCode -ne 0) { throw "TIM's uninstaller did not finish (AutoHotkey exit code $($process.ExitCode))" }
