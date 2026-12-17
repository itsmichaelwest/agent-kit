# Select Pi extensions for the agent-kit trial

Research date: 2026-10-10. Start with Pi 1.1.0, its built-in PowerShell and MCP support, the existing shared skills, and two optional extensions: `pi-subagents@0.77.0` and `pi-web-access@0.38.0`. These are evaluation pins, not a claim that their Windows runtime has passed validation. No packages were installed during this research.

## Upgrade before evaluating extensions

The locally installed `@earendil-works/pi-coding-agent` is 0.79.3. Its bundled Windows guide requires Bash. The latest `pi-subagents` requires `@earendil-works/pi-ai >=0.86.1`; `pi-mcp-adapter@5.2.0` also excludes 0.79.3. Installing current extensions against the old host would introduce an avoidable compatibility variable. Pi 1.1.0 satisfies those declared peer ranges; wildcard peers still require a load and runtime check. [Subagents package metadata](https://registry.npmjs.org/pi-subagents/0.77.0), [MCP adapter package metadata](https://registry.npmjs.org/pi-mcp-adapter/5.2.0).

Pi 1.1.0 includes a native Windows `powershell` tool. It prefers `pwsh.exe`, falls back to Windows PowerShell, and starts without profiles. The editor's `!` and `!!` commands still use Bash. Keep `shellPath` for Bash discovery; do not point it at PowerShell. [Pi 1.1.0 Windows guide](https://github.com/earendil-works/pi/blob/v1.1.0/packages/coding-agent/docs/windows.md).

Use this Windows-specific settings overlay:

```json
{
  "defaultTools": ["-bash", "+powershell", "+grep"]
}
```

Keep the overlay separate from settings synced to macOS. Pi 1.1.0 also loads `builtin:mcp`; evaluate that before adding a second MCP implementation. Its settings support explicit resource paths and inclusion/exclusion patterns for skills, extensions, prompts, and themes. [Pi 1.1.0 settings](https://github.com/earendil-works/pi/blob/v1.1.0/packages/coding-agent/docs/settings.md).

## Evaluate the shortlist

| Capability | Candidate | Decision and evidence |
|---|---|---|
| Bounded delegation | `npm:pi-subagents@0.77.0` | Evaluate first. It supports focused child sessions, explicit model selection, concurrency and spawn budgets, and a diagnostic command. MIT; published 2026-10-10. [README](https://github.com/nicobailon/pi-subagents), [registry metadata](https://registry.npmjs.org/pi-subagents) |
| Primary-source research | `npm:pi-web-access@0.38.0` | Evaluate with explicit search routing. It supplies search and content extraction, including keyless Exa. MIT; published 2026-10-09. [README](https://github.com/nicobailon/pi-web-access), [registry metadata](https://registry.npmjs.org/pi-web-access) |
| Language-aware navigation | `npm:pi-lens@4.4.2` | Defer until a baseline exists. The package also hooks edits, runs diagnostics, and can format/autofix; it is broader than a navigation-only client. MIT; published 2026-10-10. Validate each configured language server separately. [README](https://github.com/apmantza/pi-lens), [registry metadata](https://registry.npmjs.org/pi-lens) |
| Additional MCP features | `npm:pi-mcp-adapter@5.2.0` | Defer unless built-in MCP lacks a required feature. The adapter offers lazy discovery and shared configuration import, but overlaps the current host. MIT; published 2026-10-09. [README](https://github.com/nicobailon/pi-mcp-adapter), [registry metadata](https://registry.npmjs.org/pi-mcp-adapter) |

The observed releases establish current maintenance activity, not stability. At research time the upstream GitHub pages showed about 3,900 stars for subagents, 1,600 for web access, and 466 for pi-lens. Treat those as rough adoption signals only. `pi-lsp-client` returned HTTP 404 from the npm registry; do not copy that package name from another distribution's documentation without resolving its actual source.

## Bound delegation and provider selection

For the initial trial, propose these values in `~/.pi/agent/extensions/subagent/config.json`:

```json
{
  "globalConcurrencyLimit": 2,
  "maxSubagentSpawnsPerRun": 4,
  "maxSubagentSpawnsPerSession": 12,
  "maxSubagentDepth": 1
}
```

These are deliberately smaller than upstream defaults. Concurrency limits simultaneous children; the spawn settings bound cumulative launches. Some workflow call options can override configured values, so these are operating defaults rather than an immutable security boundary. [Subagent configuration](https://github.com/nicobailon/pi-subagents/blob/main/docs/configuration.md).

Require explicit parent-model inheritance or a named provider/model in each agent configuration. Inspect shipped agent tools before use: a role named reviewer does not itself guarantee read-only behavior. Begin with one read-only scout and one read-only reviewer; add workers only after checking file ownership and cancellation. The upstream researcher expects web-access tools in its child. [Subagent agents](https://github.com/nicobailon/pi-subagents/blob/main/docs/agents.md), [model selection](https://github.com/nicobailon/pi-subagents/blob/main/docs/models.md).

Windows launcher source resolves a JavaScript Pi entrypoint and launches it with Node. If discovery fails, `PI_SUBAGENT_PI_BINARY` can select the isolated runtime's `dist/cli.js`. Background process options use `windowsHide: true` and `detached: false` on Windows. The owned-process-tree verifier returns an unsupported-platform result on Windows; do not interpret cancellation as verified termination of every descendant. Start with foreground children. [CLI resolution](https://github.com/nicobailon/pi-subagents/blob/main/src/runs/shared/pi-spawn.ts), [background process options](https://github.com/nicobailon/pi-subagents/blob/main/src/runs/shared/background-process-options.ts), [process-tree verification](https://github.com/nicobailon/pi-subagents/blob/main/src/runs/background/owned-process-tree.ts).

For web access, keep `allowBrowserCookies: false` and leave remote hosted extraction disabled. Choose the search provider explicitly for the trial so automatic fallback does not obscure costs or evidence. The extension documents Codex-auth reuse, but extension support alone does not establish provider authorization or subscription entitlement. Windows v20 app-bound Chromium cookies are unsupported; avoid cookie-based integrations in this setup. Fetch the original official page after search and cite that page. [Web-access routing and limitations](https://github.com/nicobailon/pi-web-access/blob/main/README.md).

## Reuse workflow skills

Reuse agent-kit's existing skills through Pi's skill discovery rather than installing language-specific instruction bundles. Relevant groups are .NET/WinUI build and runtime verification, Native AOT/MSIX packaging, SwiftUI/macOS development, frontend/browser verification, research, test-audit, and code review. Check references to host-specific tools when a skill loads; a shared Markdown file cannot provide an unavailable tool. Pi documents skill loading and explicit skill paths. [Pi skills](https://github.com/earendil-works/pi/blob/v1.1.0/packages/coding-agent/docs/skills.md).

Keep native application verification in the existing OS toolchain: Windows for packaged WinUI and macOS for SwiftUI. Browser automation can cover frontend workflows through a configured browser tool; it cannot prove a native application rendered correctly. Evaluate MCP servers only when a concrete task needs them, such as browser inspection or a language-server bridge. Avoid a broad distribution that changes prompts, agents, telemetry, and tools together; it would make the client comparison difficult to interpret.

## Validate before promoting the configuration

1. Check the pinned host and extension versions, then start Pi and record load errors.
2. Execute a harmless native PowerShell command and verify its output, working directory, quoting, and exit code.
3. Run one scout and one reviewer with explicit model routing. Verify the actual provider/model, independent transcripts, cancellation, and the configured limits.
4. Search a current technical question, fetch two original sources, and confirm citations refer to their contents. Record the selected search provider and any additional charge.
5. Run one existing repository build/test workflow and one actual UI/runtime verification task. Record missing host capabilities instead of treating successful compilation as runtime proof.
6. Only then add a language-intelligence layer. Verify definition/reference results for C#, TypeScript, and Swift on the appropriate host; test formatting behavior before enabling edit hooks.

Sync package pins, non-secret settings, agent definitions, prompts, and selected MCP declarations. Keep authentication, cookies, sessions, trust decisions, machine-specific paths, and generated artifacts outside the durable configuration. The trial remains unverified until these runtime checks pass.
