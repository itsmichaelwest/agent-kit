from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "lib" / "compile-agents.py"


class CompileAgentsTests(unittest.TestCase):
    def run_compiler(self, repo: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--repo-root", str(repo)],
            text=True,
            capture_output=True,
            check=False,
        )

    def write_config(self, templates: Path) -> None:
        templates.joinpath("config.toml").write_text(
            textwrap.dedent(
                """\
                [providers.claude]
                fast = "haiku"
                balanced = "sonnet"
                strong = "opus"

                [providers.codex]
                fast = "gpt-5.6-luna"
                balanced = "gpt-5.6-terra"
                strong = "gpt-5.6-sol"
                """
            ),
            encoding="utf-8",
        )

    def test_compile_leaves_model_and_effort_to_host_without_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            templates.joinpath("sample.md").write_text(
                '---\nname: "sample"\ndescription: "Sample agent."\n'
                'claude:\n  color: "blue"\n---\n\nSample body.\n'
            )

            result = self.run_compiler(repo)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            markdown = repo.joinpath("agents/sample.md").read_text()
            codex = tomllib.loads(repo.joinpath(".codex/agents/sample.toml").read_text())
            self.assertNotIn("model:", markdown)
            self.assertNotIn("effort:", markdown)
            self.assertIn('color: "blue"', markdown)
            self.assertNotIn("model", codex)
            self.assertNotIn("model_reasoning_effort", codex)
            self.assertEqual(codex["developer_instructions"].strip(), "Sample body.")

    def test_child_can_restore_host_model_and_effort_without_losing_role(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            self.write_config(templates)
            templates.joinpath("parent.md").write_text(
                '---\nname: "parent"\ndescription: "Parent agent."\n'
                'model_class: "strong"\nclaude:\n  effort: "high"\n  color: "blue"\n'
                'codex:\n  model_reasoning_effort: "high"\n---\n\nShared instructions.\n'
            )
            templates.joinpath("child.md").write_text(
                '---\nname: "child"\ndescription: "Child agent."\nextends: "parent"\n'
                'model_class: "inherit"\nclaude:\n  effort: "inherit"\n'
                'codex:\n  model_reasoning_effort: "inherit"\n---\n'
            )

            result = self.run_compiler(repo)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            markdown = repo.joinpath("agents/child.md").read_text()
            codex = tomllib.loads(repo.joinpath(".codex/agents/child.toml").read_text())
            self.assertNotIn("model:", markdown)
            self.assertNotIn("effort:", markdown)
            self.assertIn('color: "blue"', markdown)
            self.assertNotIn("model", codex)
            self.assertNotIn("model_reasoning_effort", codex)
            self.assertEqual(codex["developer_instructions"].strip(), "Shared instructions.")
            parent = tomllib.loads(repo.joinpath(".codex/agents/parent.toml").read_text())
            self.assertEqual(parent["model"], "gpt-5.6-sol")
            self.assertEqual(parent["model_reasoning_effort"], "high")

    def test_explicit_model_class_still_requires_a_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            templates.joinpath("sample.md").write_text(
                '---\nname: "sample"\ndescription: "Sample agent."\n'
                'model_class: "unconfigured"\n---\n\nSample body.\n'
            )

            result = self.run_compiler(repo)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing model mapping for claude.unconfigured", result.stderr)

    def test_compile_preserves_repo_local_copilot_agent_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            agents = repo / "agents"
            codex_agents = repo / ".codex" / "agents"
            templates.mkdir()
            agents.mkdir()
            codex_agents.mkdir(parents=True)

            templates.joinpath("config.toml").write_text(
                textwrap.dedent(
                    """\
                    [providers.claude]
                    fast = "haiku"

                    [providers.codex]
                    fast = "gpt-5.4-mini"
                    """
                ),
                encoding="utf-8",
            )
            templates.joinpath("sample.md").write_text(
                textwrap.dedent(
                    """\
                    ---
                    name: "sample"
                    description: "Sample agent."
                    model_class: "fast"
                    ---

                    # Role

                    Sample body with a Windows path: C:\\tmp\\capture.png
                    """
                ),
                encoding="utf-8",
            )
            agents.joinpath("sample.agent.md").write_text("stale alias", encoding="utf-8")

            result = self.run_compiler(repo)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(agents.joinpath("sample.md").exists())
            self.assertEqual(agents.joinpath("sample.agent.md").read_text(encoding="utf-8"), "stale alias")
            tomllib.loads(codex_agents.joinpath("sample.toml").read_text(encoding="utf-8"))

    def test_compile_resolves_inherited_body_and_provider_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            self.write_config(templates)
            templates.joinpath("developer.md").write_text(
                textwrap.dedent(
                    """\
                    ---
                    name: "developer"
                    description: "General implementation."
                    model_class: "strong"
                    claude:
                      color: "orange"
                    codex:
                      model_reasoning_effort: "high"
                    ---

                    Shared developer contract.
                    """
                ),
                encoding="utf-8",
            )
            templates.joinpath("developer-lite.md").write_text(
                textwrap.dedent(
                    """\
                    ---
                    name: "developer-lite"
                    description: "Small bounded implementation."
                    model_class: "balanced"
                    extends: "developer"
                    claude:
                      color: "yellow"
                    codex:
                      model_reasoning_effort: "medium"
                    ---
                    """
                ),
                encoding="utf-8",
            )

            result = self.run_compiler(repo)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            markdown = repo.joinpath("agents/developer-lite.md").read_text(encoding="utf-8")
            codex = tomllib.loads(
                repo.joinpath(".codex/agents/developer-lite.toml").read_text(
                    encoding="utf-8"
                )
            )
            self.assertIn("Shared developer contract.", markdown)
            self.assertIn('color: "yellow"', markdown)
            self.assertEqual(codex["model"], "gpt-5.6-terra")
            self.assertEqual(codex["model_reasoning_effort"], "medium")
            self.assertIn("Shared developer contract.", codex["developer_instructions"])

    def test_compile_rejects_unknown_provider_field(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            self.write_config(templates)
            templates.joinpath("sample.md").write_text(
                textwrap.dedent(
                    """\
                    ---
                    name: "sample"
                    description: "Sample agent."
                    model_class: "fast"
                    codex:
                      imaginary_permission: "allow"
                    ---

                    Sample body.
                    """
                ),
                encoding="utf-8",
            )

            result = self.run_compiler(repo)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unsupported codex field", result.stderr)

    def test_compile_rejects_inheritance_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            templates = repo / "agent-templates"
            templates.mkdir()
            self.write_config(templates)
            for name, parent in (("first", "second"), ("second", "first")):
                templates.joinpath(f"{name}.md").write_text(
                    textwrap.dedent(
                        f"""\
                        ---
                        name: "{name}"
                        description: "{name} agent."
                        model_class: "fast"
                        extends: "{parent}"
                        ---
                        """
                    ),
                    encoding="utf-8",
                )

            result = self.run_compiler(repo)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Inheritance cycle", result.stderr)


if __name__ == "__main__":
    unittest.main()
