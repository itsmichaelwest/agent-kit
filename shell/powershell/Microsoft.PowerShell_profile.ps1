# =============================================================================
# POWERSHELL PROFILE
# =============================================================================

# Oh-My-Posh prompt
if (Get-Command oh-my-posh -ErrorAction SilentlyContinue) {
    $profileDir = Split-Path -Parent $PROFILE
    oh-my-posh init pwsh --config "$profileDir\pure.omp.json" | Invoke-Expression
}

# =============================================================================
# NODE (fnm)
# =============================================================================

if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -ne [System.Runtime.InteropServices.Architecture]::Arm64 -and
    (Get-Command fnm -ErrorAction SilentlyContinue)) {
    fnm env --use-on-cd --shell powershell | Out-String | Invoke-Expression
}

# =============================================================================
# MODULES
# =============================================================================

# Local module path (avoids OneDrive sync issues)
$localModDir = "$env:LOCALAPPDATA\PowerShell\Modules"
if ((Test-Path $localModDir) -and ($env:PSModulePath -notlike "*$localModDir*")) {
    $env:PSModulePath = "$localModDir;$env:PSModulePath"
}

# z — jump to frecent directories
Import-Module z -ErrorAction SilentlyContinue

# PSFzf — fuzzy finder (Ctrl+R for history, Ctrl+T for files)
if (Get-Module -ListAvailable -Name PSFzf) {
    Import-Module PSFzf
    Set-PsFzfOption -PSReadlineChordProvider 'Ctrl+t' -PSReadlineChordReverseHistory 'Ctrl+r'
}

# =============================================================================
# PSREADLINE
# =============================================================================

Set-PSReadLineOption -EditMode Windows
Set-PSReadLineOption -MaximumHistoryCount 10000
Set-PSReadLineOption -HistoryNoDuplicates
Set-PSReadLineOption -BellStyle None

# Prediction needs an interactive TTY — skip in non-console hosts (Codex, redirected I/O)
# to avoid "predictive IntelliSense cannot be used" warnings.
$isInteractiveConsole = $Host.Name -eq 'ConsoleHost' -and
    -not [Console]::IsInputRedirected -and
    -not [Console]::IsOutputRedirected -and
    -not [Console]::IsErrorRedirected
if ($isInteractiveConsole) {
    Set-PSReadLineOption -PredictionSource History
    Set-PSReadLineOption -PredictionViewStyle ListView
}

# =============================================================================
# EZA (modern ls)
# =============================================================================

if (Get-Command eza -ErrorAction SilentlyContinue) {
    function ls-eza { eza --long --group-directories-first --icons --color @args }
    Set-Alias ls ls-eza

    function ll { eza -l --all --group-directories-first --icons @args }
    function la { eza -la --group-directories-first --icons @args }
    function lt { eza --tree --git-ignore --icons @args }
}

# =============================================================================
# PATH
# =============================================================================

foreach ($binDir in @(
    "$env:USERPROFILE\.bun\bin"
    "$env:USERPROFILE\.cargo\bin"
    "$env:USERPROFILE\.local\bin"
)) {
    if ((Test-Path -LiteralPath $binDir -PathType Container) -and
        (($env:PATH -split ';') -notcontains $binDir)) {
        $env:PATH += ";$binDir"
    }
}

# Prefer the kit's standalone Pi launcher over an npm installation.
$userBin = "$env:USERPROFILE\.local\bin"
if (Test-Path -LiteralPath $userBin -PathType Container) {
    $otherPaths = ($env:PATH -split ';') -ne $userBin
    $env:PATH = (@($userBin) + $otherPaths) -join ';'
}
