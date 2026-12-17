from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/lib/bootstrap-pi.py"


class BootstrapPiTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("bootstrap_pi", SCRIPT)
        self.bootstrap = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.bootstrap)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo, self.home = self.root / "repo", self.root / "home"
        (self.repo / "config/pi").mkdir(parents=True)
        self.home.mkdir()
        self.key = "windows-x64" if os.name == "nt" else "linux-x64"
        name = f"pi-{self.key}." + ("zip" if os.name == "nt" else "tar.gz")
        buffer = io.BytesIO()
        if os.name == "nt":
            with zipfile.ZipFile(buffer, "w") as archive:
                archive.writestr("pi.exe", b"standalone fixture")
        else:
            with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
                member = tarfile.TarInfo("pi/pi")
                member.size, member.mode = len(b"standalone fixture"), 0o755
                archive.addfile(member, io.BytesIO(b"standalone fixture"))
        self.archive = buffer.getvalue()
        self.runtime = {"version": "1.1.0", "assets": {self.key: {"archive": name, "sha256": hashlib.sha256(self.archive).hexdigest()}}}
        self.write_runtime()
        self.calls = []

    def write_runtime(self):
        (self.repo / "config/pi/runtime.json").write_text(json.dumps(self.runtime))

    def process(self, command, **kwargs):
        self.calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, "1.1.0\n", "")

    def invoke(self, *options, process=None, which=None):
        output = io.StringIO()
        with patch.object(sys, "argv", [str(SCRIPT), "--repo-root", str(self.repo), "--home-dir", str(self.home), *options]), patch.object(self.bootstrap, "platform_key", return_value=self.key), patch.object(self.bootstrap.shutil, "which", side_effect=which or (lambda _: None)), patch.object(self.bootstrap.subprocess, "run", side_effect=process or self.process), patch.object(self.bootstrap.urllib.request, "urlopen", return_value=io.BytesIO(self.archive)), redirect_stdout(output), redirect_stderr(output):
            result = self.bootstrap.main()
        return result, output.getvalue()

    def test_platform_selection_matches_official_release_targets(self):
        for system, machine, expected in [("Windows", "AMD64", "windows-x64"), ("Windows", "ARM64", "windows-arm64"), ("Darwin", "x86_64", "darwin-x64"), ("Darwin", "arm64", "darwin-arm64"), ("Linux", "x86_64", "linux-x64"), ("Linux", "aarch64", "linux-arm64")]:
            with self.subTest(system=system, machine=machine):
                self.assertEqual(self.bootstrap.platform_key(system, machine), expected)
        with self.assertRaises(ValueError):
            self.bootstrap.platform_key("Linux", "riscv64")

    def test_emulated_python_selects_native_arm64_release(self):
        with patch.object(self.bootstrap.platform, "machine", return_value="AMD64"), patch.dict(os.environ, {"PROCESSOR_ARCHITEW6432": "ARM64", "PROCESSOR_ARCHITECTURE": "AMD64"}):
            self.assertEqual(self.bootstrap.platform_key("Windows"), "windows-arm64")
        for translated, expected in [("1", "darwin-arm64"), ("0", "darwin-x64")]:
            with self.subTest(translated=translated), patch.object(self.bootstrap.platform, "machine", return_value="x86_64"), patch.object(self.bootstrap.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, translated, "")):
                self.assertEqual(self.bootstrap.platform_key("Darwin"), expected)

    def test_runtime_only_installs_without_node_npm_or_plugin_settings(self):
        result, output = self.invoke("--runtime-only")
        self.assertEqual(result, 0, output)
        self.assertTrue(self.bootstrap.launcher_path(self.home).exists())
        self.assertTrue(self.calls)
        self.assertTrue(all(command[-1] == "--version" for command, _ in self.calls))
        self.assert_isolated_calls()

    def assert_isolated_calls(self):
        for _, kwargs in self.calls:
            self.assertNotEqual(Path(kwargs["cwd"]), self.repo)
            self.assertEqual(kwargs["env"]["PI_CODING_AGENT_DIR"], str(self.home / ".pi/agent"))

    def test_failed_download_validation_preserves_existing_launcher(self):
        launcher = self.bootstrap.launcher_path(self.home)
        launcher.parent.mkdir(parents=True, exist_ok=True)
        previous = "previous agent-kit/pi launcher"
        launcher.write_text(previous)
        for failure in ("checksum", "version"):
            with self.subTest(failure=failure):
                self.runtime["assets"][self.key]["sha256"] = "0" * 64 if failure == "checksum" else hashlib.sha256(self.archive).hexdigest()
                self.write_runtime()
                def bad_version(command, **kwargs):
                    self.calls.append((command, kwargs))
                    return subprocess.CompletedProcess(command, 0, "0.9.0\n", "")
                result, output = self.invoke("--runtime-only", process=bad_version)
                self.assertNotEqual(result, 0, output)
                self.assertIn("sha256" if failure == "checksum" else "version", output.lower())
                self.assertEqual(launcher.read_text(), previous)
                self.assertFalse((self.home / ".local/share/agent-kit/pi/1.1.0" / self.key).exists())
                if failure == "checksum":
                    self.assertEqual(self.calls, [])

    def test_archives_cannot_write_outside_installation_directory(self):
        for kind in ("zip", "tar.gz"):
            with self.subTest(kind=kind):
                archive = self.root / ("unsafe." + kind)
                destination = self.root / ("extract-" + kind)
                destination.mkdir()
                if kind == "zip":
                    with zipfile.ZipFile(archive, "w") as zipped:
                        zipped.writestr("../escaped", "bad")
                else:
                    with tarfile.open(archive, "w:gz") as tar:
                        member = tarfile.TarInfo("../escaped")
                        member.size = 3
                        tar.addfile(member, io.BytesIO(b"bad"))
                with self.assertRaises((ValueError, tarfile.FilterError)):
                    self.bootstrap.safe_extract(archive, destination)
                self.assertFalse((self.root / "escaped").exists())

    def prepare_plugins(self):
        with patch.object(self.bootstrap, "platform_key", return_value=self.key):
            executable = self.bootstrap.runtime_path(self.runtime, self.home)
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b"existing standalone")
        (self.repo / "config/pi/settings.json").write_text(json.dumps({"packages": ["npm:pi-example@1.2.3"]}))
        return str(executable)

    def test_plugins_require_node_separately_and_sync_before_install(self):
        pi = self.prepare_plugins()
        for node_version, fail_sync in [(None, False), ("v22.18.0", False), ("v22.19.0", True), ("v22.19.0", False)]:
            with self.subTest(node_version=node_version, fail_sync=fail_sync):
                self.calls.clear()
                def process(command, **kwargs):
                    self.calls.append((command, kwargs))
                    if fail_sync and "sync-pi-config.py" in str(command[1]):
                        raise subprocess.CalledProcessError(7, command)
                    return subprocess.CompletedProcess(command, 0, (node_version if command[0] == "node" else "1.1.0") + "\n", "")
                result, output = self.invoke("--plugins-only", process=process, which=lambda name: name if node_version else None)
                commands = [command for command, _ in self.calls]
                installs = [command for command in commands if "install" in command]
                if node_version == "v22.19.0" and not fail_sync:
                    self.assertEqual(result, 0, output)
                    self.assertEqual(installs, [[pi, "install", "npm:pi-example@1.2.3", "--no-approve"]])
                    self.assertIn("sync-pi-config.py", str(commands[-2][1]))
                    self.assertEqual(commands[-2][2], "apply")
                else:
                    self.assertNotEqual(result, 0, output)
                    self.assertEqual(installs, [])
                    if node_version != "v22.19.0":
                        self.assertIn("Node.js 22.19+", output)
                        self.assertFalse(any("sync-pi-config.py" in str(command) for command in commands))
                self.assert_isolated_calls()


if __name__ == "__main__":
    unittest.main()
