<#
.SYNOPSIS
  Compare record counts and raw-file hashes between the live and restored copies (A22).

.DESCRIPTION
  Prints a table of counts for the key tables in both databases and verifies that every
  file hash recorded in the manifest still matches the restored copy. Any difference is
  reported; the script does not modify either side.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$RestoredDb,
    [Parameter(Mandatory = $true)][string]$BackupPath,
    [Parameter(Mandatory = $true)][string]$TargetPrivateRoot,
    [Parameter(Mandatory = $true)][string]$EnvFile,
    [string]$Psql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
)

$ErrorActionPreference = "Stop"

function Read-EnvFile {
    param([string]$Path)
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

$envMap = Read-EnvFile -Path $EnvFile
$previousPassword = $env:PGPASSWORD
$env:PGPASSWORD = $envMap["DB_PASSWORD"]
$hostName = $(if ($envMap["DB_HOST"]) { $envMap["DB_HOST"] } else { "127.0.0.1" })
$port = $(if ($envMap["DB_PORT"]) { $envMap["DB_PORT"] } else { "5432" })

$tables = @(
    "imports_uploadedfile", "imports_runreading", "imports_measuredvalue",
    "imports_sample", "rules_methodversion", "rules_qcruleversion",
    "rules_correctionruleversion", "engine_resultvalue", "engine_qcevaluation",
    "engine_correctionapplication", "reporting_resultversion", "reporting_reportversion",
    "samples_project", "samples_sample", "samples_receptioncounter"
)

$difference = $false
try {
    foreach ($table in $tables) {
        $live = (& $Psql -h $hostName -p $port -U $envMap["DB_USER"] -d $envMap["DB_NAME"] -t -A -c "SELECT count(*) FROM $table;" 2>$null)
        $restored = (& $Psql -h $hostName -p $port -U $envMap["DB_USER"] -d $RestoredDb -t -A -c "SELECT count(*) FROM $table;" 2>$null)
        $status = $(if ($live -eq $restored) { "OK" } else { "DIFF" })
        if ($status -eq "DIFF") { $difference = $true }
        Write-Output ("{0,-38} live={1,-8} restored={2,-8} {3}" -f $table, $live, $restored, $status)
    }
}
finally {
    $env:PGPASSWORD = $previousPassword
}

$manifest = Get-Content -LiteralPath (Join-Path $BackupPath "manifest.json") -Raw | ConvertFrom-Json
$fileMismatch = 0
foreach ($entry in $manifest.files) {
    if ($entry.path -eq "database.dump") { continue }
    $restoredPath = Join-Path $TargetPrivateRoot ($entry.path -replace "^files/", "" -replace "/", "\")
    if (-not (Test-Path -LiteralPath $restoredPath)) {
        Write-Output ("MISSING FILE: " + $entry.path)
        $fileMismatch += 1
        continue
    }
    $hash = (Get-FileHash -LiteralPath $restoredPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne $entry.sha256) {
        Write-Output ("HASH MISMATCH: " + $entry.path)
        $fileMismatch += 1
    }
}

Write-Output ("Files compared: " + ($manifest.files.Count - 1) + "; mismatches: " + $fileMismatch)
if ($difference -or $fileMismatch -gt 0) { exit 1 }
Write-Output "Restore comparison passed."
