# Single entry point for Windows setup.
param(
    [Parameter(Position=0)]
    [ValidateSet("install", "compile-agents", "link", "link-dotfiles", "link-ai-agents", "reset", "status", "project-agents", "update-skills", "install-skill", "uninstall-skill", "list-skills", "reconcile-skills", "doctor", "bootstrap-pi", "install-pi-plugins", "preview-pi-config", "sync-pi-config", "check-pi-config")]
    [string]$Action,

    [string]$ProjectPath,
    [Alias("s")]
    [string[]]$Skill,
    [Alias("a")]
    [string[]]$Agent,
    [switch]$All,
    [switch]$AllowX64Fallback,
    [switch]$Copy,
    [string[]]$Subagent,
    [switch]$FullDepth,
    [switch]$SkipSubmodules,
    [switch]$Strict,
    [switch]$Help,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$RemainingArgs
)

# --- PowerShell 7 bootstrap (runs under PS 5.1) ---
if ($PSVersionTable.PSVersion.Major -lt 7) {
    if (-not (Get-Command pwsh -ErrorAction SilentlyContinue)) {
        if ($Action -eq "install" -and -not $All) {
            if ([Console]::IsInputRedirected) {
                Write-Host "[ERROR] Interactive install requires a terminal. Use 'setup.ps1 install -All' for unattended setup." -ForegroundColor Red
                exit 1
            }
            $bootstrapAnswer = Read-Host "Install PowerShell 7 to run setup? [y/N]"
            if ($bootstrapAnswer -notin @("y", "Y", "yes", "YES", "Yes")) { exit 0 }
        }
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Host "[ERROR] winget is required. Install App Installer from the Microsoft Store." -ForegroundColor Red
            exit 1
        }
        Write-Host "[INFO] Installing PowerShell 7..." -ForegroundColor Green
        $bootstrapArch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToLowerInvariant()
        if ($bootstrapArch -notin @("x64", "arm64")) {
            Write-Host "[ERROR] Unsupported Windows architecture: $bootstrapArch" -ForegroundColor Red
            exit 1
        }
        winget install --id Microsoft.PowerShell --exact --architecture $bootstrapArch -h --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path","User") + ";" +
                     [System.Environment]::GetEnvironmentVariable("Path","Machine")
        if (-not (Get-Command pwsh -ErrorAction SilentlyContinue)) {
            Write-Host "[ERROR] Failed to install PowerShell 7. Install manually from https://aka.ms/powershell" -ForegroundColor Red
            exit 1
        }
    }
    Write-Host "[INFO] Re-launching under PowerShell 7..." -ForegroundColor Green
    $argList = @('-NoProfile', '-File', $MyInvocation.MyCommand.Path)
    foreach ($key in $PSBoundParameters.Keys) {
        $val = $PSBoundParameters[$key]
        if ($key -eq "RemainingArgs") { $argList += $val }
        elseif ($val -is [switch]) { if ($val) { $argList += "-$key" } }
        else { $argList += "-$key"; $argList += $val }
    }
    & pwsh @argList
    exit $LASTEXITCODE
}
# --- End bootstrap ---

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
$ScriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DotfilesDir = Split-Path -Parent $ScriptsDir

. "$ScriptsDir\lib\helpers.ps1"
. "$ScriptsDir\lib\install-deps.ps1"
. "$ScriptsDir\lib\install-toolchains.ps1"
. "$ScriptsDir\lib\bootstrap-pi.ps1"
. "$ScriptsDir\lib\sync-pi-config.ps1"
. "$ScriptsDir\lib\compile-agents.ps1"
. "$ScriptsDir\lib\link-dotfiles.ps1"
. "$ScriptsDir\lib\link-ai-agents.ps1"
. "$ScriptsDir\lib\update-skills.ps1"
. "$ScriptsDir\lib\reconcile-skills.ps1"
. "$ScriptsDir\lib\uninstall-skill.ps1"
. "$ScriptsDir\lib\doctor-skills.ps1"
. "$ScriptsDir\lib\doctor-links.ps1"

