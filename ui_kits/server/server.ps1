param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Start', 'Stop', 'Restart')]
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

function Get-BackendProcesses {
    # Every control_plane.server process started for port 8787: the venv launcher and its
    # child both carry these arguments. Found by command line, not by port, because Windows
    # lets several servers bind 8787 (SO_REUSEADDR) and lists only one of them as listening.
    @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -match '(?:-m\s+control_plane\.server|control_plane[/\\]server\.py)' -and
        $_.CommandLine -match '--port(?:\s+|=)8787(?:\s|$)'
    })
}

function Stop-Backend {
    # A listener that is not control_plane.server stops the whole action before anything
    # is killed.
    foreach ($l in @(Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue)) {
        Assert-BackendProcess $l
    }
    $targets = Get-BackendProcesses
    foreach ($proc in $targets) {
        # SilentlyContinue: a launcher exits by itself once its child is gone.
        Stop-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue
    }
    $deadline = (Get-Date).AddSeconds(15)
    while (((Get-BackendListener) -or (Get-BackendProcesses).Count -gt 0) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 300
    }
    if (Get-BackendListener) { throw 'Port 8787 is still in use after stopping the backend.' }
    if ((Get-BackendProcesses).Count -gt 0) { throw 'A control_plane.server process for port 8787 is still running.' }
    Write-Host "UI backend stopped (port 8787, $($targets.Count) process(es))."
}

try {
    $listener = Get-BackendListener
    if ($Action -eq 'Stop') {
        if (!$listener -and (Get-BackendProcesses).Count -eq 0) {
            Write-Host 'UI backend is already stopped.'
            exit 0
        }
        Stop-Backend
        exit 0
    }
    if ($Action -eq 'Restart') {
        if ($listener -or (Get-BackendProcesses).Count -gt 0) { Stop-Backend } else { Write-Host 'UI backend was not running.' }
        $listener = $null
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
