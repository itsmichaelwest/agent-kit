import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "scripts" / "ai-agent-links.json"


class CodexSkillLinkingTests(unittest.TestCase):
    def test_codex_uses_the_documented_user_skills_root(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

        self.assertIn(
            {"source": "skills", "path": "~/.agents/skills", "harnesses": ["codex"]},
            manifest["targets"],
        )
        self.assertNotIn(
            "~/.codex/skills",
            {target["path"] for target in manifest["targets"]},
        )

if __name__ == "__main__":
    unittest.main()
