function Sync-PiConfig {
    param(
        [Parameter(Mandatory=$true)][string]$DotfilesDir,
        [ValidateSet("apply", "preview", "check")][string]$Action = "apply"
    )

    $python = Resolve-PythonCommand
    if (-not $python) {
        Write-Err "Python 3.11+ is required"
        return 1
    }
    $scriptPath = Join-Path $DotfilesDir "scripts\lib\sync-pi-config.py"
    & $python[0] @($python | Select-Object -Skip 1) $scriptPath $Action --repo-root $DotfilesDir --home-dir $env:USERPROFILE --platform windows | Out-Host
    return $LASTEXITCODE
}
