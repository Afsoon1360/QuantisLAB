<#
.SYNOPSIS
  Restore a verified backup into a separate (drill) database and folder.

.DESCRIPTION
  The script refuses to run without -ConfirmDrill, verifies the manifest first, and
  never touches the live DB_NAME from the env file: the target database name must be
  supplied explicitly. Use this for the restore drill on a separate disk/server, and
  only use the live name during an approved disaster recovery.

.PARAMETER BackupPath
  Folder produced by backup.ps1 (contains manifest.json).

.PARAMETER TargetDb
  Database to create/restore into. Must differ from the live DB unless -AllowLive.

.PARAMETER TargetPrivateRoot
  Folder that will receive the raw uploads/reports copy.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupPath,
    [Parameter(Mandatory = $true)][string]$TargetDb,
    [Parameter(Mandatory = $true)][string]$TargetPrivateRoot,
    [Parameter(Mandatory = $true)][string]$EnvFile,
    [switch]$ConfirmDrill,
    [switch]$AllowLive,
    [string]$PgRestore = "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe",
    [string]$Psql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
)

$ErrorActionPreference = "Stop"

if (-not $ConfirmDrill) {
    throw "Refusing to restore without -ConfirmDrill. This is a destructive operation."
}

function Read-EnvFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { throw "Env file not found: $Path" }
    $map = @{}
    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#")) { continue }
        $index = $trimmed.IndexOf("=")
        if ($index -lt 1) { continue }
        $map[$trimmed.Substring(0, $index).Trim()] = $trimmed.Substring($index + 1).Trim()
    }
    return $map
}

& (Join-Path $PSScriptRoot "verify-backup.ps1") -BackupPath $BackupPath -PgRestore $PgRestore
if ($LASTEXITCODE -ne 0) { throw "Backup verification failed; restore aborted." }

$envMap = Read-EnvFile -Path $EnvFile
if (-not $AllowLive -and $envMap["DB_NAME"] -eq $TargetDb) {
    throw "TargetDb equals the live database ($($envMap['DB_NAME'])). Pass -AllowLive only for approved disaster recovery."
}

$previousPassword = $env:PGPASSWORD
$env:PGPASSWORD = $envMap["DB_PASSWORD"]
$hostName = $(if ($envMap["DB_HOST"]) { $envMap["DB_HOST"] } else { "127.0.0.1" })
$port = $(if ($envMap["DB_PORT"]) { $envMap["DB_PORT"] } else { "5432" })

try {
    & $Psql -h $hostName -p $port -U $envMap["DB_USER"] -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS \"$TargetDb\";"
    if ($LASTEXITCODE -ne 0) { throw "could not drop target database" }
    & $Psql -h $hostName -p $port -U $envMap["DB_USER"] -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE \"$TargetDb\";"
    if ($LASTEXITCODE -ne 0) { throw "could not create target database" }

    & $PgRestore --no-owner --no-privileges -h $hostName -p $port -U $envMap["DB_USER"] -d $TargetDb (Join-Path $BackupPath "database.dump")
    if ($LASTEXITCODE -ne 0) { throw "pg_restore failed" }
}
finally {
    $env:PGPASSWORD = $previousPassword
}

if (Test-Path -LiteralPath (Join-Path $BackupPath "files")) {
    if (Test-Path -LiteralPath $TargetPrivateRoot) {
        Remove-Item -LiteralPath $TargetPrivateRoot -Recurse -Force
    }
    New-Item -ItemType Directory -Path $TargetPrivateRoot | Out-Null
    Copy-Item -LiteralPath (Join-Path $BackupPath "files") -Destination $TargetPrivateRoot -Recurse -Force
}

Write-Output ("Restore completed into database " + $TargetDb + " and folder " + $TargetPrivateRoot)
Write-Output "Next: run ops/scripts/compare-restore.ps1 and record the result in ops/RESTORE_DRILL.md"
