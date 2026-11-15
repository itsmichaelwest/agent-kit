# Agents

Agents define isolated runtime roles; skills hold reusable knowledge and workflows.
The main session owns scope, user communication, integration, and final evidence.
Delegate when a role supplies a useful context, permission, model, or independent
output boundary.

## Sources and discovery

Edit [`agent-templates/*.md`](../agent-templates/). Roles inherit the host-selected
model and effort by default; the compiler emits no overrides. Optional named
model classes resolve through [`agent-templates/config.toml`](../agent-templates/config.toml).
Do not edit generated outputs.

| Surface | User scope | Workspace scope | Generated source |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/agents/*.md` | `.claude/agents/*.md` | `agents/*.md` |
| Codex app / CLI | `~/.codex/agents/*.toml` | `.codex/agents/*.toml` | `.codex/agents/*.toml` |
| Copilot CLI / VS Code Copilot | `~/.copilot/agents/*.agent.md` | `.github/agents/*.agent.md` | `agents/*.md`, linked with the Copilot suffix |

Copilot filename aliases exist only under `~/.copilot/agents`. Compilation removes
repo-local `agents/*.agent.md` aliases to prevent duplicate discovery.
`project-agents <path>` links Claude project agents. Use it only when project
scope is needed; adding the same roles under `.github/agents` also exposes
workspace-scoped Copilot copies alongside user-scoped copies.

## Template schema

Each Markdown template has frontmatter followed by the instruction body:

```markdown
---
name: "developer"
description: "Implement bounded code changes."
claude:
  color: "orange"
---

Implement the requested behavior and validate it through the project harness.
```

Required fields are `name` and `description`. Names match the filename and
contain lowercase words separated by hyphens. Optional top-level fields are
`model_class`, `extends`, `claude`, and `codex`; unknown fields are rejected.

Provider controls do not have assumed parity. Add controls only to the block
that supports them:

| Provider | Supported optional fields |
| --- | --- |
| Claude | `background`, `color`, `disallowedTools`, `effort`, `initialPrompt`, `isolation`, `maxTurns`, `mcpServers`, `memory`, `permissionMode`, `skills`, `tools` |
| Codex | `description`, `model_reasoning_effort`, `web_search`, `personality`, `sandbox_mode` |

Claude tool, skill, and MCP fields are string lists; `mcpServers` accepts named
server references rather than inline definitions. `background` is Boolean and
`maxTurns` is a positive integer. Effort values are `low`, `medium`, `high`,
`xhigh`, and `max`; isolation is `worktree`; memory scope is `user`, `project`,
or `local`. See the [compiler](../scripts/lib/compile-agents.py) for validated
colors and permission modes.

Codex `description` defaults to the template description. Supported reasoning
efforts are `low`, `medium`, `high`, and `xhigh`; sandbox modes are `read-only`,
`workspace-write`, and `danger-full-access`. These are the compiler's supported
values, not a guarantee that every host or model supports the same controls.
Current Codex subagents inherit parent permissions: a role file's `sandbox_mode`
does not create a separate sandbox. Set permissions on the parent session and
retain explicit read-only instructions for inspection roles.

## Model and effort routing

Keep model and effort unset unless the user requests a particular choice or
representative tasks support an override. A role name describes responsibility,
not a model tier. `developer-lite` bounds the work; it does not guarantee a cheaper
model. Inheritance can still select an expensive session model, so compare actual
quality, latency and cost before claiming an improvement.

Host resolution differs. These rules were checked on 2026-11-15:

- [Claude Code](https://code.claude.com/docs/en/sub-agents#choose-a-model) resolves
  an omitted model through invocation settings, environment configuration and the
  parent conversation. With the same model, omitted effort follows the session;
  selecting another model can change that behavior.
- [Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents) resolves
  omitted model and effort through spawn arguments, `[agents]` defaults and the
  parent. An explicit model selection can use that model's default effort.
  Model or effort fields in a custom agent file take precedence over the resolved
  settings, which is why shipped roles leave them unset.
- [Copilot](https://docs.github.com/en/copilot/reference/custom-agents-configuration)
  uses its default model when the model field is absent. The shared Markdown
  outputs therefore omit model overrides for both Claude and Copilot.

For a measured persistent override, add the same class name under
`[providers.claude]` and `[providers.codex]` in `agent-templates/config.toml`,
using model names accepted by the actual hosts. Set `model_class` to that name in
only the affected template. Existing `fast`, `balanced` and `strong` mappings
remain supported when explicitly configured; none is required or shipped by
default. Explicit classes with missing mappings fail compilation rather than
silently selecting another model. With no explicit classes, the config file is
optional.

Set provider effort independently only when needed. Check that the chosen model
supports it. Prefer an available per-invocation control for a one-off choice;
verify the model and effort the host actually used. The compiler validates file
structure, not account access, host precedence or model performance.

## Template inheritance

Use `extends` when agents share instructions and differ in task scope or provider
metadata:

```markdown
---
name: "developer-lite"
description: "Implement small local changes."
extends: "developer"
claude:
  color: "yellow"
---
```

Provider blocks merge recursively; child values take precedence. This is template
inheritance, separate from host session inheritance. To clear an explicit parent
override, set `model_class: "inherit"`, `claude.effort: "inherit"`, or
`codex.model_reasoning_effort: "inherit"` as needed in the child. These compiler
values omit the corresponding generated fields; they do not force a host to
ignore its own invocation or environment defaults. An empty child
body inherits its parent's instructions; a non-empty body replaces them. The
compiler rejects missing parents, inheritance cycles, duplicate names, filename
mismatches, missing resolved instruction bodies, and unsupported fields.

## Compile and link

Create or edit a template, compile, and review the generated diffs in `agents/`
and `.codex/agents/`. Re-link to refresh runtime discovery:

```bash
./scripts/setup.sh compile-agents
./scripts/setup.sh link-ai-agents
```

PowerShell equivalents are `.\scripts\setup.ps1 compile-agents` and
`.\scripts\setup.ps1 link-ai-agents`. `link`, `link-ai-agents`, and `install`
compile before linking. Compilation removes generated files whose template no
longer exists.

Setup also reconciles generated Codex registrations and portable settings in
the real machine-local `~/.codex/config.toml`, preserving local path overrides
and unrelated settings. Use `capture-codex-config` to import portable live edits
into [`config/codex/global.toml`](../config/codex/global.toml); see
[Codex config sync](codex-config-sync.md) for ownership and cleanup rules.

## Host references

- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
- [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [Copilot CLI custom agents](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli)
- [VS Code custom agents](https://code.visualstudio.com/docs/agent-customization/custom-agents)
