# Choose a Pi baseline for agent-kit

Reviewed on 2026-10-10. Recommendation: manage the existing Pi 1.1.0 host,
`pi-subagents@0.77.0`, and `pi-web-access@0.38.0` in the kit. The user also
requested language-server intelligence and a real browser, so include a narrowed
LSP integration and native Chrome DevTools MCP as described below. Reuse the
kit's instructions and skills for Windows .NET/WinUI, macOS SwiftUI, and frontend work.

These are kit recommendations informed by maintainer documentation and community
adoption. They are not a claim of community consensus or comparative benchmark
results. The [earlier trial](2026-10-10-coding-agent-trial.md) records local smoke
evidence; this document evaluates the selection and its boundaries.

## Keep the baseline small

| Capability | Baseline decision | Evidence and reason |
| --- | --- | --- |
| Delegation | Keep `pi-subagents`; use bounded foreground scout and reviewer roles, with the parent model inherited. | The [maintainer](https://github.com/nicobailon/pi-subagents) documents focused children, foreground execution, configurable spawn limits, and explicit delegation authorization. Its GitHub page showed about 3,900 stars and 790 forks at review time. |
| Research | Keep `pi-web-access`; use Exa search, direct HTTP extraction, and raw results. | The [maintainer](https://github.com/nicobailon/pi-web-access) documents keyless Exa MCP search and configurable fetching. Its GitHub page showed about 1,600 stars and 291 forks. |
| Specialist knowledge | Reuse agent-kit skills for .NET, WinUI, SwiftUI, testing, research, and frontend work. | Existing kit assets already supply these workflows; duplicating them in a new extension pack would create competing instructions. |
| MCP | Use Pi's native MCP when a particular task needs a server. | [Pi's MCP documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md) supports local and remote servers, tool discovery, and per-tool exposure. Installing `pi-mcp-adapter` replaces native session support rather than supplementing it. |

The [Awesome Pi Agent list](https://github.com/thevibeworks/awesome-pi-agent)
includes `pi-subagents` among the ecosystem's delegation options. The
[HerbertGao collection](https://github.com/HerbertGao/pi-extensions) separately
bundles `pi-web-access@0.38.0` and offers a different subagent implementation.
These are visible selection signals, not evidence that every listed package
should be installed together. Similar package names refer to distinct projects;
retain the exact npm identity and pin already tested here.

## Match the user's workflows

Keep two concurrent children, depth one, four launches per run, and twelve per
session as a conservative starting policy. Those numbers are our operating
choice, not upstream recommendations. Keep scout and reviewer limited to local
read/search tools. Delegate implementation from the parent only after a bounded
worker workflow and its cancellation behavior have been verified.

Use the current personal `openai` login and restrict model selection to
`openai/*`. Preserve the user's removal of GitHub Copilot and legacy
`openai-codex` credentials. Do not add account rotation, alternate paid model
routes, or automatic model councils to improve apparent capacity. Independent
children make additional model requests; concurrency is a workflow benefit,
not free subscription allowance.

For research, disable browser cookies and hosted extraction fallback, and keep
the search workflow at `none`. The web extension documents cookie access as
opt-in and summary workflows as additional model work. Its keyless search
still sends queries to Exa; it is not local search. Revisit provider routing
only if search reliability proves insufficient. [Web configuration reference](https://github.com/nicobailon/pi-web-access)

Use native PowerShell for Windows work and the host's normal shell on macOS.
The Pi baseline does not substitute for the platform build tools or real runtime
checks. WinUI changes need the existing Windows package/runtime harness;
SwiftUI changes need a Mac with the applicable Xcode tooling. Browser screenshots
cannot establish that a native application renders correctly.

## Choose language-server and browser integrations

Registry metadata checked on 2026-10-10 reports `pi-lens@4.4.2`,
`@narumitw/pi-lsp@0.49.9`, `@dreki-gg/pi-lsp@0.5.2`,
`pi-lsp-extension@1.4.0`, and `chrome-devtools-mcp@1.10.1`.
These are candidate pins; installation and runtime checks remain separate.

| Candidate | Potential value | Decision for this baseline |
| --- | --- | --- |
| [pi-lens](https://github.com/apmantza/pi-lens) | Language Server Protocol navigation, diagnostics, structural analysis, and edit-time checks. | Strongest adoption signal of the inspected full-LSP candidates; use narrowed settings below and verify C# and TypeScript live. |
| [pi-chrome-devtools](https://github.com/narumiruna/pi-extensions) | Inspect browser tabs, evaluate JavaScript, navigate, and capture screenshots. | Prefer the Chrome team's own MCP server through Pi's native MCP support, with an isolated browser profile. |
| Permission extensions | Tool-call approval and policy checks. | Do not equate these with OS isolation. [Pi's security boundary](https://github.com/earendil-works/pi#permissions--containerization) states that Pi has no built-in system restricting filesystem, process, network, or credential access. The parent process retains host access. |
| Large extension packs | Multiple convenience features in one install. | Defer. Their overlapping tool, status, routing, and orchestration changes would make the first client comparison harder to interpret. |

`@narumitw/pi-lsp` exposes diagnostics and source fixes but not navigation; it
does not fully satisfy this baseline. [Maintainer reference](https://github.com/pi-packages/narumiruna-pi-extensions/blob/main/extensions/pi-lsp/README.md)
`@dreki-gg/pi-lsp` provides a single full-LSP tool and explicit server routes,
but its repository showed nine commits and no stars/forks. It is a smaller
fallback with weaker adoption evidence. [Maintainer reference](https://github.com/jalbarrang/pi-lsp)
`pi-lsp-extension` offers navigation and preview renames, with shared daemons
and tree-sitter fallback; distinguish syntax fallback from a working language
server in any validation. [Maintainer reference](https://github.com/samfoy/pi-lsp-extension)

### Narrow pi-lens defaults

Use this shape in `~/.pi-lens/config.json`; verify it against the pinned
package before applying. The [settings reference](https://raw.githubusercontent.com/apmantza/pi-lens/master/docs/settings.md)
documents these toggles. Project settings can re-enable mutation controls;
`--no-autoformat --no-autofix` on the Pi command line override that behavior.

```json
{
  "lsp": { "enabled": true },
  "format": { "enabled": false },
  "autofix": { "enabled": false },
  "tests": { "enabled": false },
  "guard": { "enabled": false, "sharedCheckout": false },
  "readGuard": { "enabled": false },
  "contextInjection": { "enabled": false, "requirePreExistingFixes": false },
  "actionableWarnings": { "enabled": false, "autoFix": { "enabled": false } },
  "tools": { "ast_grep_replace": { "enabled": false } }
}
```

This removes automatic fixes and extra instruction gates, not every scanner.
For controlled host provisioning, `PI_LENS_DISABLE_LSP_INSTALL=1` and
`PI_LENS_DISABLE_TOOL_INSTALL=1` suppress automatic dependency installation.
[Environment reference](https://raw.githubusercontent.com/apmantza/pi-lens/master/docs/environment-variables.md)

The [language matrix](https://raw.githubusercontent.com/apmantza/pi-lens/master/docs/language-coverage.md)
lists C#, TypeScript, and Swift support. C# server `csharp-ls` requires .NET 10
SDK or later; install its pinned tool version after checking the host SDK.
[C# server requirements](https://github.com/razzmatazz/csharp-language-server)
TypeScript's classic server is `typescript-language-server --stdio` and needs
TypeScript; preserve the project's compiler selection.
[TypeScript server](https://github.com/typescript-language-server/typescript-language-server)
Swift uses SourceKit-LSP from the selected Swift/Xcode toolchain; verify it on
the Mac with the actual workspace and build configuration.
[SourceKit-LSP](https://github.com/swiftlang/sourcekit-lsp)

### Configure a real browser

Use native `~/.pi/agent/mcp.json` configuration:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@1.10.1", "--headless", "--isolated", "--no-usage-statistics", "--no-performance-crux"],
      "env": { "CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS": "1" },
      "exposure": "deferred"
    }
  }
}
```

The server needs Node.js LTS, npm, and stable Chrome. It launches a real browser
on first browser tool use. [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/README.md)
`--isolated` uses a temporary profile; omit attachment options so the agent does
not connect to the user's logged-in browser. Full mode retains console, network,
and performance tools that `--slim` omits. Validate navigation, interaction, and
a screenshot on a local fixture through Pi before claiming browser support.
[Configuration reference](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/configuration.md)

The kit should sync portable preferences, package pins, role definitions, and
instruction links. Credentials, trust decisions, sessions, caches, installed
dependencies, browser profiles, and absolute host paths stay local. Validate
settings against the pinned installed versions; upstream `main` documentation
can describe newer behavior.

## Evaluate the resulting setup

First verify resource loading, PowerShell execution, one bounded child request,
and search/fetch with the managed configuration. Then compare Pi and official
Codex on the same repository snapshot and task with the same model and reasoning
setting. Record correctness, validation, intervention, tool failures, and usage.
Introduce OpenCode as a separate comparator after that baseline is stable.
No client-performance winner follows from package popularity or a successful
login.
