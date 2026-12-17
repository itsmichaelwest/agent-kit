# Link/unlink AI agent configs using the JSON manifest (Windows).

function Get-InstalledAiHarnesses {
    param([string]$DotfilesDir)

    $python = Resolve-PythonCommand
    if (-not $python) { throw "Python 3.11+ is required to detect installed AI harnesses" }
    $script = Join-Path $DotfilesDir "scripts\lib\installed_harnesses.py"
    $names = & $python[0] @($python | Select-Object -Skip 1) $script --home-dir $env:USERPROFILE
    if ($LASTEXITCODE -ne 0) { throw "Could not detect installed AI harnesses" }
    $names -split ' ' | Where-Object { $_ }
}

function Get-ActiveAiAgentTargets {
    param([object]$Manifest, [string[]]$Installed)

    foreach ($target in $Manifest.targets) {
        if ($target.harnesses | Where-Object { $_ -in $Installed }) { $target }
    }
}

function Get-AiAgentStateFile {
    $stateRoot = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { $env:USERPROFILE }
    return Join-Path $stateRoot "agent-kit\ai-agent-layout-version"
}

function Resolve-AiAgentTargetPath {
    param([string]$RawPath)

    return ($RawPath -replace '^~', $env:USERPROFILE) -replace '/', '\'
}

