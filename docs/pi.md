# Set up Pi

The Pi baseline shares agent-kit's instructions, skills, prompts, and specialist
roles. Provider accounts and model choices are local to each machine. It uses native PowerShell on Windows,
language-server navigation, and Chrome for research and webapp testing.

## Install and link

Use Python 3.11+ for the kit installer. Pi itself uses a standalone release
with its runtime bundled; it does not require Node.js or npm.

From the repository root:

```powershell
.\scripts\setup.ps1 bootstrap-pi
.\scripts\setup.ps1 link-ai-agents
.\scripts\setup.ps1 sync-pi-config
.\scripts\setup.ps1 check-pi-config
pi
```

On macOS/Linux, use `./scripts/setup.sh` with the same actions. Bootstrap
selects the official Windows, macOS, or Linux archive for x64 or ARM64,
checks its pinned SHA-256 hash, and verifies the executable before activation.
Re-running it reuses the installed version. Provider settings stay local.

The executable and its assets live under
`~/.local/share/agent-kit/pi/<version>/<platform-arch>/` (with a `pi/`
subdirectory on macOS/Linux). The launcher is
`~/.local/bin/pi.cmd` on Windows or `~/.local/bin/pi` on macOS/Linux. The kit's
PowerShell and zsh profiles put this directory on PATH. Restart your shell
after installation; with another shell, add `~/.local/bin` to PATH. An older
npm installation can remain on disk, but the standalone launcher must come
first on PATH. Check with `Get-Command pi` or `command -v pi`.

### Install plugin dependencies separately

For the managed baseline plugins, install Node.js 22.19+ and npm through the
separate Node step in `setup install`, then run:

```powershell
.\scripts\setup.ps1 install-pi-plugins
```

This checks Node/npm, applies shared settings, and installs the pinned npm
extensions through standalone Pi. Chrome DevTools MCP uses `npx` at runtime;
Google Chrome stable must also be installed. JavaScript/TypeScript navigation
needs TypeScript and `typescript-language-server`. C# needs .NET and
`csharp-ls`; Swift needs Swift/Xcode with `sourcekit-lsp`.

`setup install` offers standalone Pi and its plugins independently. `-All` or
`--all` selects both along with the Node toolchain. Declining the Pi install
step skips installation. The linking step links shared assets for installed
harnesses.

In Pi, run `/login` and choose the providers appropriate to that machine, then
use `/model` to select an available model. For example, use personal OpenAI or
Claude access at home and GitHub Copilot on a work machine. For ChatGPT sign-in,
choose **OpenAI → Sign in with ChatGPT**, rather than **OpenAI Codex (legacy)**.
Provider availability and billing depend on the account and selected login method.

`defaultProvider`, `defaultModel`, and `enabledModels` remain in that machine's
real `~/.pi/agent/settings.json`; sync never manages them. Neither `auth.json`
nor custom provider definitions in `models.json` are linked or synced. Children
inherit the model selected on that host. No home/work profile switch is needed.

Existing provider choices and model filters stay on the machine. A new machine
uses Pi's defaults until you select a model.

Restart existing Pi sessions after changing the baseline. `pi auth check
--provider openai` checks authentication without printing credentials.

## Understand the baseline

| Component | Purpose |
| --- | --- |
| Pi 1.1.0 | Native tools, skills, MCP, and machine-local provider access |
| `pi-subagents@0.77.0` | Scout, planner, reviewer, researcher, and worker roles |
| `pi-web-access@0.38.0` | Exa search, direct page fetching, and local PDF extraction |
| `pi-lens@4.4.2` | Symbol search, definitions, references, and diagnostics |
| `chrome-devtools-mcp@1.10.1` | Browser navigation, DOM inspection, screenshots, console and network diagnostics |

The choices have maintainer documentation and community adoption; they are not
a claim of consensus. See [community evidence and alternatives](research/2026-10-10-pi-community-baseline.md).

Children inherit the parent's model, kit/repository instructions, and skill
catalog. Scout, planner, and reviewer have read/navigation tools. Researcher
has search/fetch tools; browser interaction stays with the parent because
foreground children do not load native MCP. Worker inherits host tools and requires file ownership.
Foreground delegation is preferred. Defaults limit concurrency to two, depth
to one, and launches to four per run and twelve per session. These are operating
defaults, not an OS sandbox or immutable budget.

Foreground code roles explicitly load Lens, and researcher explicitly loads
the web extension. Tool allowlists alone do not load child extension code.

Pi discovers shared skills through `~/.agents/skills`; no duplicate installation
is needed. WinUI and SwiftUI runtime checks still require Windows and macOS.

## Use LSP and browser tools

