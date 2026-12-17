import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "scripts" / "ai-agent-links.json"


class CodexSkillLinkingTests(unittest.TestCase):
    def test_codex_uses_the_documented_user_skills_root(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

        shared_skills = [target for target in manifest["targets"] if target["path"] == "~/.agents/skills"]
        self.assertEqual(len(shared_skills), 1)
        self.assertEqual(shared_skills[0]["source"], "skills")
        self.assertTrue({"codex", "pi"}.issubset(shared_skills[0]["harnesses"]))
        self.assertNotIn(
            "~/.codex/skills",
            {target["path"] for target in manifest["targets"]},
        )

if __name__ == "__main__":
    unittest.main()