# Fingerprint the link topology. Document order, not sorted, so doctor-links.py
# and link-ai-agents.sh reproduce it without agreeing on a collation order.
# Formatting-only edits do not change it; adding, removing, or repointing a
# target does. Kept byte-identical across all three implementations.
function Get-AiAgentManifestDigest {
    param([object]$Manifest)

    $lines = foreach ($target in $Manifest.targets) {
        "{0}|{1}|{2}" -f $target.source, $Manifest.sources.($target.source), $target.path
    }

    $bytes = [Text.Encoding]::UTF8.GetBytes(($lines -join "`n"))
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $hash = $sha.ComputeHash($bytes)
    } finally {
        $sha.Dispose()
    }

    return ([BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant().Substring(0, 8)
}

function Get-AiAgentLayoutMarkerValue {
    param([object]$Manifest)

    $version = if ($Manifest.layoutVersion) { $Manifest.layoutVersion } else { "0" }
    return "{0}+{1}" -f $version, (Get-AiAgentManifestDigest $Manifest)
}

function Test-AiAgentLink {
    param([string]$Source, [string]$Target)

    $item = Get-Item -LiteralPath $Target -Force -ErrorAction SilentlyContinue
    if ($item.LinkType -notin @("SymbolicLink", "Junction")) { return $false }
    $destination = $item.ResolveLinkTarget($false)
    return $destination -and $destination.FullName -eq $Source
}

function Link-AiAgentTarget {
    param([string]$Source, [string]$Target)

    if (Test-AiAgentLink $Source $Target) {
        Write-Host "  [SKIP] $Target"
        return
    }
    if (Get-Item -LiteralPath $Target -Force -ErrorAction SilentlyContinue) {
        Write-Warn "Leaving occupied agent target in place: $Target (see docs/linking.md)"
        return
    }

    [System.IO.Directory]::CreateDirectory((Split-Path -Parent $Target)) | Out-Null
    $type = if (Test-Path -LiteralPath $Source -PathType Container) { "Junction" } else { "SymbolicLink" }
    try {
        New-Item -ItemType $type -Path $Target -Target $Source -ErrorAction Stop | Out-Null
    } catch {
        if ($type -ne "SymbolicLink" -or -not (Get-Command gsudo -ErrorAction SilentlyContinue)) { throw }
        gsudo New-Item -ItemType SymbolicLink -Path $Target -Target $Source -ErrorAction Stop | Out-Null
        if (-not (Test-AiAgentLink $Source $Target)) { throw "Could not create symbolic link: $Target" }
    }
    Write-Host "  [LINK] $Source -> $Target"
}

function Unlink-AiAgentTarget {
    param([string]$Source, [string]$Target)

    if (Test-AiAgentLink $Source $Target) {
        Remove-Item -LiteralPath $Target -Force -ErrorAction Stop
        Write-Host "  [REMOVED] $Target"
    }
}

function Write-AiAgentLayoutMarker {
    param([object]$Manifest)

    $marker = Get-AiAgentStateFile
    $expected = Get-AiAgentLayoutMarkerValue $Manifest
    if ((Test-Path $marker) -and (Get-Content $marker -Raw).Trim() -eq $expected) { return }
    [System.IO.Directory]::CreateDirectory((Split-Path -Parent $marker)) | Out-Null
    Set-Content -Path $marker -Value $expected -NoNewline
}

function Link-ManifestAiTargets {
    param([string]$DotfilesDir, [object]$Manifest, [string[]]$Installed)

    foreach ($target in (Get-ActiveAiAgentTargets $Manifest $Installed)) {
        $sourceRel = $Manifest.sources.($target.source)
        if (-not $sourceRel) {
            Write-Warn "Unknown source key '$($target.source)', skipping"
            continue
        }

        $sourceAbs = Join-Path $DotfilesDir $sourceRel
        $targetPath = Resolve-AiAgentTargetPath $target.path

        if (-not (Test-Path $sourceAbs)) {
            Write-Warn "Missing source: $sourceAbs, skipping"
            continue
        }

        Link-AiAgentTarget $sourceAbs $targetPath
    }
}

function Link-CopilotAgents {
    param([string]$DotfilesDir)

    $sourceDir = Join-Path $DotfilesDir "agents"
    $targetDir = Join-Path $env:USERPROFILE ".copilot\agents"

    if (-not (Test-Path $sourceDir)) {
        Write-Warn "Missing source directory: $sourceDir"
        return
    }

    $target = Get-Item -LiteralPath $targetDir -Force -ErrorAction SilentlyContinue
    if ($target -and ((-not $target.PSIsContainer) -or ($target.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
        Write-Warn "Leaving occupied Copilot agents directory in place: $targetDir (see docs/linking.md)"
        return
    }

    Get-ChildItem -Path $sourceDir -Filter "*.md" -File | Where-Object { $_.Name -notlike "*.agent.md" } | Sort-Object Name | ForEach-Object {
        $targetPath = Join-Path $targetDir ($_.BaseName + ".agent.md")
        Link-AiAgentTarget $_.FullName $targetPath
    }
}

function Unlink-CopilotAgents {
    param([string]$DotfilesDir)

    $sourceDir = Join-Path $DotfilesDir "agents"
    $targetDir = Join-Path $env:USERPROFILE ".copilot\agents"

    $target = Get-Item -LiteralPath $targetDir -Force -ErrorAction SilentlyContinue
    if (-not (Test-Path $sourceDir) -or
        ($target -and ($target.Attributes -band [IO.FileAttributes]::ReparsePoint))) { return }

    Get-ChildItem -Path $sourceDir -Filter "*.md" -File | Where-Object { $_.Name -notlike "*.agent.md" } | Sort-Object Name | ForEach-Object {
        $targetPath = Join-Path $targetDir ($_.BaseName + ".agent.md")
        Unlink-AiAgentTarget $_.FullName $targetPath
    }
}

function Show-TargetStatus {
    param([string]$Source, [string]$TargetPath)

    if (Test-AiAgentLink $Source $TargetPath) {
        Write-Host "  [OK] $TargetPath -> $Source" -ForegroundColor Green
    } elseif (Get-Item -LiteralPath $TargetPath -Force -ErrorAction SilentlyContinue) {
        Write-Host "  [CONFLICT] $TargetPath (expected a link to $Source)" -ForegroundColor Yellow
    } else {
        Write-Host "  [MISSING] $TargetPath" -ForegroundColor Red
    }
}

function Get-AiAgentLayoutStatus {
    param([string]$DotfilesDir, [object]$Manifest, [string[]]$Installed)

    $marker = ""
    $markerFile = Get-AiAgentStateFile
    if (Test-Path $markerFile) {
        $marker = (Get-Content $markerFile -Raw).Trim()
    }

    # Derived from the manifest, never a hand-maintained list: a target added to
    # ai-agent-links.json without a re-link must show up here.
    $expectedMarker = Get-AiAgentLayoutMarkerValue $Manifest
    $currentOk = $true
    foreach ($target in (Get-ActiveAiAgentTargets $Manifest $Installed)) {
        $source = Join-Path $DotfilesDir $Manifest.sources.($target.source)
        if (-not (Test-AiAgentLink $source (Resolve-AiAgentTargetPath $target.path))) {
            $currentOk = $false
            break
        }
    }
    if ("copilot" -in $Installed) {
        $agentDir = Get-Item -LiteralPath (Join-Path $env:USERPROFILE ".copilot\agents") -Force -ErrorAction SilentlyContinue
        if (-not $agentDir.PSIsContainer -or ($agentDir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            $currentOk = $false
        }
    }

    if ($marker -eq $expectedMarker -and $currentOk) {
        return "current"
    }
    if ($currentOk -or $marker -eq $expectedMarker) {
        return "mixed"
    }

    return "unknown"
}

function Unlink-AiAgents {
    param([string]$DotfilesDir)

    $config = Join-Path $DotfilesDir "scripts\ai-agent-links.json"

    if (-not (Test-Path $config)) {
        Write-Err "Missing config: $config"
        return
    }

    Write-Info "Removing AI agent links..."

    $manifest = Get-Content $config -Raw | ConvertFrom-Json

    foreach ($target in $manifest.targets) {
        $sourceRel = $manifest.sources.($target.source)
        if ($sourceRel) {
            Unlink-AiAgentTarget (Join-Path $DotfilesDir $sourceRel) (Resolve-AiAgentTargetPath $target.path)
        }
    }

    Unlink-CopilotAgents $DotfilesDir

    $markerFile = Get-AiAgentStateFile
    if (Test-Path $markerFile) {
        Remove-Item $markerFile -Force
    }
}

function Link-AiAgents {
    param([string]$DotfilesDir)

    $config = Join-Path $DotfilesDir "scripts\ai-agent-links.json"

    if (-not (Test-Path $config)) {
        Write-Err "Missing config: $config"
        return
    }

    $installed = @(Get-InstalledAiHarnesses $DotfilesDir)
    if (-not $installed) {
        Write-Info "No supported AI harnesses installed, skipping agent links"
        return
    }

    Write-Info "Linking shared agent assets for $($installed -join ' ')..."
    $manifest = Get-Content $config -Raw | ConvertFrom-Json

    Link-ManifestAiTargets $DotfilesDir $manifest $installed
    if ("copilot" -in $installed) {
        Link-CopilotAgents $DotfilesDir
    }
    Write-AiAgentLayoutMarker $manifest
}

function Show-AiAgentStatus {
    param([string]$DotfilesDir)

    $config = Join-Path $DotfilesDir "scripts\ai-agent-links.json"

    if (-not (Test-Path $config)) {
        Write-Warn "Cannot read manifest"
        return
    }

    $manifest = Get-Content $config -Raw | ConvertFrom-Json

    $installed = @(Get-InstalledAiHarnesses $DotfilesDir)
    if (-not $installed) {
        Write-Info "No supported AI harnesses installed"
        return
    }

    $markerFile = Get-AiAgentStateFile
    $layoutVersion = if (Test-Path $markerFile) { (Get-Content $markerFile -Raw).Trim() } else { "none" }
    Write-Host "  Layout: $(Get-AiAgentLayoutStatus $DotfilesDir $manifest $installed)"
    Write-Host "  Layout version marker: $layoutVersion"

    foreach ($target in (Get-ActiveAiAgentTargets $manifest $installed)) {
        $targetPath = Resolve-AiAgentTargetPath $target.path
        Show-TargetStatus (Join-Path $DotfilesDir $manifest.sources.($target.source)) $targetPath
    }

    $sourceDir = Join-Path $DotfilesDir "agents"
    if ("copilot" -in $installed -and (Test-Path $sourceDir)) {
        Get-ChildItem -Path $sourceDir -Filter "*.md" -File | Where-Object { $_.Name -notlike "*.agent.md" } | Sort-Object Name | ForEach-Object {
            $targetPath = Join-Path $env:USERPROFILE ".copilot\agents\$($_.BaseName).agent.md"
            Show-TargetStatus $_.FullName $targetPath
        }
    }
}
