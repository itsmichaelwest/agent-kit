function Bootstrap-Pi {
    param([Parameter(Mandatory=$true)][string]$DotfilesDir, [switch]$PluginsOnly)
    $python = Resolve-PythonCommand
    if (-not $python) { Write-Err "Python 3.11+ is required"; return 1 }
    $mode = if ($PluginsOnly) { "--plugins-only" } else { "--runtime-only" }
    & $python[0] @($python | Select-Object -Skip 1) "$DotfilesDir/scripts/lib/bootstrap-pi.py" --repo-root $DotfilesDir --home-dir $env:USERPROFILE $mode | Out-Host
    $code = $LASTEXITCODE
    if ($code -eq 0) { $env:Path = "$env:USERPROFILE\.local\bin;$env:Path" }
    return $code
}
