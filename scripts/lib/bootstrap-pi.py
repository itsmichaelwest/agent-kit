#!/usr/bin/env python3
"""Install standalone Pi and, separately, its Node-dependent baseline packages."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile


def platform_key(system: str | None = None, machine: str | None = None) -> str:
    system = (system or platform.system()).lower()
    if machine is None:
        machine = platform.machine()
        if system == "windows":
            # Emulated Python reports its process architecture; prefer the OS.
            machine = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE") or machine
        elif system == "darwin" and machine.lower() in ("x86_64", "amd64"):
            translated = subprocess.run(["/usr/sbin/sysctl", "-in", "sysctl.proc_translated"],
                                        text=True, capture_output=True, check=False)
            if translated.returncode == 0 and translated.stdout.strip() == "1":
                machine = "arm64"
    machine = machine.lower()
    systems = {"windows": "windows", "darwin": "darwin", "linux": "linux"}
    arches = {"amd64": "x64", "x86_64": "x64", "x64": "x64", "arm64": "arm64", "aarch64": "arm64"}
    if system not in systems or machine not in arches:
        raise ValueError(f"No standalone Pi release for {system}/{machine}")
    return f"{systems[system]}-{arches[machine]}"


def safe_extract(archive: Path, destination: Path) -> None:
    """Accept ordinary files/directories only, validating all paths before writing."""
    def target(name: str) -> Path:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
            raise ValueError(f"Unsafe archive path: {name}")
        result = destination.joinpath(*path.parts)
        if not result.resolve().is_relative_to(destination.resolve()):
            raise ValueError(f"Archive path escapes destination: {name}")
        return result

    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as source:
            entries = source.infolist()
            for item in entries:
                target(item.filename)
                kind = stat.S_IFMT(item.external_attr >> 16)
                if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ValueError("Archive links and special files are not supported")
            for item in entries:
                output = target(item.filename)
                if item.is_dir():
                    output.mkdir(parents=True, exist_ok=True)
                else:
                    output.parent.mkdir(parents=True, exist_ok=True)
                    with source.open(item) as incoming, output.open("wb") as outgoing:
                        shutil.copyfileobj(incoming, outgoing)
    else:
        with tarfile.open(archive, "r:gz") as source:
            entries = source.getmembers()
            for item in entries:
                target(item.name)
                if not (item.isdir() or item.isfile()):
                    raise ValueError("Archive links and special files are not supported")
            for item in entries:
                output = target(item.name)
                if item.isdir():
                    output.mkdir(parents=True, exist_ok=True)
                else:
                    output.parent.mkdir(parents=True, exist_ok=True)
                    with source.extractfile(item) as incoming, output.open("wb") as outgoing:
                        shutil.copyfileobj(incoming, outgoing)
                    output.chmod(item.mode & 0o755)


def runtime_path(runtime: dict, home: Path) -> Path:
    key = platform_key()
    root = home / ".local/share/agent-kit/pi" / runtime["version"] / key
    return root / ("pi.exe" if key.startswith("windows-") else "pi/pi")


def launcher_path(home: Path) -> Path:
    return home / ".local/bin" / ("pi.cmd" if os.name == "nt" else "pi")


def refuse_linked_path(path: Path, home: Path) -> None:
    for item in (path, *path.parents):
        if item == home.parent:
            break
        if item.is_symlink() or (item.exists() and getattr(item.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError(f"Refusing to write through a linked installation path: {item}")


def verify_runtime(executable: Path, version: str, home: Path) -> None:
    env = dict(os.environ, PI_CODING_AGENT_DIR=str(home / ".pi/agent"))
    with tempfile.TemporaryDirectory(prefix="agent-kit-pi-probe-") as cwd:
        result = subprocess.run([str(executable), "--version"], cwd=cwd, env=env,
                                check=True, text=True, capture_output=True)
    if result.stdout.strip() != version:
        raise ValueError("Installed standalone Pi does not match the pinned version")


def install_runtime(runtime: dict, home: Path) -> Path:
    version = runtime["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Pi runtime must declare an exact version")
    key = platform_key()
    asset = runtime["assets"][key]
    expected_name = f"pi-{key}" + (".zip" if key.startswith("windows-") else ".tar.gz")
    if asset["archive"] != expected_name or not re.fullmatch(r"[0-9a-f]{64}", asset["sha256"]):
        raise ValueError("Invalid standalone Pi archive or SHA256 pin")
    executable = runtime_path(runtime, home)
    install_dir = home / ".local/share/agent-kit/pi" / version / key
    launcher = launcher_path(home)
    refuse_linked_path(executable, home)
    refuse_linked_path(launcher, home)
    if launcher.exists() and "agent-kit/pi" not in launcher.read_text(encoding="utf-8").replace("\\", "/"):
        raise ValueError(f"Refusing to replace an unmanaged Pi launcher: {launcher}")
    if not executable.is_file():
        if install_dir.exists():
            raise ValueError(f"Incomplete Pi installation at {install_dir}; move it aside and retry")
        install_dir.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".pi-download-", dir=install_dir.parent) as temporary:
            staging = Path(temporary)
            archive = staging / expected_name
            url = f"https://github.com/earendil-works/pi/releases/download/v{version}/{expected_name}"
            digest = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=60) as response, archive.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    digest.update(chunk)
                    output.write(chunk)
            if digest.hexdigest() != asset["sha256"]:
                raise ValueError("Standalone Pi archive SHA256 mismatch; nothing installed")
            payload = staging / "payload"
            payload.mkdir()
            safe_extract(archive, payload)
            candidate = payload / executable.relative_to(install_dir)
            if not candidate.is_file():
                raise ValueError("Standalone Pi archive does not contain its executable")
            if os.name != "nt":
                candidate.chmod(0o755)
            verify_runtime(candidate, version, home)
            payload.rename(install_dir)
    else:
        verify_runtime(executable, version, home)
    # A wrapper keeps the executable beside its bundled resources on every OS.
    launcher.parent.mkdir(parents=True, exist_ok=True)
    content = (f'@echo off\n"{executable}" %*\n' if os.name == "nt"
               else f'#!/bin/sh\nexec {shlex.quote(str(executable))} "$@"\n')
    launcher.write_text(content, encoding="utf-8", newline="\n")
    launcher.chmod(0o755)
    return executable


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--home-dir", type=Path, default=Path.home())
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--runtime-only", action="store_true")
    actions.add_argument("--plugins-only", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11+ is required")
    repo, home = args.repo_root.resolve(), args.home_dir.resolve()
    try:
        runtime = json.loads((repo / "config/pi/runtime.json").read_text(encoding="utf-8"))
        if not re.fullmatch(r"\d+\.\d+\.\d+", runtime["version"]):
            raise ValueError("Pi runtime must declare an exact version")
        pi = runtime_path(runtime, home) if args.plugins_only else install_runtime(runtime, home)
        if not pi.is_file():
            raise ValueError("Standalone Pi is not installed; run setup bootstrap-pi first")
        env = os.environ.copy()
        env["PI_CODING_AGENT_DIR"] = str(home / ".pi/agent")
        with tempfile.TemporaryDirectory(prefix="agent-kit-pi-") as cwd:
            def run(command: list[str], capture: bool = False) -> subprocess.CompletedProcess:
                return subprocess.run(command, cwd=cwd, env=env, check=True, text=True, capture_output=capture)

            if args.plugins_only:
                verify_runtime(pi, runtime["version"], home)
            if not args.runtime_only:
                settings = json.loads((repo / "config/pi/settings.json").read_text(encoding="utf-8"))
                packages = settings.get("packages", [])
                if not all(isinstance(p, str) and re.fullmatch(r"npm:(?:@[\w.-]+/)?[\w.-]+@\d+\.\d+\.\d+(?:-[\w.-]+)?", p) for p in packages):
                    raise ValueError("Pi packages must use exact npm version pins")
                node, npm = shutil.which("node"), shutil.which("npm")
                if not node or not npm:
                    raise ValueError("Pi plugins require Node.js 22.19+ and npm; install Node separately with setup install")
                node_version = run([node, "--version"], True).stdout.strip().lstrip("v")
                match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", node_version)
                if not match or tuple(map(int, match.groups())) < (22, 19, 0):
                    raise ValueError("Pi plugins require Node.js 22.19+ and npm")
                run([sys.executable, str(repo / "scripts/lib/sync-pi-config.py"), "apply", "--repo-root", str(repo), "--home-dir", str(home)])
                for extension in packages:
                    run([str(pi), "install", extension, "--no-approve"])
        print(f"Standalone Pi {runtime['version']} ready: {pi}")
        print(f"Launcher: {launcher_path(home)} (add {home / '.local/bin'} to PATH if needed)")
        if not args.runtime_only:
            print("Pi baseline packages installed. Sign in interactively with pi /login.")
        return 0
    except (OSError, ValueError, KeyError, tarfile.TarError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"[ERROR] Pi bootstrap failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
