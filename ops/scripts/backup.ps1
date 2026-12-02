<#
.SYNOPSIS
  Nightly backup of the QuantisLAB database, raw uploads and generated reports.

.DESCRIPTION
  Writes one timestamped folder on a physically separate location, containing:
    * database.dump  - pg_dump custom format (-Fc)
    * files/         - a copy of the private runtime folder (uploads + reports)
    * manifest.json  - SHA-256 and size of every produced file

  A failure at any step deletes the partial folder and exits non-zero, so a
  half-written backup is never mistaken for a good one. Exit code 1 = failure.

.PARAMETER BackupRoot
  Existing folder on a separate physical disk, e.g. E:\QuantisLAB-Backups.

.PARAMETER EnvFile
  Key=value file holding DB_NAME, DB_USER, DB_PASSWORD and optional DB_HOST/DB_PORT.
  The file is read but never written to the backup.

.PARAMETER PrivateRoot
  Runtime private folder to copy (default: C:\QuantisLAB_Runtime\private-files).
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupRoot,
    [Parameter(Mandatory = $true)][string]$EnvFile,
    [string]$PrivateRoot = "C:\QuantisLAB_Runtime\private-files",
    [string]$PgDump = "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe",
    [int]$RetentionDays = 30
)

$ErrorActionPreference = "Stop"

function Read-EnvFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Env file not found: $Path"
    }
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

function Get-Sha256 {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Assert-SeparateVolume {
    param([string]$Target, [string]$Source)
    $targetRoot = [System.IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $Target).Path)
    $sourceRoot = [System.IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $Source).Path)
    if ($targetRoot -eq $sourceRoot) {
        throw "BackupRoot ($targetRoot) is on the same volume as $sourceRoot; use a separate physical disk."
    }
}

$started = Get-Date
$stamp = $started.ToString("yyyyMMdd-HHmmss")
$target = Join-Path $BackupRoot ("quantislab-" + $stamp)

if (-not (Test-Path -LiteralPath $BackupRoot)) {
    New-Item -ItemType Directory -Path $BackupRoot | Out-Null
}

Assert-SeparateVolume -Target $BackupRoot -Source $PrivateRoot

if (-not (Test-Path -LiteralPath $PgDump)) {
    throw "pg_dump not found: $PgDump"
}

$envMap = Read-EnvFile -Path $EnvFile
foreach ($key in @("DB_NAME", "DB_USER", "DB_PASSWORD")) {
    if (-not $envMap.ContainsKey($key) -or -not $envMap[$key]) {
        throw "Env file is missing $key"
    }
}

New-Item -ItemType Directory -Path $target | Out-Null
$manifest = [ordered]@{
    created_at = $started.ToString("o")
    database   = $envMap["DB_NAME"]
    files      = @()
}

try {
    $dumpPath = Join-Path $target "database.dump"
    $previousPassword = $env:PGPASSWORD
    $env:PGPASSWORD = $envMap["DB_PASSWORD"]
    try {
        $arguments = @(
            "-Fc",
            "--no-owner",
            "--no-privileges",
            "-f", $dumpPath,
            "-h", $(if ($envMap["DB_HOST"]) { $envMap["DB_HOST"] } else { "127.0.0.1" }),
            "-p", $(if ($envMap["DB_PORT"]) { $envMap["DB_PORT"] } else { "5432" }),
            "-U", $envMap["DB_USER"],
            $envMap["DB_NAME"]
        )
        & $PgDump @arguments
        if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE" }
    }
    finally {
        $env:PGPASSWORD = $previousPassword
    }

    $dumpItem = Get-Item -LiteralPath $dumpPath
    if ($dumpItem.Length -le 0) { throw "pg_dump produced an empty file" }
    $manifest.files += [ordered]@{
        path = "database.dump"
        size = $dumpItem.Length
        sha256 = Get-Sha256 -Path $dumpPath
    }

    if (Test-Path -LiteralPath $PrivateRoot) {
        $filesTarget = Join-Path $target "files"
        New-Item -ItemType Directory -Path $filesTarget | Out-Null
        Copy-Item -LiteralPath $PrivateRoot -Destination $filesTarget -Recurse -Force
        Get-ChildItem -LiteralPath $filesTarget -Recurse -File | ForEach-Object {
            $relative = $_.FullName.Substring($target.Length + 1).Replace("\", "/")
            $manifest.files += [ordered]@{
                path = $relative
                size = $_.Length
                sha256 = Get-Sha256 -Path $_.FullName
            }
        }
    }

    $manifestPath = Join-Path $target "manifest.json"
    ($manifest | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    Write-Output ("Backup completed: " + $target)
    Write-Output ("Files recorded: " + $manifest.files.Count)

    Get-ChildItem -LiteralPath $BackupRoot -Directory |
        Where-Object { $_.Name -like "quantislab-*" -and $_.CreationTime -lt (Get-Date).AddDays(-$RetentionDays) } |
        ForEach-Object {
            Write-Output ("Removing expired backup: " + $_.FullName)
            Remove-Item -LiteralPath $_.FullName -Recurse -Force
        }
}
catch {
    Write-Error -ErrorRecord $_
    if (Test-Path -LiteralPath $target) {
        Remove-Item -LiteralPath $target -Recurse -Force
    }
    exit 1
}
