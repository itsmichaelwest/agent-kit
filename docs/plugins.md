# Plugins

Install and update plugins on each machine with the harness's plugin manager.
Each harness maintains its installed plugin inventory.

| Harness | Manage plugins | Configuration |
| --- | --- | --- |
| Claude Code | `/plugin` or `claude plugin` | User declarations live in `~/.claude/settings.json`. Agent Kit links its [shared Claude settings](../config/claude/settings.json) at user scope. |
| Codex | `/plugins` or `codex plugin` | Manage the plugin inventory through Codex. User preferences live in `~/.codex/config.toml` by default. |
| Copilot CLI | `/plugin` or `copilot plugin` | Use the CLI to install plugins and manage marketplaces. |
| GitHub Copilot desktop app | **Customize** | Install plugins and manage marketplaces in the app. |
| Pi | `install-pi-plugins` | [Set up Pi](pi.md#install-plugin-dependencies-separately) to install the pinned baseline packages. |

Agent Kit skills are linked separately. Use one installation source for a skill
to avoid duplicate discovery.

## Host references

- [Claude Code plugins](https://code.claude.com/docs/en/discover-plugins)
- [Codex plugins](https://developers.openai.com/codex/plugins)
- [Copilot CLI plugins](https://docs.github.com/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing)
- [GitHub Copilot app plugins](https://docs.github.com/copilot/how-tos/github-copilot-app/customize-github-copilot-app#adding-plugins)
