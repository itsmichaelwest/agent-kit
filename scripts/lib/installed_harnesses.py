#!/usr/bin/env python3
"""Identify harnesses from installed commands and desktop applications."""

import argparse
import configparser
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


APP_NAMES = {
    "claude": ("Claude", "Claude Desktop"),
    "codex": ("Codex", "OpenAI Codex"),
    "copilot": ("GitHub Copilot",),
}
DESKTOP_COMMANDS = {
    "claude": ("claude-desktop",),
    "codex": ("codex-desktop",),
    "copilot": ("github-copilot", "github-copilot-app", "copilot-desktop"),
}


def linux_desktop_apps(home: Path) -> set[str]:
    data_home = os.environ.get("XDG_DATA_HOME") or home / ".local/share"
    data_dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    roots = (Path(data_home), *(Path(path) for path in data_dirs.split(":")))
    app_by_name = {name.casefold(): app for app, names in APP_NAMES.items() for name in names}
    installed = set()
    for root in roots:
        for entry in (root / "applications").glob("*.desktop"):
            config = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                config.read(entry, encoding="utf-8")
                desktop = config["Desktop Entry"]
                app = app_by_name.get(desktop.get("Name", "").casefold())
                if not app or desktop.getboolean("Hidden", fallback=False):
                    continue
                command = shlex.split(desktop.get("TryExec") or desktop.get("Exec", ""))
                if command and shutil.which(command[0]):
                    installed.add(app)
            except (configparser.Error, KeyError, ValueError, OSError):
                continue
    return installed


def windows_desktop_apps(home: Path) -> set[str]:
    local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData/Local")
    roots = [local / "Programs", local / "AnthropicClaude"]
    roots.extend(Path(value) for key in ("ProgramFiles", "ProgramFiles(x86)") if (value := os.environ.get(key)))
    executables = {
        "claude": ("Claude/Claude.exe", "Claude.exe"),
        "codex": ("Codex/Codex.exe", "OpenAI/Codex/Codex.exe"),
        "copilot": ("GitHub Copilot/GitHub Copilot.exe", "GitHubCopilot/GitHubCopilot.exe"),
    }
    installed = {
        app for app, paths in executables.items()
        if any((root / path).is_file() for root in roots for path in paths)
    }
    powershell = shutil.which("powershell.exe")
    if not powershell:
        return installed
    try:
        result = subprocess.run(
            [
                powershell, "-NoProfile", "-NonInteractive", "-Command",
                "Get-AppxPackage | Select-Object -ExpandProperty Name; "
                "Get-StartApps | Select-Object -ExpandProperty Name",
            ],
            capture_output=True, text=True, errors="replace", timeout=10, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return installed
    registered = {name.strip().casefold() for name in result.stdout.splitlines()}
    for app, names in {
        "claude": {"claude", "anthropic.claude", "claudepbc"},
        "codex": {"openai.codex", "codex"},
        "copilot": {"github.copilot", "githubcopilot", "github.githubcopilot"},
    }.items():
        if registered & (names | {name.casefold() for name in APP_NAMES[app]}):
            installed.add(app)
    return installed


def installed_harnesses(home: Path) -> set[str]:
    installed = {
        app for app, commands in DESKTOP_COMMANDS.items()
        if any(shutil.which(command) for command in (app, *commands))
    }
    pi_launcher = home / ".local/bin" / ("pi.cmd" if os.name == "nt" else "pi")
    if shutil.which("pi") or shutil.which(str(pi_launcher)):
        installed.add("pi")
    if sys.platform == "darwin":
        installed.update(
            app for app, names in APP_NAMES.items()
            if any((root / f"{name}.app/Contents/Info.plist").is_file()
                   for root in (Path("/Applications"), home / "Applications") for name in names)
        )
    elif sys.platform == "win32":
        installed.update(windows_desktop_apps(home))
    elif sys.platform == "linux":
        installed.update(linux_desktop_apps(home))
    return installed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home-dir", type=Path, default=Path.home())
    args = parser.parse_args()
    print(" ".join(sorted(installed_harnesses(args.home_dir))))
