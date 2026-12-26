#Requires -Version 5.1
<#
.SYNOPSIS
    Build ZeroStrafeEditor with the UE Build.bat documented in docs/RUNBOOK.md.
.DESCRIPTION
    Prints the elapsed time and filters the known harmless engine warning
    "Plugin 'Fab' does not list plugin 'ToolsetRegistry' as a dependency".
    Returns the Build.bat exit code, or a non-zero code when the toolchain,
    Build.bat or the uproject file is missing.
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1
#>
[CmdletBinding()]
param(
    [string]$EngineRoot = 'G:\Workspace\UE_5.9',
    [string]$Uproject = '',
    [string]$Target = 'ZeroStrafeEditor',
    [string]$Platform = 'Win64',
    [string]$Configuration = 'Development'
)

$repo_root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if ([string]::IsNullOrWhiteSpace($Uproject)) {
    $Uproject = Join-Path $repo_root 'ZeroStrafe.uproject'
}
$build_bat = Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'

if (-not (Test-Path -LiteralPath $build_bat -PathType Leaf)) {
    Write-Host "[build_and_check] ERROR: Build.bat not found: $build_bat"
    exit 2
}
if (-not (Test-Path -LiteralPath $Uproject -PathType Leaf)) {
    Write-Host "[build_and_check] ERROR: uproject not found: $Uproject"
    exit 2
}

$build_args = @($Target, $Platform, $Configuration, "-Project=$Uproject", '-WaitMutex', '-FromMsBuild')
$known_warning_pattern = "Plugin 'Fab' does not list plugin 'ToolsetRegistry' as a dependency"

Write-Host "[build_and_check] Build.bat: $build_bat"
Write-Host "[build_and_check] Args: $($build_args -join ' ')"

$filtered_count = 0
$build_exit = 1
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
$ErrorActionPreference = 'Continue'
try {
    $global:LASTEXITCODE = 0
    & $build_bat @build_args 2>&1 | ForEach-Object {
        $line = $_.ToString()
        if ($line -match $known_warning_pattern) {
            $filtered_count++
        } else {
            Write-Host $line
        }
    }
    $build_exit = $LASTEXITCODE
    if ($null -eq $build_exit) { $build_exit = 1 }
} catch {
    $build_exit = 1
    Write-Host "[build_and_check] ERROR: $($_.Exception.Message)"
} finally {
    $stopwatch.Stop()
}

$elapsed_text = '{0:N1}s' -f $stopwatch.Elapsed.TotalSeconds
if ($build_exit -eq 0) {
    Write-Host ("[build_and_check] PASS: {0} {1} {2} built in {3}; filtered {4} known Fab warning line(s)" -f $Target, $Platform, $Configuration, $elapsed_text, $filtered_count)
    exit 0
}
Write-Host ("[build_and_check] FAIL: exit code {0} after {1}; filtered {2} known Fab warning line(s)" -f $build_exit, $elapsed_text, $filtered_count)
exit $build_exit
