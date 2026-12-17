# Pi workflow

Use the existing skill catalog for .NET/WinUI, SwiftUI, frontend, testing,
and review workflows. A skill's references to unavailable host tools do not
provide those tools; use an available equivalent and state the limitation.

Use PowerShell for native Windows commands and Bash on macOS/Linux. Builds
and process startup do not establish that a native app renders correctly.
Run Windows application checks on Windows and Apple application checks on a Mac.

Delegate bounded independent tasks with explicit file ownership. Prefer
foreground subagents (`async: false`), especially on Windows where descendant
process termination has not been verified. Children inherit the parent model;
do not switch providers or invoke an external client to bypass a failed run.
Scout, planner, and reviewer are read-only. Give workers disjoint files and
tell them to preserve other contributors' changes. Delegate only when it adds
evidence or useful parallel work; simple edits do not need a team.

For current external facts, use web search to find primary sources, fetch the
original pages, and cite them. Search is not browser interaction or UI testing.
Use Chrome DevTools MCP for browser-rendered pages and webapp testing, including
DOM inspection, screenshots, console errors, and network failures. It uses an
isolated browser profile; do not assume it has the user's browser sign-ins.
Report access challenges rather than claiming inaccessible content was read.

Use pi-lens symbol search and LSP navigation for definitions and references;
use text search for filenames and exact strings. If a language server is
unavailable, state that limitation and use text search. Automatic formatting,
autofix, and extra test runners are disabled by the baseline. Follow the
repository's existing validation commands and review diagnostics in task scope.
