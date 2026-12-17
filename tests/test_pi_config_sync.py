"""Exercise the sync CLI's ownership and machine-local data boundaries."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/lib/sync-pi-config.py"


class PiConfigSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.home = self.root / "home"
        self.source = self.repo / "config/pi"
        self.agent = self.home / ".pi/agent"
        self.settings = self.agent / "settings.json"
        self.put(self.source / "settings.json", {
            "defaultProjectTrust": "ask",
            "packages": ["npm:pi-subagents@1.2.3"]})
        self.put(self.source / "settings.windows.json", {"shellPath": "pwsh.exe"})
        self.put(self.source / "web-search.json", {"provider": "exa"})
        self.put(self.source / "subagents.json", {"maxSubagentSpawnsPerSession": 12})

    def put(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def run_sync(self, action, platform="windows"):
        return subprocess.run([sys.executable, str(SCRIPT), action,
                               "--repo-root", str(self.repo), "--home-dir", str(self.home),
                               "--platform", platform], capture_output=True, text=True)

    def test_apply_preserves_local_state_updates_pins_and_is_idempotent(self):
        self.put(self.settings, {"localPreference": 42, "defaultProvider": "old",
                                 "packages": ["npm:pi-subagents@0.9.0", "npm:personal@3"]})
        self.put(self.agent / "web-search.json", {"localPreference": True})
        self.put(self.agent / "extensions/subagent/config.json", {"localPreference": 9})
        auth = self.agent / "auth.json"
        auth.write_text("not JSON: private auth must never be read", encoding="utf-8")
        result = self.run_sync("apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        live = json.loads(self.settings.read_text())
        self.assertEqual(live, {"localPreference": 42, "defaultProvider": "old",
                                "defaultProjectTrust": "ask",
                                "packages": ["npm:pi-subagents@1.2.3", "npm:personal@3"],
                                "shellPath": "pwsh.exe"})
        for relative in ("web-search.json", "extensions/subagent/config.json"):
            self.assertIn("localPreference", json.loads((self.agent / relative).read_text()))
        backups = list((self.agent / "agent-kit-backups").glob("*.json"))
        self.assertTrue(backups)
        self.assertTrue(all("localPreference" not in path.read_text() for path in backups))
        before = self.settings.stat().st_mtime_ns
        self.assertEqual(self.run_sync("apply").returncode, 0)
        self.assertEqual(self.run_sync("check").returncode, 0)
        self.assertEqual(before, self.settings.stat().st_mtime_ns)
        self.assertEqual(backups, list((self.agent / "agent-kit-backups").glob("*.json")))
        self.assertEqual(auth.read_text(), "not JSON: private auth must never be read")

    def test_preview_and_check_do_not_create_home_and_posix_omits_overlay(self):
        self.assertEqual(self.run_sync("preview").returncode, 0)
        self.assertEqual(self.run_sync("check").returncode, 1)
        self.assertFalse(self.home.exists())
        result = self.run_sync("apply", "posix")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("shellPath", json.loads(self.settings.read_text()))

    def test_package_pin_update_preserves_filters_and_keeps_private_sources_out_of_backups(self):
        private_package = "git:https://example.test/private-package"
        self.put(self.settings, {"packages": [
            {"source": "npm:pi-subagents@0.9.0", "skills": ["selected"]},
            private_package,
        ]})
        result = self.run_sync("apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.settings.read_text())["packages"], [
            {"source": "npm:pi-subagents@1.2.3", "skills": ["selected"]},
            private_package,
        ])
        backups = list((self.agent / "agent-kit-backups").glob("*.json"))
        self.assertTrue(backups)
        self.assertTrue(all(private_package not in path.read_text() for path in backups))

    def test_real_baseline_preserves_home_work_and_unconfigured_provider_choices(self):
        actual = json.loads((SCRIPT.parents[2] / "config/pi/settings.json").read_text())
        self.put(self.source / "settings.json", actual)
        for local in ({"defaultProvider": "openai", "defaultModel": "personal-model",
                       "enabledModels": ["openai/*", "anthropic/*"]},
                      {"defaultProvider": "github-copilot", "defaultModel": "work-model",
                       "enabledModels": ["github-copilot/*"]}, {}):
            with self.subTest(local=local):
                self.put(self.settings, local)
                result = self.run_sync("apply")
                self.assertEqual(result.returncode, 0, result.stderr)
                live = json.loads(self.settings.read_text())
                keys = {"defaultProvider", "defaultModel", "enabledModels"}
                self.assertEqual({k: live[k] for k in keys if k in live}, local)
                self.assertEqual(self.run_sync("check").returncode, 0)

    def test_provider_defaults_cannot_be_managed_by_shared_settings_or_overlay(self):
        for source in ("settings.json", "settings.windows.json"):
            for key in ("defaultProvider", "defaultModel", "enabledModels"):
                with self.subTest(source=source, key=key):
                    self.put(self.source / source, {key: ["openai/*"] if key == "enabledModels" else "openai"})
                    result = self.run_sync("apply")
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertFalse(self.home.exists())
                    self.put(self.source / source, {})

    def test_invalid_or_sensitive_inputs_fail_before_any_write(self):
        for value in ([1], {"nested": {"apiKey": "do-not-print"}}, {"trustedPaths": []}):
            with self.subTest(value=value):
                self.put(self.source / "subagents.json", value)
                result = self.run_sync("apply")
                self.assertEqual(result.returncode, 2)
                self.assertFalse(self.home.exists())
                self.assertNotIn("do-not-print", result.stdout + result.stderr)

    def test_symlink_destination_cannot_overwrite_source(self):
        self.agent.mkdir(parents=True)
        target = self.source / "settings.json"
        original = target.read_bytes()
        try:
            self.settings.symlink_to(target)
        except OSError:
            self.skipTest("Symlink creation is unavailable on this host")
        result = self.run_sync("apply")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(target.read_bytes(), original)
        self.assertFalse((self.agent / "agent-kit-backups").exists())

    def test_mcp_preserves_local_servers_and_overlays_owned_command(self):
        self.put(self.source / "mcp.json", {"mcpServers": {
            "browser": {"command": "npx", "args": ["browser@1"]}}})
        self.put(self.source / "mcp.windows.json", {"mcpServers": {
            "browser": {"command": "npx.cmd"}}})
        local_server = {"command": "local", "env": {"API_KEY": "private-local-key"}}
        self.put(self.agent / "mcp.json", {"localPreference": 7, "mcpServers": {
            "private": local_server, "browser": {"command": "old"}}})
        result = self.run_sync("apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        live = json.loads((self.agent / "mcp.json").read_text())
        self.assertEqual(live, {"localPreference": 7, "mcpServers": {
            "private": local_server, "browser": {"command": "npx.cmd", "args": ["browser@1"]}}})
        self.assertEqual(self.run_sync("check").returncode, 0)
        for backup in (self.agent / "agent-kit-backups").glob("*.json"):
            self.assertNotIn("private-local-key", backup.read_text())
        self.assertNotIn("private-local-key", result.stdout + result.stderr)
        result = self.run_sync("apply", "posix")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.agent / "mcp.json").read_text())["mcpServers"]["browser"]["command"], "npx")

    def test_nested_settings_and_lens_preserve_machine_values_without_snapshotting_them(self):
        self.put(self.source / "web-search.json", {"fetch": {"mode": "readable"},
                                                   "pdf": {"enabled": True}})
        self.put(self.agent / "web-search.json", {
            "fetch": {"mode": "raw", "timeout": 3000, "apiKey": "private"},
            "pdf": {"enabled": False, "maxSizeMB": 10}})
        self.put(self.source / "lens.json", {"lsp": {"enabled": True}, "serverOverrides": {
            "typescript": {"command": ["typescript-language-server", "--stdio"], "timeout": 15}}})
        self.put(self.source / "lens.windows.json", {"serverOverrides": {
            "typescript": {"command": ["typescript-language-server.cmd", "--stdio"]}}})
        self.put(self.home / ".pi-lens/config.json", {"lsp": {"enabled": False, "timeout": 30}})
        result = self.run_sync("apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.agent / "web-search.json").read_text()), {
            "fetch": {"mode": "readable", "timeout": 3000, "apiKey": "private"},
            "pdf": {"enabled": True, "maxSizeMB": 10}})
        self.assertEqual(json.loads((self.home / ".pi-lens/config.json").read_text()), {
            "lsp": {"enabled": True, "timeout": 30}, "serverOverrides": {
                "typescript": {"command": ["typescript-language-server.cmd", "--stdio"], "timeout": 15}}})
        for backup in (self.agent / "agent-kit-backups").glob("*.json"):
            self.assertNotIn("private", backup.read_text())
            self.assertNotIn("timeout", backup.read_text())
            self.assertNotIn("maxSizeMB", backup.read_text())
        self.assertEqual(self.run_sync("check").returncode, 0)
        self.assertEqual(self.run_sync("apply", "posix").returncode, 0)
        self.assertEqual(json.loads((self.home / ".pi-lens/config.json").read_text())[
            "serverOverrides"]["typescript"]["command"], ["typescript-language-server", "--stdio"])


if __name__ == "__main__":
    unittest.main()
