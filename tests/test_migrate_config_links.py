import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_doctor_links import make_link


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/migrate-config-links.py"


class MigrateConfigLinksTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name) / "repo"
        self.home = Path(temporary.name) / "home"
        self.home.mkdir()
        self.script = self.repo / "scripts" / SCRIPT.name
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(SCRIPT, self.script)

    def run_migration(self, *args):
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        return subprocess.run([sys.executable, str(self.script), *args], env=env,
                              capture_output=True, text=True)

    def test_preview_and_repeated_apply_preserve_local_config(self):
        for relative in ("mcp/mcp-config.json", ".copilot/settings.json"):
            source = self.repo / relative
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(b'{"example": true}\r\n')
            make_link(source, self.home / ".copilot" / source.name)

        local_config = self.home / ".codex/config.toml"
        local_config.parent.mkdir()
        local_config.write_bytes(b"# local settings\n")
        foreign = self.home / "foreign"
        foreign.mkdir()
        make_link(foreign, self.home / ".codex/prompts")
        agents = self.repo / "agents"
        agents.mkdir()
        (agents / "reviewer.md").touch()
        legacy_agents = self.home / ".copilot/agents"
        make_link(agents, legacy_agents)

        result = self.run_migration()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("settings.json", "mcp-config.json"):
            self.assertTrue((self.home / ".copilot" / name).is_symlink())

        for _ in range(2):
            result = self.run_migration("--apply")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for name in ("settings.json", "mcp-config.json"):
                target = self.home / ".copilot" / name
                self.assertFalse(target.is_symlink())
                self.assertEqual(target.read_bytes(), b'{"example": true}\r\n')
            self.assertEqual(local_config.read_bytes(), b"# local settings\n")
            self.assertEqual((self.home / ".codex/prompts").resolve(), foreign)
            self.assertFalse(legacy_agents.exists() or legacy_agents.is_symlink())
            self.assertTrue((agents / "reviewer.md").is_file())

    def test_missing_legacy_source_requires_recovery(self):
        source = self.repo / ".codex/config.toml"
        source.parent.mkdir()
        source.touch()
        target = self.home / ".codex/config.toml"
        make_link(source, target)
        source.unlink()

        result = self.run_migration("--apply")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertTrue(target.is_symlink())
        self.assertIn("Recover the settings", result.stdout)
