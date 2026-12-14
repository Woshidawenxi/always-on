$ErrorActionPreference = 'Stop'
$queueRoot = $PSScriptRoot
$settings = & python -B -X utf8 (Join-Path $queueRoot 'queue_config.py') --launch | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or -not $settings.port) { throw 'Check local queue settings.' }
$origin = "http://127.0.0.1:$($settings.port)"
$health = $null
try { $health = Invoke-RestMethod -Uri ($origin + "/api/health") -TimeoutSec 2 } catch {}
if ($health -and $health.app -ne 'codex-message-queue') { throw 'Queue port is in use by another application.' }
if (-not $health) {
    $pythonExe = (Get-Command python).Source
    Start-Process -FilePath $pythonExe -ArgumentList ('"' + (Join-Path $queueRoot 'server.py') + '"') -WorkingDirectory $queueRoot -WindowStyle Hidden
    for ($attempt=0; $attempt -lt 12; $attempt++) {
        Start-Sleep -Milliseconds 300
        try { $health = Invoke-RestMethod -Uri ($origin + "/api/health") -TimeoutSec 1; break } catch {}
    }
}
if (-not $health -or $health.app -ne 'codex-message-queue') { throw 'The queue service did not start.' }
$pythonExe = (Get-Command python).Source
# The broker binds an exclusive loopback port; a second copy exits without claiming work.
Start-Process -FilePath $pythonExe -ArgumentList ('"' + (Join-Path $queueRoot 'event_scheduler.py') + '" serve') -WorkingDirectory $queueRoot -WindowStyle Hidden
if ($settings.wechat -and (Test-Path (Join-Path $settings.bot "state/openclaw.json")) -and (Test-Path "$queueRoot\wechat_notices.py")) {
    Start-Process -FilePath $pythonExe -ArgumentList ('"' + (Join-Path $queueRoot 'wechat_notices.py') + '"') -WorkingDirectory $queueRoot -WindowStyle Hidden
}
if ($settings.wechat -and (Test-Path (Join-Path $settings.bot "state/openclaw.json"))) {
    Start-Process -FilePath $pythonExe -ArgumentList ('"' + (Join-Path $queueRoot 'wechat_intake.py') + '"') -WorkingDirectory $queueRoot -WindowStyle Hidden
}
if (-not $env:CODEX_QUEUE_NO_BROWSER) { Start-Process ($origin + "/") }