if ($Help -or -not $Action) {
    Write-Host @"
Usage: setup.ps1 <command> [options]

Commands:
  install             Choose dependencies, toolchains, and links
  compile-agents      Compile agent templates into tool outputs
  link                Link dotfiles and shared agent assets
  link-dotfiles       Link base dotfiles only
  link-ai-agents      Link shared agent assets only
  update-skills       Install/update skills from manifest
  install-skill       Interactively install one source via npx skills, reconcile, then doctor
  uninstall-skill     Uninstall one upstream skill, update manifest, then doctor
  list-skills         Show skills and install status
  reconcile-skills    Add out-of-band npx skills installs to manifest + lockfile
  doctor              Check skills manifest/lockfile/disk consistency and that
                      links for installed harnesses are in place
  bootstrap-pi        Install standalone Pi (no Node.js required)
  install-pi-plugins  Install Pi baseline packages (requires Node.js/npm)
  preview-pi-config   Preview portable Pi settings without writes
  sync-pi-config      Apply portable Pi settings, preserving local settings
  check-pi-config     Check portable Pi settings for drift
  reset               Remove all links and uninstall dependencies
  status              Show current link status
  project-agents      Link agents into a project (-ProjectPath required)

Options:
  -ProjectPath <path>  Project path (for project-agents)
  -Skill, -s <name>    Skill selector for install-skill
  -Agent, -a <name>    Agent selector for install-skill
  -All                Install every component without prompts; also selects all install-skill entries
  -AllowX64Fallback   On ARM64, allow x64 CLI packages when no native installer exists
  -SkipSubmodules      Skip git submodule initialization
  -Help                Show this help
"@
    exit 0
}

# Submodules
if ($All -and $Action -ne "install" -and $Action -ne "install-skill") {
    Write-Err "-All is only valid with install or install-skill"
    exit 1
}
if ($AllowX64Fallback -and $Action -ne "install") {
    Write-Err "-AllowX64Fallback is only valid with install"
    exit 1
}
if ($Action -eq "install" -and -not $All -and [Console]::IsInputRedirected) {
    Write-Err "Interactive install requires a terminal. Use 'setup.ps1 install -All' for unattended setup."
    exit 1
}

function Confirm-Install {
    param([string]$Label)
    if ($All) { return $true }
    while ($true) {
        $answer = Read-Host "$Label [y/N]"
        switch ($answer.ToLowerInvariant()) {
            { $_ -in @("y", "yes") } { return $true }
            { $_ -in @("", "n", "no") } { return $false }
            default { Write-Host "Enter y or n." }
        }
    }
}

function Confirm-X64Fallback {
    param([string]$Package)
    if ($AllowX64Fallback) { return $true }
    if ($All) {
        Write-Warn "Skipping $Package x64 fallback; add -AllowX64Fallback to opt in during unattended setup."
        return $false
    }
    return (Confirm-Install "WinGet found no ARM64 installer for $Package. Install its x64 version under emulation?")
}

if (-not $SkipSubmodules -and (Test-Path "$DotfilesDir\.gitmodules")) {
    Write-Info "Initializing git submodules..."
    git -C $DotfilesDir submodule update --init --recursive 2>$null
}

function Show-Status {
    Write-Info "Current link status"
    Write-Host ""

    # Dotfiles
    Write-Info "Dotfiles:"
    $dotfileTargets = @(
        "$env:USERPROFILE\.gitconfig"
        "$env:USERPROFILE\.gitignore_global"
        "$env:USERPROFILE\.config\starship.toml"
        $PROFILE
    )
    foreach ($target in $dotfileTargets) {
        if (Test-Path $target) {
            $item = Get-Item $target -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                Write-Host "  [OK] $target -> $($item.Target)" -ForegroundColor Green
            } else {
                Write-Host "  [EXISTS] $target (not a symlink)" -ForegroundColor Yellow
            }
        } else {
            Write-Host "  [MISSING] $target" -ForegroundColor Red
        }
    }

    # AI agents (from manifest)
    Write-Host ""
    Write-Info "AI agent links:"
    Show-AiAgentStatus $DotfilesDir
}

function Get-InstallSkillArgs {
    $args = @($RemainingArgs)
    foreach ($name in $Skill) { $args += @("-s", $name) }
    foreach ($name in $Agent) { $args += @("-a", $name) }
    if ($All) { $args += "--all" }
    if ($Copy) { $args += "--copy" }
    foreach ($name in $Subagent) { $args += @("--subagent", $name) }
    if ($FullDepth) { $args += "--full-depth" }
    return $args
}

