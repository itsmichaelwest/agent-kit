# Evaluate Pi against official clients

Prepared on 2026-10-10. The candidate is now installed in the global Pi setup
at the user's request. OpenCode, Codex, and Claude Code configuration is
unchanged. The trial has since been promoted to the managed
[Pi baseline](../pi.md), which owns current setup and sync instructions. The
initial checks below remain trial evidence rather than the current feature inventory.

## Run the candidate

From the repository you want Pi to work in:

```powershell
pi
```

Pi uses `~/.pi/agent/settings.json`. GitHub Copilot was subsequently logged out
at the user's request because that subscription belongs to a work account.
The default is now `openai/gpt-6.1-sol`, and model cycling is restricted
to `openai/*`. The user has signed in through OpenAI's Sign in with ChatGPT
option. Pi confirms subscription authentication, and a live request returned
`OPENAI_CONNECTION_OK`. The superseded `openai-codex` login was removed;
neither that legacy provider nor GitHub Copilot has configured authentication. Claude
authentication has not been configured in this setup. The previous settings were
backed up beside the live settings before applying the candidate preferences;
those historical settings should not be restored as the personal configuration.

| Component | Trial selection |
| --- | --- |
| Pi | `@earendil-works/pi-coding-agent@1.1.0` |
| Delegation | `pi-subagents@0.77.0` |
| Research | `pi-web-access@0.38.0` |
| Windows tools | Native PowerShell plus read, edit, write, grep, find, ls |
| Child roles | Read-only scout and reviewer, inheriting the parent model |
| Delegation defaults | Two concurrent children, depth one, four launches per run, twelve per session |
| Search | Exa only; no browser cookies; direct HTTP extraction |
| Skills | Existing `~/.agents/skills` discovery |

The global Pi host is pinned to 1.1.0. Extension packages were installed through
`pi install` with the exact versions above; global settings contain their npm
package specifications. The earlier isolated trial remains under
`$env:LOCALAPPDATA\agent-kit-trials\pi` as scratch verification material and is
not needed to run global Pi.
Built-in subagent roles are disabled for the trial; the two local role files
allow only read, grep, find, and ls. Begin with foreground delegation: Windows
descendant-process cancellation remains unverified.

## Evidence collected

- The launcher reports Pi 1.1.0.
- Both extension entrypoints load through Pi's resource loader without errors.
- Pi's actual PowerShell tool executes a harmless command, returns the expected
  working directory, and reports exit code zero.
- The web extension executes an Exa search for Pi PowerShell documentation and
  returns two source links. Its fetch tool retrieves the official Windows page.
- After personal Codex sign-in, a live Pi request returned the expected
  `PI_CODEX_SHELL_OK` output for a requested PowerShell command.
- A live foreground scout request returned the correct three supported clients
  and `README.md:4`. These print-mode checks did not retain tool-event traces;
  capture JSON events in the comparison to audit tool calls and child routing.
- No comparative benchmark, build, or rendered application check has been performed.

Extension tests used a bound Pi SDK session without calling the model. They
verify tool execution, not model tool selection or interactive terminal behavior.
The later authenticated smoke requests used the CLI in print mode. Quote a
comma-separated `--tools` argument in PowerShell; an unquoted list passed via
the PowerShell npm shim caused the first multi-tool check to lack its intended
tools. The quoted retry returned the expected scout result.
The original installed versions were Pi 0.79.3, OpenCode 1.18.9, Claude Code
2.1.261, and Codex CLI 0.160.0. Recheck versions when running the comparison.

## Compare completed work

Use one frozen repository snapshot and identical task wording in separate
scratch copies. Keep acceptance checks fixed before running a client. Record
exact model IDs, reasoning settings, configuration, auth route, and client
versions; do not infer identical behavior from similar model names.

1. Run a read-only repository investigation with known answers and exact file
   references. Check factual accuracy and unnecessary exploration.
2. Run a bounded configuration change against existing validation. Check the
   diff, preservation of unrelated files, correctness, and human corrections.
3. Run a representative Hearth task on Windows, including its actual packaged
   runtime path. Evaluate SwiftUI work separately on a Mac.

For each task record pass/fail against acceptance checks, human interventions,
elapsed runtime, tool failures, reported usage, and before/after subscription
allowance where visible. Token counts and displayed dollar estimates are not
directly comparable across providers or subscription billing routes.

Use the same supported OpenAI model for Pi, OpenCode, and official Codex when
available. Compare official Claude Code and Pi/OpenCode Claude separately under
an approved billing route. Also run each client's preferred setup as a separate
comparison of the complete setup. Repeat representative tasks before declaring
a winner; a single successful request is only a connectivity check.

## Original promotion criteria

After real tasks pass, move portable package pins, preferences, agent roles,
and prompts into agent-kit. Adapt its existing per-key configuration ownership
and platform overlays rather than linking an entire stateful profile. Windows
PowerShell tool selection needs a platform-specific overlay.

Keep credentials, trust decisions, sessions, caches, installed dependencies,
and absolute machine paths local. Add setup/sync support only once the chosen
profile proves useful. Do not sync the trial directory wholesale.

See [extension evidence](2026-10-10-pi-extensions.md) and
[subscription evidence](2026-10-10-coding-agent-subscriptions.md) for sources,
alternatives, billing distinctions, and outstanding entitlement checks.
