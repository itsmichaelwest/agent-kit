# Linking

Setup compiles agents and links shared assets into each harness's discovery
paths. Re-run `link` after pulling repository updates or changing
[scripts/ai-agent-links.json](../scripts/ai-agent-links.json). Setup creates
missing harness links, leaves existing correct links in place, and reports
occupied targets for manual resolution.

## Commands

```bash
./scripts/setup.sh link                 # dotfiles and agent assets
./scripts/setup.sh link-dotfiles        # shell/editor dotfiles
./scripts/setup.sh link-ai-agents       # AI tools only
./scripts/setup.sh status
./scripts/setup.sh doctor
```

On Windows, use `.\scripts\setup.ps1` with the same actions. `install` also
creates the selected links. Run setup on the machine you intend to configure.

Setup links assets for each installed harness. It checks CLI executables and
desktop installs in standard OS locations, including the GitHub Copilot app.
An existing harness config directory alone does not qualify. Run
`link-ai-agents` after installing a harness or adding its CLI to `PATH`.
Status and doctor check the same set of harnesses.

## Global AI links

The manifest owns static sources and targets. This table summarizes discovery
paths; [Agents](agents.md) covers generated agent filenames and project scope.

| Asset | Claude Code | Codex | Copilot CLI |
| --- | --- | --- | --- |
| `AGENTS.md` | `~/.claude/CLAUDE.md` | `~/.codex/AGENTS.md` | `~/.copilot/copilot-instructions.md` |
| `prompts/` | `~/.claude/commands` | — | — |
| `skills/` | `~/.claude/skills` | `~/.agents/skills` | `~/.copilot/skills` |
| `docs/` | `~/.claude/docs` | `~/.codex/docs` | `~/.copilot/docs` |

Claude agents link to `~/.claude/agents`; generated Codex agents link to
`~/.codex/agents`. Copilot discovers per-file `*.agent.md` aliases in `~/.copilot/agents`.

Agent Kit owns the linked skills directories and the linked Claude and Codex
agent directories. Add shared content to the repository so that pulling updates
also exposes new skills and generated agents on each configured machine. Re-run
`link-ai-agents` to register newly added Copilot agent aliases.

The `docs/` links keep references in the shared instructions accessible.
The linker publishes the shared safety script in `~/.agents/hooks`. See
[Hooks](hooks.md) to configure the harness that runs it.

Pi links instructions, docs, prompts, and individual roles into
`~/.pi/agent` and discovers shared skills through `~/.agents/skills`. See
[Set up Pi](pi.md) to apply the optional Pi preferences.

## Manage user settings on each machine

