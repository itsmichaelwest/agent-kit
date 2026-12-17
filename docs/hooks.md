# Global hooks

Global hooks are limited to deterministic safety policy. Formatting, tests,
generated-file checks, UI review, and completion checks belong in the project
that owns those contracts.

## Shared safety hook

`hooks/agent_safety.py` is linked to `~/.agents/hooks/agent_safety.py` and used
by both Claude Code and Codex.

It runs synchronously for shell `PreToolUse` and `PostToolUse` events:

- Before execution, it denies high-confidence destructive operations such as a
  broad forced recursive deletion, `git reset --hard`, forced recursive
  `git clean`, force-push without lease, forced branch deletion, filesystem
  formatting, or a raw disk write.
- Before execution, it denies commands that print a sensitive environment
  variable, dump the full environment, contain a likely literal credential, or
  read a likely credential file into tool output.
- After execution, it detects common live-token formats, private-key blocks,
  and explicit credential assignments. Claude receives a shape-preserving
  redacted result. Codex withholds the result because its current hook surface
  cannot replace arbitrary tool output.
- Normal operations produce no hook output.

This is defense in depth, not a security boundary. It does not cover hosted
tools that bypass local tool hooks, arbitrary assistant prose, encrypted or
unknown credential formats, or side effects that occur before `PostToolUse`.
Repository secret scanning still belongs in pre-commit and CI.

## Configuration

Run `./scripts/setup.sh link-ai-agents` or `.\scripts\setup.ps1 link-ai-agents`
to make the shared script available before enabling it.

- Claude Code reads the hook from the linked user settings file at
  `~/.claude/settings.json`. Agent Kit stores the registration in
  [`config/claude/settings.json`](../config/claude/settings.json).
  Keep a single registration for each event in a given project to avoid duplicate
  execution. [Claude Code hooks](https://code.claude.com/docs/en/hooks)
- Codex reads the shared definition through `~/.codex/hooks.json`, which
  setup links to [`config/codex/hooks.json`](../config/codex/hooks.json).
  Review the hook in `/hooks`.
  [Codex hooks](https://developers.openai.com/codex/hooks)

For Codex on Windows with PowerShell, `commandWindows` uses `$env:USERPROFILE`
to locate the shared hook.
The CMD syntax `%USERPROFILE%` stays literal in PowerShell, so Python cannot
find the script and the PowerShell process exits with code 1.

The hook is deliberately fail-closed: both configs invoke it by absolute path,
and a `PreToolUse` hook that exits non-zero denies the call. If
`~/.agents/hooks/agent_safety.py` is missing, the interpreter exits non-zero
before reading the payload, so every shell call in every session is blocked
until the link is restored. Adding a hook to either config without running
`setup.sh link` / `setup.ps1 link` therefore takes the shell offline rather than
degrading quietly.

`setup.sh doctor` / `setup.ps1 doctor` checks the shared script link. Run
it after changing `scripts/ai-agent-links.json`; see [Linking](linking.md).

Run the local checks with:

```bash
python3 -m unittest discover -s tests -p 'test_agent_safety_hook.py'
python3 -m unittest discover -s tests -p 'test_doctor_links.py'
```
