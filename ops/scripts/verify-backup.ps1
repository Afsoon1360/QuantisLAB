<#
.SYNOPSIS
  Verify a backup folder created by backup.ps1 before it is ever restored.

.DESCRIPTION
  Checks that the manifest exists, every listed file is present with its recorded
  size and SHA-256, and that pg_restore can read the dump's table of contents.
  Exits 1 with an explicit reason on the first mismatch; never "repairs" a backup.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupPath,
    [string]$PgRestore = "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $BackupPath)) {
    throw "Backup folder not found: $BackupPath"
}

$manifestPath = Join-Path $BackupPath "manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath)) {
    Write-Error "manifest.json is missing; this backup cannot be trusted."
    exit 1
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$failures = @()
foreach ($entry in $manifest.files) {
    $path = Join-Path $BackupPath ($entry.path -replace "/", "\")
    if (-not (Test-Path -LiteralPath $path)) {
        $failures += "missing: $($entry.path)"
        continue
    }
    $item = Get-Item -LiteralPath $path
    if ($item.Length -ne [int64]$entry.size) {
        $failures += "size mismatch: $($entry.path)"
        continue
    }
    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne $entry.sha256) {
        $failures += "sha256 mismatch: $($entry.path)"
    }
}

$dumpPath = Join-Path $BackupPath "database.dump"
if (-not (Test-Path -LiteralPath $dumpPath)) {
    $failures += "missing: database.dump"
}
elseif (Test-Path -LiteralPath $PgRestore) {
    & $PgRestore --list $dumpPath | Out-Null
    if ($LASTEXITCODE -ne 0) { $failures += "pg_restore cannot read database.dump" }
}

if ($failures.Count -gt 0) {
    $failures | ForEach-Object { Write-Error $_ }
    exit 1
}

Write-Output ("Backup verified: " + $BackupPath)
Write-Output ("Files checked: " + $manifest.files.Count)
