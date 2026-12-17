#!/bin/bash
# Merge portable Pi preferences. Sourced by setup.sh.
sync_pi_config() {
  local action="${1:-apply}"
  require_python || return 1
  "$PYTHON" "$DOTFILES_DIR/scripts/lib/sync-pi-config.py" "$action" --repo-root "$DOTFILES_DIR" --home-dir "$HOME" --platform posix
}