| Harness | Native user configuration | Reference |
| --- | --- | --- |
| Claude Code | `~/.claude/settings.json` | [Claude Code settings](https://code.claude.com/docs/en/settings) |
| Codex | `~/.codex/config.toml` by default | [Codex configuration](https://developers.openai.com/codex/config-basic) |
| Copilot CLI | `$COPILOT_HOME/settings.json` (defaults to `~/.copilot/settings.json`). `config.json` stores CLI-managed state. | [Copilot CLI configuration directory](https://docs.github.com/copilot/reference/copilot-cli-reference/cli-config-dir-reference) |
| GitHub Copilot desktop app | **Settings** for app and repository preferences. Repositories can carry `.github/github-app.yml`. | [GitHub Copilot app customization](https://docs.github.com/copilot/how-tos/github-copilot-app/customize-github-copilot-app) |

For Claude Code and the Claude desktop app, setup links
[`config/claude/settings.json`](../config/claude/settings.json) into the
default user settings path. Follow the steps below if that path is already
occupied. Edits to the linked user file affect the Agent Kit checkout. See [Plugins](plugins.md) for each harness's plugin manager.

### Native sharing and import

- **Claude Code** layers user settings, project settings, and local project
  overrides. Claude can sync skills and plugins from claude.ai as a separate
  account feature. Shared user settings live in `config/claude/settings.json`
  and Claude reads project overrides at their native scopes. [Claude Code settings](https://code.claude.com/docs/en/settings) · [Claude Code changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
- **Codex** layers user and trusted project configuration. Current upstream
  Codex has a one-time import flow for other agents' configuration. Its plugin
  writer also follows user config symlinks. Keep your own user TOML on each
  machine. [Codex configuration](https://developers.openai.com/codex/config-basic) · [Upstream import implementation](https://github.com/openai/codex/tree/main/codex-rs/external-agent-migration) · [Upstream plugin config writer](https://github.com/openai/codex/blob/main/codex-rs/config/src/plugin_edit.rs)
- **Copilot CLI** layers user defaults and supported repository overrides from
  `.github/copilot/settings.json` and `.github/copilot/settings.local.json`.
  GitHub documents that `/settings` follows symlinks when writing. GitHub
  account sync covers sessions. Keep CLI preferences in your local config
  directory. [CLI configuration reference](https://docs.github.com/copilot/reference/copilot-cli-reference/cli-config-dir-reference) · [GitHub session sync documentation](https://github.com/github/docs/blob/main/data/reusables/copilot/copilot-cli/synced-sessions-view-only.md)

### Update a machine from the previous link layout

Run the following commands from the same Agent Kit checkout you previously
linked, after pulling the update. Close the harnesses before applying the
changes. The migration script runs only when invoked directly.

The upgrade removes retired Agent Kit links, including an old Copilot agents
directory link and stale aliases that point to this checkout. It also removes
the Codex sync baseline and lock file. It converts the kit's linked Copilot MCP
settings and older Codex or Copilot user settings to regular files.
The upgrade keeps the Codex hook definition linked and clears identical
copies from earlier installs. Setup creates any missing Claude settings
or Codex hook links for installed harnesses.

macOS/Linux:

```bash
python3 scripts/migrate-config-links.py --apply &&
  ./scripts/setup.sh link-ai-agents &&
  ./scripts/setup.sh doctor --strict
```

Windows:

```powershell
py -3 .\scripts\migrate-config-links.py --apply
if ($LASTEXITCODE -ne 0) { throw "Resolve the upgrade errors before linking" }
.\scripts\setup.ps1 link-ai-agents
if ($LASTEXITCODE -ne 0) { throw "Agent Kit setup failed" }
.\scripts\setup.ps1 doctor -Strict
```

The sequence can be run again. Run the script without `--apply` to preview
its changes. If Claude settings or Codex hooks contain local edits, decide
which changes to carry forward before clearing the path for the shared link.
Existing regular Codex and Copilot settings files stay in place.

If a legacy user settings link points to a removed source, recover the settings
from a backup before applying the upgrade. The script preserves the link and
reports the path so you can recover it.

## Use the GitHub Copilot desktop app

1. Run `link-ai-agents` on the machine where you use the app to expose Agent
   Kit's skills. GitHub documents that the app automatically discovers skills
   and MCP servers already configured for the Copilot CLI or the repository.
   The kit links skills under the default `~/.copilot` directory.
2. Open Agent Kit in the app and review and accept its
   [repository configuration](../.github/github-app.yml). The app then directs
   sessions in this repository to `AGENTS.md`.
3. For instructions across repositories, open **Settings → Sessions** and
   edit **App instructions**. Use **Customize** to check Skills and MCP, and
   the agent picker or `/agent` to see the custom agents available to the
   current session.

[Desktop customization](https://docs.github.com/copilot/how-tos/github-copilot-app/customize-github-copilot-app) · [Desktop repository configuration](https://docs.github.com/copilot/reference/github-copilot-app-reference/repository-configuration)

## Configure MCP servers

Use [`mcp/mcp-config.json`](../mcp/mcp-config.json) as a reference and keep
credentials outside Git.

- Claude Code supports `claude mcp add --scope user` and project-scoped
  `.mcp.json`. On macOS/Linux, explicitly run `./scripts/setup.sh install-mcp`
  to register the shared declarations through the Claude CLI. The command
  replaces user-scope entries with matching names. On Windows, use Claude
  directly. [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- Codex supports `codex mcp add` and `[mcp_servers]` in its native config.
  [Codex MCP](https://developers.openai.com/codex/mcp)
- Copilot CLI supports `copilot mcp add` and
  `~/.copilot/mcp-config.json`. VS Code uses a separate schema.
  [Copilot CLI MCP](https://docs.github.com/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)

## Shell and editor configuration

Base links include `.gitconfig`, `.gitignore_global`, Starship, and platform
shell/editor files when those sources exist. Missing optional sources are
skipped. Windows also links PowerShell profiles and detects Windows Terminal
stable/preview settings.

```bash
./scripts/setup.sh shell         # inject zsh configuration
./scripts/setup.sh shell-remove  # remove the injected block
```

Zsh injection replaces the `dotfiles zsh start` / `dotfiles zsh end` marked block
in `~/.zshrc`, backs up the file on first use, and appends platform snippets when
present. It copies [the shared source](../shell/zsh/shared.zsh) into the block;
it does not source the template live. After source updates, re-run
`./scripts/setup.sh shell --skip-submodules` from the checkout on each Linux/macOS
host, then open a new shell. WSL has a separate home: run this action inside WSL
to update its `~/.zshrc`. The shell action does not relink other configuration
or replace unrelated user settings. Keep only the managed Oh My Zsh
initialization; remove any older duplicate initialization outside the block.

On WSL, the shared source removes inherited `/mnt/[a-z]/*` Windows PATH
directories before Oh My Zsh loads, avoiding slow command highlighting.
Non-WSL hosts keep their PATH unchanged. Bare Windows `.exe` names may stop
resolving; absolute Windows executable paths remain usable.

In terminal sessions, native bracketed paste is restored after plugin and fzf
initialization, then syntax-highlighter widgets are reattached. The
`paste:none` setting removes the pasted-text selection overlay, not syntax
colors. Fast syntax highlighting and autosuggestions remain enabled.

## Platform constraints

On Windows, use PowerShell setup. Git Bash, MSYS2, and Cygwin can turn `ln -s`
into plain copies, so `setup.sh` rejects them. `setup.ps1` creates directory
junctions and file symlinks. For harness file links, PowerShell uses Developer
Mode or attempts `gsudo` when symlink creation requires elevation. Doctor
reports existing copies as conflicts for manual resolution.

WSL uses the Linux flow and manages the WSL home separately from Windows.
Doctor checks declared targets and the manifest layout digest. A stale marker
or manifest change requires re-running `link` on that machine.
