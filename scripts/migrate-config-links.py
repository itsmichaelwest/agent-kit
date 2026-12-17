#!/usr/bin/env python3
"""Retire known config links from the previous Agent Kit layout."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import stat
import tempfile


# Links that used to be created by Agent Kit. Keep a local copy when the
# harness will continue reading configuration at the same path.
OLD_LINKS = (
    (".claude/settings.json", ".claude/settings.json", False),
    (".codex/config.toml", ".codex/config.toml", True),
    (".copilot/settings.json", ".copilot/settings.json", True),
    (".copilot/mcp-config.json", "mcp/mcp-config.json", True),
    (".codex/prompts", "prompts", False),
    (".copilot/prompts", "prompts", False),
    (".copilot/instructions.md", "AGENTS.md", False),
    (".copilot/agents", "agents", False),
)


def is_link(path: Path) -> bool:
    try:
        path.readlink()  # Includes Windows junctions.
    except OSError:
        return False
    return True


def points_to(target: Path, source: Path) -> bool:
    return is_link(target) and target.resolve() == source.resolve()


def remove(path: Path, apply: bool) -> None:
    if apply:
        if stat.S_ISDIR(path.lstat().st_mode):
            path.rmdir()  # Windows directory junction
        else:
            path.unlink()
    print(f"[{'REMOVED' if apply else 'REMOVE'}] {path}")


def retire_link(target: Path, source: Path, keep_copy: bool, apply: bool) -> None:
    old_link = points_to(target, source)
    # Clean up any links left by the earlier version of this upgrade script.
    backup = target.with_name(f"{target.name}.agent-kit-before-upgrade")
    old_backup = points_to(backup, source)
    restore_copy = keep_copy and old_backup and not (target.exists() or target.is_symlink())
    if keep_copy and (old_link or restore_copy):
        if not source.is_file():
            raise FileNotFoundError(f"Recover the settings for {target} before detaching its link.")
        if apply:
            staged = None
            try:
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                    staged = Path(stream.name)
                    with source.open("rb") as original:
                        shutil.copyfileobj(original, stream)
                staged.replace(target)
            finally:
                if staged is not None:
                    staged.unlink(missing_ok=True)
        print(f"[{'LOCAL' if apply else 'MAKE LOCAL'}] {target}")
    elif old_link:
        remove(target, apply)

    if old_backup:
        remove(backup, apply)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="remove retired links and convert linked settings to local files")
    args = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    user_dir = Path.home()
    ok = True
    for target, source, keep_copy in OLD_LINKS:
        try:
            retire_link(user_dir / target, repo / source, keep_copy, args.apply)
        except (OSError, RuntimeError) as exc:
            print(f"[REVIEW] {user_dir / target}: {exc}")
            ok = False
    try:
        for name in ("agent-kit-config-baseline.json", "agent-kit-config-sync.lock"):
            path = user_dir / ".codex" / name
            if path.is_file() and not path.is_symlink():
                remove(path, args.apply)

        agent_dir = user_dir / ".copilot/agents"
        if not is_link(agent_dir):
            for alias in agent_dir.glob("*.agent.md"):
                agent = repo / "agents" / (alias.name.removesuffix(".agent.md") + ".md")
                if (agent.name.endswith(".agent.md") or not agent.is_file()) and points_to(alias, agent):
                    remove(alias, args.apply)

        for target_path, source_path in (
            (".claude/settings.json", "config/claude/settings.json"),
            (".codex/hooks.json", "config/codex/hooks.json"),
        ):
            target, source = user_dir / target_path, repo / source_path
            if target.is_file() and not target.is_symlink():
                if target.read_bytes() == source.read_bytes():
                    remove(target, args.apply)
                else:
                    print(f"[REVIEW] {target} contains local edits. Resolve it before linking the shared file.")
                    ok = False

        old_hook_backup = user_dir / ".codex/hooks.json.agent-kit-before-upgrade"
        if points_to(old_hook_backup, repo / "config/codex/hooks.json"):
            remove(old_hook_backup, args.apply)
    except (OSError, RuntimeError) as exc:
        print(f"[ERROR] {exc}")
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
