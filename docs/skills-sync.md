# Skills

`skills/` is the canonical, committed skill tree. Machines receive the same
content through links to `~/.agents/skills`, `~/.claude/skills`, and
`~/.copilot/skills`. Linking works offline; upstream availability is needed
only when installing or refreshing skills.

## Inventory and ownership

| Kind | Manifest entry | Lockfile | Update policy |
| --- | --- | --- | --- |
| Active upstream | `sources[]` | GitHub provenance and folder hash | Refresh with the managed updater |
| Retained snapshot | `retained[]` | Historical provenance when available | Preserve until access and provenance are re-established |
| Kit-owned | `local[]` | None | Edit directly in `skills/` |
| Private | None; folder git-ignored locally | None | Manage on that machine |

[scripts/skills-manifest.json](../scripts/skills-manifest.json) declares the
inventory. [.skill-lock.json](../.skill-lock.json) records upstream provenance
and is linked to `~/.agents/.skill-lock.json`. Vendored files remain the source
of truth for distributed content; hashes describe upstream folders rather than
local host metadata or guarded package normalization.

## Install and update

Use the setup wrappers so installation, reconciliation, and validation stay
consistent. These commands write to the global skill tree linked to this repo.

```bash
# Refresh the declared upstream set
./scripts/setup.sh update-skills

# Select skills from a source interactively
./scripts/setup.sh install-skill owner/repo

# Select one skill; omit -y to retain installer prompts
./scripts/setup.sh install-skill owner/repo -s skill-name -y

# List global skills
./scripts/setup.sh list-skills

# Reconcile an out-of-band installation before validation
./scripts/setup.sh reconcile-skills

# Validate links and inventory; fail on warnings too
./scripts/setup.sh doctor --strict
```

Windows equivalents use `.\scripts\setup.ps1`, for example:

```powershell
.\scripts\setup.ps1 install-skill vercel-labs/agent-skills -s react-best-practices
.\scripts\setup.ps1 update-skills
.\scripts\setup.ps1 doctor --strict
```

Review `skills/`, the manifest, and lockfile diffs together. Do not clone a
nested Git repository into `skills/`. Reconciliation recovers matching entries
from repo/global lockfiles and `~/.agents/.skill-lock.json.backup.*`, declares
installed upstream skills, and removes only empty non-skill directories.

Import upstream skill packages verbatim, including their bundled references,
scripts, and assets. Keep upstream fixes in upstream releases rather than local
rewrites of vendored guidance. Declared name aliases and the guarded package
normalizations below are the existing packaging exceptions.

To declare a source manually, add an entry to `sources[]`, then run the updater:

```json
{
  "repo": "owner/repo",
  "skills": ["skill-name"]
}
```

Omitting `skills` installs the entire source. `fullDepth: true` enables discovery
below the installer's normal depth; Microsoft's WinUI source in
`microsoft/winappCli` requires it.
Installed names can differ from source names, such as vendor-prefixed Vercel
skills; preserve both the installed name and canonical upstream selector.
For a name collision, declare a source-specific `aliases` mapping from the
upstream selector to the installed name. The wrappers apply it before installing
and preserve the original source path and folder hash in the lockfile:

```json
{
  "repo": "emilkowalski/skills",
  "skills": ["prototype"],
  "aliases": {"prototype": "emil-prototype"}
}
```

Invoke and remove the installed name (`emil-prototype`); use the upstream name
(`prototype`) when selecting a skill from its source. When aliases are declared,
`update-skills` refreshes sources through the manifest and skips the CLI's global
update pass, which does not preserve these aliases.

## Remove a skill

```bash
./scripts/setup.sh uninstall-skill installed-name
```

The wrapper refuses local skills and sources without explicit selectors.
Those require a manual inventory edit. For upstream removals, it saves the
manifest-removal plan before invoking `npx`, because the CLI mutates the shared
lockfile. Remove archived upstream skills from disk, manifest, and lockfile;
an update alone may leave obsolete folders behind.

## Author a local skill

Create `skills/<name>/SKILL.md` with `name` and a narrowly scoped `description`
in YAML frontmatter. List the folder under `local[]`. Keep optional scripts,
references, assets, and host metadata inside that folder. See
[skill maintenance](skill-maintenance.md) for authoring and review criteria.

[`test-audit`](../skills/test-audit/SKILL.md) is a kit-owned adaptation of
OpenClaw's test-value method. Its attribution and MIT notice stay with the skill;
it uses each project's harness rather than OpenClaw-specific commands.

## Keep private skills machine-local

