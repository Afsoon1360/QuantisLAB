<#
.SYNOPSIS
  Install QuantisLAB as a Windows service under a least-privilege account.

.DESCRIPTION
  Creates (or updates) a service that runs waitress from the project virtualenv.
  The account password is supplied interactively or as a SecureString and is never
  written to disk. Run this from an elevated PowerShell on the target server only.

.PARAMETER ServiceName
  Default QUANTISLAB-APP.

.PARAMETER ProjectRoot
  Folder that contains backend\manage.py.

.PARAMETER Account
  Domain\user or .\user of the dedicated service account.

.PARAMETER Listen
  Bind address; keep 127.0.0.1 unless an internal VLAN address is approved.
#>
[CmdletBinding()]
param(
    [string]$ServiceName = "QUANTISLAB-APP",
    [Parameter(Mandatory = $true)][string]$ProjectRoot,
    [Parameter(Mandatory = $true)][string]$Account,
    [string]$Listen = "127.0.0.1:8000",
    [string]$EnvFile = "C:\QuantisLAB_Runtime\secrets\backend.env"
)

$ErrorActionPreference = "Stop"

$python = Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe"
$waitress = Join-Path $ProjectRoot "backend\.venv\Scripts\waitress-serve.exe"
if (-not (Test-Path -LiteralPath $python)) { throw "python not found in the project virtualenv: $python" }
if (-not (Test-Path -LiteralPath $waitress)) { throw "waitress-serve not found: $waitress" }
if (-not (Test-Path -LiteralPath $EnvFile)) { throw "secret env file not found: $EnvFile" }
$workingDirectory = Join-Path $ProjectRoot "backend"

$secure = Read-Host -AsSecureString "Password for $Account"
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
)

$binary = '"' + $waitress + '" --listen=' + $Listen + ' --threads=8 config.wsgi:application'
# sc.exe cannot set a working directory, so the service is started through cmd /c cd.
$binary = 'cmd.exe /c cd /d "' + $workingDirectory + '" && ' + $binary

$existing = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Output "Service exists; updating binary path and account."
    & sc.exe config $ServiceName binPath= $binary obj= $Account password= $plain start= auto | Out-Null
}
else {
    & sc.exe create $ServiceName binPath= $binary obj= $Account password= $plain start= auto DisplayName= "QuantisLAB" | Out-Null
}

& sc.exe description $ServiceName "QuantisLAB laboratory data service (offline)" | Out-Null
& sc.exe failure $ServiceName reset= 86400 actions= restart/60000/restart/60000/restart/60000 | Out-Null
& sc.exe start $ServiceName | Out-Null

$plain = $null
Write-Output "Service $ServiceName installed. Verify: Get-Service $ServiceName; Invoke-WebRequest http://$Listen/admin/login/ -UseBasicParsing"
Write-Output "If the service cannot read $EnvFile, grant the account Read on the secrets folder (see ops/DEPLOY_WINDOWS.md)."
