#!/bin/bash
# Install standalone Pi or its Node-based extensions. Sourced by setup.sh.
bootstrap_pi() {
  require_python || return 1
  local mode="${1:---runtime-only}"
  "$PYTHON" "$DOTFILES_DIR/scripts/lib/bootstrap-pi.py" --repo-root "$DOTFILES_DIR" --home-dir "$HOME" "$mode" || return $?
  export PATH="$HOME/.local/bin:$PATH"
  hash -r
}
