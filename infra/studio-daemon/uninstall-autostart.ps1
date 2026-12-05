$ErrorActionPreference = 'SilentlyContinue'
$TaskName = '1CompanySeoWatchdogDaemon'
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
$StartupVbs = Join-Path ([Environment]::GetFolderPath('Startup')) '1CompanySeoWatchdogDaemon.vbs'
if (Test-Path $StartupVbs) { Remove-Item $StartupVbs -Force }

$LockFile = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'state\daemon.lock'
if (Test-Path $LockFile) {
  $lock = Get-Content $LockFile -Raw | ConvertFrom-Json
  if ($lock.pid) {
    $daemonScript = Join-Path $PSScriptRoot 'watchdog-daemon.mjs'
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$lock.pid)"
    if ($proc.Name -eq 'node.exe' -and $proc.CommandLine -and $proc.CommandLine.Contains($daemonScript)) {
      Stop-Process -Id $proc.ProcessId
    }
  }
  Remove-Item $LockFile -Force
}
Write-Host "[OK] Uninstalled 1COMPANY-SEO Watchdog Auto-Start and stopped running daemon."
