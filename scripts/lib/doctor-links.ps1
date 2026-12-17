function Invoke-DoctorLinks {
    param(
        [string]$DotfilesDir,
        [switch]$Strict
    )

    $scriptPath = Join-Path $DotfilesDir "scripts\lib\doctor-links.py"
    if (-not (Test-Path $scriptPath)) {
        Write-Err "Missing doctor script: $scriptPath"
        return 1
    }

    $python = Resolve-PythonCommand
    if (-not $python) {
        Write-Err "Python 3.11+ is required"
        return 1
    }

    $homeDir = if ($env:USERPROFILE) { $env:USERPROFILE } elseif ($env:HOME) { $env:HOME } else { [Environment]::GetFolderPath("UserProfile") }

    $pyArgs = @($scriptPath, "--repo-root", $DotfilesDir, "--home-dir", $homeDir)
    if ($Strict) { $pyArgs += "--strict" }

    Write-Info "Links doctor"
    & $python[0] @($python | Select-Object -Skip 1) @pyArgs | Out-Host
    return $LASTEXITCODE
}