Add `skills/<private-name>/` to `.git/info/exclude`, never a tracked ignore file.
Place the skill there without using `npx skills add -g`, which records it in the
shared lockfile. Doctor skips git-ignored skills and warns if their names leak
into the tracked lockfile. See [plugins](plugins.md) for machine-local plugin
configuration.

## Package-specific constraints

- [`blank-page`](../skills/blank-page/SKILL.md) retains its complete upstream
  folder and [MIT license](licenses/blank-page-MIT.txt). Invoke its reference
  helper with `python3`; it also needs `curl`, and contact sheets need `ffmpeg`
  and `ffprobe`. Upstream contact-sheet labels use a macOS Arial font path.
  Sketchfab authentication is optional for downloads unavailable in Objaverse.
- [`autonomous-delivery`](../skills/autonomous-delivery/SKILL.md) is Evan Boyle's
  verbatim MIT-licensed gist package, version `2.1.0`, pinned to revision
  `5ce9f9486d3cbed37a8b03b1b0152917b4bdff90`. Its source is recorded under
  `retained[]`; refresh it manually from a reviewed gist archive, preserving
  `SKILL.md`, `README.md`, and `LICENSE` together. Managed repository updates
  leave this snapshot unchanged.
- Jakub Krehel's full 14-skill collection is included, with its
  [MIT license](licenses/jakubkrehel-skills-MIT.txt). Keep the source's explicit
  selectors aligned with the full upstream collection when adding new skills.
  [`afk`](../skills/afk/SKILL.md) is explicitly invoked for extended project
  exploration and implementation. It complements `improve`'s planning workflow
  and `autonomous-delivery`'s orchestration guidance; repository instructions and
  the user's scope still govern its actions.
  Upstream retired `teardown` in [PR 63](https://github.com/jakubkrehel/skills/pull/63);
  the managed collection no longer includes it.
- SwiftUI Pro `2.0.0` has one entrypoint and needs no normalization. The guarded
  normalizer remains for older snapshots and removes only the known root-version
  `1.1` / nested-version `1.0` duplicate; other duplicate layouts stop for review.
- The retained GTK snapshots have no accessible active source. Preserve them
  until provenance and access are re-established.
- Matt Pocock's domain-doc convention is `GLOSSARY.md` / `GLOSSARY-MAP.md`.
  In consuming projects, rename old domain `CONTEXT.md` / `CONTEXT-MAP.md` files
  and update pointers together; unrelated context documents keep their names.
  Run `setup-matt-pocock-skills` per project when configuring tracker and docs.
  Install either the linked skills or Matt's plugin per host to avoid duplicates.
- Emil Kowalski's full 21-skill collection is included as of revision
  `f2a50de0df80919bea4a498af1c7d2b38bce5ebf` (2026-12-02), with its
  [MIT license](licenses/emilkowalski-skills-MIT.txt). The upstream `prototype`
  installs as `emil-prototype`; `prototype` remains Matt Pocock's skill. Only
  Emil's aliased entrypoint name changes; its other content and bundled references
  stay upstream. References to Emil's `prototype` in his guidance mean
  `emil-prototype` in this kit. Keep the explicit selectors aligned with the full
  upstream collection when new skills appear. `ask-emil` routes explicit requests
  to an appropriate skill; `learn-taste` captures user-confirmed design guidance.
- Microsoft's seven WinUI skills are maintained in `microsoft/winappCli` under
  `plugins/winui/agent-plugin/skills/`. The former `microsoft/win-dev-skills`
  source now directs WinUI users there. Preserve the
  [MIT license](licenses/microsoft-winappcli-MIT.txt) with these imports.
- The selected `backnotprop/pstack` packages are `benchmark-checklist`,
  `create-verification-skill`, `maintain-verification-skill`, `sharpen`, `how`,
  `why`, `principle-make-operations-idempotent`, and
  `principle-separate-before-serializing-shared-state`,
  with their [MIT license](licenses/pstack-MIT.txt). Install their full folders;
  the verification creator includes feature-map examples. These are optional
  workflows, not a replacement for the kit's shared instructions or orchestration.
  The four additions are explicitly invoked: `how` explains current behavior,
  `why` investigates recorded decisions, and the two principles address retries
  and concurrent mutation. Keep them scoped to those questions.

Doctor checks missing and undeclared skills, manifest/lockfile drift, nested
entrypoints, and nested `.git` directories. Fix inventory drift before further
updates. [vercel-labs/skills](https://github.com/vercel-labs/skills) provides the
underlying installer; wrappers remain the supported kit interface.
