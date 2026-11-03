param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Start', 'Stop')]
    [string]$Action,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonPath = Join-Path $repoRoot 'venv\Scripts\python.exe'
$dashboardUrl = 'http://127.0.0.1:8787/ui_kits/crt_dashboard/'

function Get-BackendListener {
    Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
}

function Assert-BackendProcess($listener) {
    $backendProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
    if (!$backendProcess -or $backendProcess.CommandLine -notmatch '(?:-m\s+control_plane\.server|control_plane[/\\]server\.py)' -or
        $backendProcess.CommandLine -notmatch '--port(?:\s+|=)8787(?:\s|$)') {
        throw "Port 8787 belongs to another process (PID $($listener.OwningProcess)). Leaving it running."
    }
}

try {
    $listener = Get-BackendListener
    if ($Action -eq 'Stop') {
        if (!$listener) {
            Write-Host 'UI backend is already stopped.'
            exit 0
        }
        Assert-BackendProcess $listener
        Stop-Process -Id $listener.OwningProcess -ErrorAction Stop
        Write-Host 'UI backend stopped (port 8787).'
        exit 0
    }

    if ($listener) {
        Assert-BackendProcess $listener
        Write-Host 'UI backend is already running.'
    } else {
        if (!(Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
            throw "Repository Python not found: $pythonPath"
        }
        $logDirectory = Join-Path $repoRoot 'logs'
        New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
        $startedProcess = Start-Process -FilePath $pythonPath -ArgumentList '-u', '-m', 'control_plane.server', '--host', '127.0.0.1', '--port', '8787' -WorkingDirectory $repoRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDirectory 'ui-kits-backend.stdout.log') -RedirectStandardError (Join-Path $logDirectory 'ui-kits-backend.stderr.log') -PassThru
        Write-Host "Starting UI backend (PID $($startedProcess.Id))..."
    }

    $ready = $false
    $deadline = (Get-Date).AddSeconds(60)
    do {
        try {
            $response = Invoke-WebRequest -Uri $dashboardUrl -UseBasicParsing -TimeoutSec 2
            $ready = $response.StatusCode -eq 200
        } catch {
            Start-Sleep -Milliseconds 500
        }
    } until ($ready -or (Get-Date) -ge $deadline)
    if (!$ready) {
        throw 'UI backend did not become ready within 60 seconds. Check logs\ui-kits-backend.stderr.log.'
    }
    Write-Host "UI ready: $dashboardUrl"
    if (!$NoBrowser) { Start-Process $dashboardUrl }
    exit 0
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
