# Shared helpers: logging and symlink logic.

function Write-Info  { param($Msg) Write-Host "[INFO] $Msg" -ForegroundColor Green }
function Write-Warn  { param($Msg) Write-Host "[WARN] $Msg" -ForegroundColor Yellow }
function Write-Err   { param($Msg) Write-Host "[ERROR] $Msg" -ForegroundColor Red }

function Remove-Link {
    param([string]$Target)

    if (Test-Path $Target) {
        $item = Get-Item $Target -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Remove-Item $Target -Force
            Write-Host "  [REMOVED] $Target"

            # Restore the most recent backup created by Ensure-Linked
            $backups = Get-ChildItem -Path (Split-Path -Parent $Target) -Filter "$(Split-Path -Leaf $Target).backup.*" -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTime -Descending
            if ($backups) {
                Move-Item $backups[0].FullName $Target
                Write-Host "  [RESTORED] $Target (from $($backups[0].Name))"
            }
        } else {
            Write-Warn "Not a symlink, skipping: $Target"
        }
    }
}

function Ensure-Linked {
    param([string]$Source, [string]$Target)

    if (-not (Test-Path $Source)) { return }

    $targetParent = Split-Path -Parent $Target
    [System.IO.Directory]::CreateDirectory($targetParent) | Out-Null

    if (Test-Path $Target) {
        $item = Get-Item $Target -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            if ($item.Target -eq $Source) {
                Write-Host "  [SKIP] $Target"
                return
            }
            Remove-Item $Target -Force
        } else {
            $backup = "$Target.backup.$(Get-Date -Format 'yyyyMMdd_HHmmss')"
            Move-Item $Target $backup
            Write-Info "Backed up: $Target -> $backup"
        }
    }

    $sourceItem = Get-Item $Source -Force
    if ($sourceItem.PSIsContainer) {
        New-Item -ItemType Junction -Path $Target -Target $Source -Force | Out-Null
        Write-Host "  [LINK] $Source -> $Target"
    } else {
        try {
            New-Item -ItemType SymbolicLink -Path $Target -Target $Source -Force | Out-Null
            Write-Host "  [LINK] $Source -> $Target"
        } catch {
            # File symlinks need Developer Mode or elevation — try gsudo, then copy
            if (Get-Command gsudo -ErrorAction SilentlyContinue) {
                Write-Info "Elevating to create symlink..."
                gsudo New-Item -ItemType SymbolicLink -Path $Target -Target $Source -Force | Out-Null
                Write-Host "  [LINK] $Source -> $Target (elevated)"
            } else {
                Copy-Item $Source $Target -Force
                Write-Host "  [COPY] $Source -> $Target" -ForegroundColor Yellow
                Write-Warn "Install gsudo (winget install gerardog.gsudo) or enable Developer Mode for symlinks"
            }
        }
    }
}

function Resolve-PythonCommand {
    # Resolve a Python interpreter >= 3.11 (required for the stdlib `tomllib`
    # module used to parse TOML config). Return an array even for a bare executable.
    $nativeArch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToLowerInvariant()
    $versionCheck = if ($nativeArch -eq "arm64") {
        'import sys, platform; sys.exit(0 if sys.version_info >= (3, 11) and platform.machine().lower() == "arm64" else 1)'
    } else {
        'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
    }
    $candidates = @()
    if ($nativeArch -eq "arm64") {
        $candidates += @{ Exe = "pymanager"; Args = @("exec", "-V:3-arm64") }
        $candidates += @{ Exe = "py"; Args = @("-V:3-arm64") }
    }
    $candidates += @(
        @{ Exe = "pymanager"; Args = @("exec") },
        @{ Exe = "py";        Args = @() },
        @{ Exe = "python3";   Args = @() },
        @{ Exe = "python";    Args = @() }
    )

    foreach ($candidate in $candidates) {
        $cmd = Get-Command $candidate.Exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }

        & $cmd.Source @($candidate.Args + @("-c", $versionCheck)) *> $null
        if ($LASTEXITCODE -eq 0) {
            return ,(@($cmd.Source) + @($candidate.Args))
        }
    }

    return $null
}

function Get-ExecutableArchitecture {
    param([string]$Name)
    $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $command) { return $null }
    try {
        $executablePath = $command.Source
        $item = Get-Item -LiteralPath $executablePath -Force -ErrorAction Stop
        # WinGet portable aliases are filesystem links and can also have length zero.
        if ($item.LinkType -in @("SymbolicLink", "Junction")) {
            $item = $item.ResolveLinkTarget($true)
            if (-not $item -or -not $item.Exists) { return $null }
            $executablePath = $item.FullName
        }
        # MSIX app aliases are zero-byte reparse points, not PE files.
        # Inspect the executable declared by the matching app manifest.
        if ($item.Length -eq 0 -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            $aliasName = $item.Name
            $targets = @(
                foreach ($package in Get-AppxPackage -ErrorAction Stop) {
                    $manifest = Get-AppxPackageManifest -Package $package -ErrorAction Stop
                    foreach ($app in $manifest.SelectNodes("//*[local-name()='Application']")) {
                        $aliases = $app.SelectNodes(".//*[local-name()='ExecutionAlias']")
                        if ($aliases | Where-Object { $_.Alias -eq $aliasName }) {
                            Join-Path $package.InstallLocation $app.Executable
                        }
                    }
                }
            )
            if ($targets.Count -ne 1) { return $null }
            $executablePath = $targets[0]
        }
        $stream = [IO.File]::OpenRead($executablePath)
        $reader = [IO.BinaryReader]::new($stream)
        try {
            $stream.Position = 0x3c
            $peOffset = $reader.ReadInt32()
            $stream.Position = $peOffset + 4
            switch ($reader.ReadUInt16()) {
                0xAA64 { return "arm64" }
                0x8664 { return "x64" }
                0x014c { return "x86" }
            }
        } finally {
            $reader.Dispose()
        }
    } catch { return $null }
    return $null
}
