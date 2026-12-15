<#
.SYNOPSIS
  Windows PowerShell entrypoint for ~/dev/.agents/bin/link.py.
.EXAMPLE
  .\bin\link.ps1
  .\bin\link.ps1 -DryRun
  .\bin\link.ps1 --harness cline,copilot --dry-run
#>
param(
    [switch]$DryRun,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$PassThruArgs
)

$ErrorActionPreference = 'Stop'
$ScriptPath = Join-Path $PSScriptRoot 'link.py'
$PyArgs = @($ScriptPath)
if ($DryRun) { $PyArgs += '--dry-run' }
if ($PassThruArgs) { $PyArgs += $PassThruArgs }

function Test-RealPython {
    param([string]$Cmd)
    $resolved = Get-Command $Cmd -ErrorAction SilentlyContinue
    if (-not $resolved) { return $false }
    # Ignore the Windows Store App Execution Alias stub
    if ($resolved.Source -like '*\Microsoft\WindowsApps\*') { return $false }
    return $true
}

if (Test-RealPython 'py') {
    & py -3 @PyArgs
    exit $LASTEXITCODE
}
if (Test-RealPython 'python') {
    & python @PyArgs
    exit $LASTEXITCODE
}
if (Test-RealPython 'python3') {
    & python3 @PyArgs
    exit $LASTEXITCODE
}
if (Get-Command 'uv' -ErrorAction SilentlyContinue) {
    & uv run python @PyArgs
    exit $LASTEXITCODE
}

Write-Error "No working Python interpreter found (checked py, python, python3, uv). Install Python 3 or uv first."
exit 1