Ask for definitions or references; pi-lens exposes `pi_lens_activate_tools` and
`lsp_navigation` as needed. Language servers need project files and dependencies.
Trust the project in Pi before loading project-supplied tooling. Use
`/lens-health` to inspect degraded capabilities. An empty result does not prove
that no definition exists.

Lens automatic formatting, autofix, test execution, startup scans, additional
scanner toggles, read guards, Git guards, and context injection are disabled.
Auxiliary opengrep, typos, and ast-grep LSP servers are disabled. Diagnostics
and explicit navigation remain available. TypeScript uses the installed global
`typescript-language-server` explicitly (`.cmd` on Windows), avoiding ambiguous
project-local discovery. Project `.pi-lens.json` can override
some global settings, including formatting/autofix. Lens can install missing
language tools; set `PI_LENS_DISABLE_LSP_INSTALL=1` and
`PI_LENS_DISABLE_TOOL_INSTALL=1` in the launching environment when managing all
tool installations yourself. Toolchain versions remain host-managed.

Chrome uses a headless isolated profile, with usage statistics and CrUX requests
disabled. It can render JavaScript pages, interact with local webapps, take
screenshots, and inspect failures. It has no personal-browser cookies. Site
access restrictions and authentication challenges may still need user involvement.

Use `pi mcp list` to check the connection. Browser tools use deferred exposure
and are discovered with `tool_search`; Chrome launches when needed. For visible
debugging, remove `--headless` from the managed arguments, sync, and restart.
Keep everyday browser profiles outside this configuration.

Search uses keyless Exa; queries leave the machine. Direct fetching uses no
browser cookies, hosted extraction, or extra summarization models. Use the
browser when a task requires rendering or interaction.

## Maintain portable configuration

| Source | Applied destination |
| --- | --- |
| `config/pi/runtime.json` | Host version installed by bootstrap |
| `config/pi/settings.json`, `settings.windows.json` | `~/.pi/agent/settings.json` |
| `config/pi/web-search.json` | `~/.pi/agent/web-search.json` |
| `config/pi/subagents.json` | `~/.pi/agent/extensions/subagent/config.json` |
| `config/pi/mcp.json`, `mcp.windows.json` | Owned Chrome server in `~/.pi/agent/mcp.json` |
| `config/pi/lens.json`, `lens.windows.json` | `~/.pi-lens/config.json` |
| `config/pi/agents/*.md`, `APPEND_SYSTEM.md` | Individual global Pi links |
| Shared `AGENTS.md`, `docs/`, `prompts/` | Global Pi links |

Use `preview-pi-config`, `sync-pi-config`, and `check-pi-config` to preview,
apply, and verify preferences. `link` and `link-ai-agents` manage shared links.
Use `install-pi-plugins` to install packages. Run `bootstrap-pi` after changing the
runtime pin and `install-pi-plugins` after changing extension pins;
`pi list` reports installed package locations.

Sync recursively owns only declared fields. It preserves unrelated nested
settings, additional MCP servers, and additional packages, replacing an owned
npm package's pin by package identity. Edit the kit to change an owned preference:
the next sync restores its declared value. Removing a source key stops managing
it but does not delete the local value.

Settings remain real files; linked JSON destinations are refused. Changed
managed values are recorded under `~/.pi/agent/agent-kit-backups` before updates.
These records support manual recovery, not automatic rollback; unrelated local
fields are omitted.

Authentication, trust, sessions, device identifiers, caches, installed packages,
browser profiles, and host-specific paths stay local. Never put credentials in
portable JSON. Additional authenticated MCP servers belong in local configuration.

## Validation limits

Windows standalone Pi 1.1.0 passes `--version` and `--help` with Node/npm absent
from PATH. The separate plugin installer completes all three pinned packages.
The archive checksum is verified before extraction and execution. Official Linux
builds still require a compatible host libc and CPU; OS/architecture selection
does not establish support for every Linux distribution.

Earlier Windows checks using npm-installed Pi opened a browser page, read its title and accessibility
snapshot, and closed the created tab. LSP definitions resolved a C# call to its
method and a TypeScript call to its function. The first TypeScript attempt fell
back to Deno with empty results; the explicit global-server override fixed it.
Lens 4.4.2 also logged a missing `lsp/capabilities.js` during warm-up; explicit
navigation worked, but warm-up is not claimed healthy.

A managed foreground scout also completed a read-only file investigation.
Configuration tests cover preservation of local settings/credentials, package
pins, platform overlays, idempotence, and bootstrap failures. Fresh macOS/Linux
installation and every specialist role have not been exercised end to end.

Browser rendering and symbol navigation are separate from application builds/tests. SwiftUI/Xcode on
macOS and comparative client performance require their own runs; installing this
baseline does not establish either.