switch ($Action) {
    "install"        {
        if (Confirm-Install "Install CLI dependencies and Python?") { $code = Install-Deps; if ($code -ne 0) { exit $code } }
        if (Confirm-Install "Install Node.js LTS?") { $code = Install-NodeToolchain; if ($code -ne 0) { exit $code } }
        if (Confirm-Install "Install Rust via rustup?") { $code = Install-RustToolchain; if ($code -ne 0) { exit $code } }
        if (Confirm-Install "Install standalone Pi (no Node.js required)?") { $code = Bootstrap-Pi $DotfilesDir; if ($code -ne 0) { exit $code } }
        if (Confirm-Install "Install Pi baseline plugins (requires Node.js/npm)?") { $code = Bootstrap-Pi $DotfilesDir -PluginsOnly; if ($code -ne 0) { exit $code } }
        if (Confirm-Install "Compile agents and link shared assets and dotfiles?") {
            $code = Compile-Agents $DotfilesDir; if ($code -ne 0) { exit $code }
            Link-Dotfiles $DotfilesDir; Link-AiAgents $DotfilesDir
        }
    }
    "compile-agents" { $code = Compile-Agents $DotfilesDir; if ($code -ne 0) { exit $code } }
    "link"           { $code = Compile-Agents $DotfilesDir; if ($code -ne 0) { exit $code }; Link-Dotfiles $DotfilesDir; Link-AiAgents $DotfilesDir }
    "link-dotfiles"  { Link-Dotfiles $DotfilesDir }
    "link-ai-agents" { $code = Compile-Agents $DotfilesDir; if ($code -ne 0) { exit $code }; Link-AiAgents $DotfilesDir }
    "update-skills"  { $code = Update-Skills $DotfilesDir; if ($code -ne 0) { exit $code } }
    "install-skill"  { $installArgs = Get-InstallSkillArgs; $code = Install-Skill $DotfilesDir $installArgs; if ($code -ne 0) { exit $code }; $code = Invoke-ReconcileSkills $DotfilesDir; if ($code -ne 0) { exit $code }; $code = Invoke-DoctorSkills $DotfilesDir -Strict; if ($code -ne 0) { exit $code } }
    "uninstall-skill" { if ($RemainingArgs.Count -gt 1) { Write-Err "Usage: setup.ps1 uninstall-skill <installed-skill-name>"; exit 1 }; $code = Uninstall-Skill $DotfilesDir ($RemainingArgs | Select-Object -First 1); if ($code -ne 0) { exit $code }; $code = Invoke-DoctorSkills $DotfilesDir -Strict; if ($code -ne 0) { exit $code } }
    "list-skills"    { $code = List-Skills $DotfilesDir; if ($code -ne 0) { exit $code } }
    "reconcile-skills" { $code = Invoke-ReconcileSkills $DotfilesDir; if ($code -ne 0) { exit $code } }
    "doctor"         { $code = Invoke-DoctorSkills $DotfilesDir -Strict:$Strict; $linkCode = Invoke-DoctorLinks $DotfilesDir -Strict:$Strict; if ($code -ne 0) { exit $code }; if ($linkCode -ne 0) { exit $linkCode } }
    "bootstrap-pi" { $code = Bootstrap-Pi $DotfilesDir; if ($code -ne 0) { exit $code } }
    "install-pi-plugins" { $code = Bootstrap-Pi $DotfilesDir -PluginsOnly; if ($code -ne 0) { exit $code } }
    "preview-pi-config" { $code = Sync-PiConfig $DotfilesDir -Action preview; if ($code -ne 0) { exit $code } }
    "sync-pi-config" { $code = Sync-PiConfig $DotfilesDir -Action apply; if ($code -ne 0) { exit $code } }
    "check-pi-config" { $code = Sync-PiConfig $DotfilesDir -Action check; if ($code -ne 0) { exit $code } }
    "reset"          { Unlink-Dotfiles; Unlink-AiAgents $DotfilesDir; Uninstall-Deps; Uninstall-Toolchains }
    "status"         { Show-Status }
    "project-agents" {
        if (-not $ProjectPath) { Write-Err "Missing -ProjectPath"; exit 1 }
        if (-not (Test-Path $ProjectPath)) { Write-Err "Not a directory: $ProjectPath"; exit 1 }
        if ("claude" -notin @(Get-InstalledAiHarnesses $DotfilesDir)) {
            Write-Info "Claude is not installed, skipping project agent links"
            exit 0
        }
        Write-Info "Linking agents into: $ProjectPath"
        Link-AiAgentTarget "$DotfilesDir\agents" "$ProjectPath\.claude\agents"
    }
}

Write-Info "Done"
