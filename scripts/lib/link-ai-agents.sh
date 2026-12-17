#!/bin/bash
# Link AI agent configs using the JSON manifest.
# Sourced by setup.sh — expects helpers.sh already loaded and DOTFILES_DIR set.
# Requires: jq

detect_ai_harnesses() {
  require_python >&2 || return 1
  "$PYTHON" "$DOTFILES_DIR/scripts/lib/installed_harnesses.py" --home-dir "$HOME"
}

active_ai_agent_targets() {
  jqr -c --arg installed "$1" '
    ($installed | split(" ")) as $available
    | . as $manifest
    | .targets[]
    | select(any(.harnesses[]; . as $h | $available | index($h) != null))
    | .sourcePath = $manifest.sources[.source]
  ' "$(ai_agent_manifest)"
}

ai_agent_state_file() {
  local state_root="${XDG_STATE_HOME:-$HOME/.local/state}"
  echo "$state_root/agent-kit/ai-agent-layout-version"
}

ai_agent_manifest() {
  echo "$DOTFILES_DIR/scripts/ai-agent-links.json"
}

# The CR strip is belt-and-braces: jqr already normalises the Windows jq build's
# CRLF, but a stray \r here would produce a path that never matches a target.
resolve_ai_agent_target_path() {
  local raw="${1//$'\r'/}"
  echo "${raw/#\~/$HOME}"
}

ai_agent_sha256() {
  if command -v sha256sum &>/dev/null; then
    sha256sum | cut -d' ' -f1
  elif command -v shasum &>/dev/null; then
    shasum -a 256 | cut -d' ' -f1
  else
    cat >/dev/null  # drain stdin so the writer does not take EPIPE under pipefail
    echo "nodigest"
  fi
}

# Fingerprint the link topology. Document order, not sorted, so doctor-links.py
# and link-ai-agents.ps1 reproduce it without agreeing on a collation order.
# Formatting-only edits do not change it; adding, removing, or repointing a
# target does. Kept byte-identical across all three implementations: jqr strips
# the Windows jq build's CR, and the command substitution strips the trailing
# newline, so the payload is exactly the lines joined by \n.
ai_agent_manifest_digest() {
  local config payload
  config="$(ai_agent_manifest)"
  payload="$(jqr -r '. as $m | .targets[] | "\(.source)|\($m.sources[.source] // "")|\(.path)"' "$config")"
  printf '%s' "$payload" | ai_agent_sha256 | cut -c1-8
}

ai_agent_layout_marker_value() {
  local config version
  config="$(ai_agent_manifest)"
  version="$(jqr -r '.layoutVersion // "0"' "$config")"
  echo "${version}+$(ai_agent_manifest_digest)"
}

is_ai_agent_link() {
  [[ -L "$2" ]] && { [[ "$(readlink "$2")" == "$1" ]] || [[ "$2" -ef "$1" ]]; }
}

link_ai_agent_target() {
  local source="$1" target="$2"
  if is_ai_agent_link "$source" "$target"; then
    echo "  [SKIP] $target"
  elif [[ -L "$target" || -e "$target" ]]; then
    warn "Leaving occupied agent target in place: $target (see docs/linking.md)"
  else
    mkdir -p "$(dirname "$target")"
    ln -sn "$source" "$target"
    echo "  [LINK] $source -> $target"
  fi
}

unlink_ai_agent_target() {
  if is_ai_agent_link "$1" "$2"; then
    rm "$2"
    echo "  [REMOVED] $2"
  fi
}

write_ai_agent_layout_marker() {
  local marker expected
  marker="$(ai_agent_state_file)"
  expected="$(ai_agent_layout_marker_value)"
  if [[ -f "$marker" && "$(<"$marker")" == "$expected" ]]; then return 0; fi
  mkdir -p "$(dirname "$marker")"
  printf '%s\n' "$expected" > "$marker"
}

link_manifest_targets() {
  local config="$DOTFILES_DIR/scripts/ai-agent-links.json"
  local target
  while IFS= read -r target; do
    local source_key target_path source_rel source_abs

    source_key=$(jqr -r '.source' <<< "$target")
    target_path=$(jqr -r '.path' <<< "$target")
    source_rel=$(jqr -r --arg key "$source_key" '.sources[$key] // empty' "$config")

    if [[ -z "$source_rel" ]]; then
      warn "Unknown source key '$source_key', skipping"
      continue
    fi

    source_abs="$DOTFILES_DIR/$source_rel"
    target_path="$(resolve_ai_agent_target_path "$target_path")"

    if [[ ! -e "$source_abs" ]]; then
      warn "Missing source: $source_abs, skipping"
      continue
    fi

    link_ai_agent_target "$source_abs" "$target_path"
  done < <(active_ai_agent_targets "$1")
}

link_copilot_agents() {
  local source_dir="$DOTFILES_DIR/agents"
  local target_dir="$HOME/.copilot/agents"

  if [[ ! -d "$source_dir" ]]; then
    warn "Missing source directory: $source_dir"
    return
  fi

  if [[ -L "$target_dir" || ( -e "$target_dir" && ! -d "$target_dir" ) ]]; then
    warn "Leaving occupied Copilot agents directory in place: $target_dir (see docs/linking.md)"
    return 0
  fi

  local source_file
  while IFS= read -r -d '' source_file; do
    local base_name
    base_name="$(basename "${source_file%.md}")"
    link_ai_agent_target "$source_file" "$target_dir/$base_name.agent.md"
  done < <(find "$source_dir" -maxdepth 1 -type f -name '*.md' ! -name '*.agent.md' -print0 | sort -z)
}

unlink_copilot_agents() {
  local source_dir="$DOTFILES_DIR/agents"
  local target_dir="$HOME/.copilot/agents"

  if [[ ! -d "$source_dir" || -L "$target_dir" ]]; then return 0; fi

  local source_file
  while IFS= read -r -d '' source_file; do
    local base_name
    base_name="$(basename "${source_file%.md}")"
    unlink_ai_agent_target "$source_file" "$target_dir/$base_name.agent.md"
  done < <(find "$source_dir" -maxdepth 1 -type f -name '*.md' ! -name '*.agent.md' -print0 | sort -z)
}

show_target_status() {
  local source="$1" target_path="$2"

  if is_ai_agent_link "$source" "$target_path"; then
    echo -e "  ${GREEN}[OK]${NC} $target_path -> $(readlink "$target_path")"
  elif [[ -L "$target_path" || -e "$target_path" ]]; then
    echo -e "  ${YELLOW}[CONFLICT]${NC} $target_path (expected a link to $source)"
  else
    echo -e "  ${RED}[MISSING]${NC} $target_path"
  fi
}

current_ai_agent_layout_status() {
  local marker=""
  local marker_file
  marker_file="$(ai_agent_state_file)"
  [[ -f "$marker_file" ]] && marker="$(tr -d '\n\r' < "$marker_file")"

  local expected_marker
  expected_marker="$(ai_agent_layout_marker_value)"

  # Derived from the manifest, never a hand-maintained list: a target added to
  # ai-agent-links.json without a re-link must show up here.
  local current_ok=1
  local source_rel raw_path
  while IFS=$'\t' read -r source_rel raw_path; do
    if ! is_ai_agent_link "$DOTFILES_DIR/$source_rel" "$(resolve_ai_agent_target_path "$raw_path")"; then
      current_ok=0
      break
    fi
  done < <(active_ai_agent_targets "$1" | jqr -r '[.sourcePath, .path] | @tsv')
  if [[ " $1 " == *" copilot "* && ( ! -d "$HOME/.copilot/agents" || -L "$HOME/.copilot/agents" ) ]]; then
    current_ok=0
  fi

  if [[ "$marker" == "$expected_marker" && $current_ok -eq 1 ]]; then
    echo "current"
  elif [[ "$marker" == "$expected_marker" || $current_ok -eq 1 ]]; then
    echo "mixed"
  else
    echo "unknown"
  fi
}

link_ai_agents() {
  local config="$DOTFILES_DIR/scripts/ai-agent-links.json"

  if ! command -v jq &>/dev/null; then
    err "jq is required but not installed"
    return 1
  fi

  if [[ ! -f "$config" ]]; then
    err "Missing config: $config"
    return 1
  fi

  local installed
  installed="$(detect_ai_harnesses)" || return 1
  if [[ -z "$installed" ]]; then
    info "No supported AI harnesses installed, skipping agent links"
    return 0
  fi

  info "Linking shared agent assets for $installed..."
  link_manifest_targets "$installed"
  if [[ " $installed " == *" copilot "* ]]; then
    link_copilot_agents
  fi
  write_ai_agent_layout_marker
}

unlink_ai_agents() {
  local config="$DOTFILES_DIR/scripts/ai-agent-links.json"

  if ! command -v jq &>/dev/null || [[ ! -f "$config" ]]; then
    err "jq or config missing, cannot unlink"
    return 1
  fi

  info "Removing AI agent links..."

  local source_rel raw_path
  while IFS=$'\t' read -r source_rel raw_path; do
    if [[ -n "$source_rel" && -n "$raw_path" ]]; then
      unlink_ai_agent_target "$DOTFILES_DIR/$source_rel" "$(resolve_ai_agent_target_path "$raw_path")"
    fi
  done < <(jqr -r '. as $m | .targets[] | [$m.sources[.source], .path] | @tsv' "$config")

  unlink_copilot_agents

  local marker
  marker="$(ai_agent_state_file)"
  if [[ -f "$marker" ]]; then rm -f "$marker"; fi
}

show_ai_agent_status() {
  local config="$DOTFILES_DIR/scripts/ai-agent-links.json"

  if ! command -v jq &>/dev/null || [[ ! -f "$config" ]]; then
    warn "Cannot read manifest; falling back to basic status"
    return
  fi

  local installed
  installed="$(detect_ai_harnesses)" || return 1
  if [[ -z "$installed" ]]; then
    info "No supported AI harnesses installed"
    return 0
  fi

  local marker_file layout_version
  marker_file="$(ai_agent_state_file)"
  if [[ -f "$marker_file" ]]; then
    layout_version="$(tr -d '\n\r' < "$marker_file")"
  else
    layout_version="none"
  fi

  echo "  Layout: $(current_ai_agent_layout_status "$installed")"
  echo "  Layout version marker: $layout_version"

  local source_rel target_path
  while IFS=$'\t' read -r source_rel target_path; do
    show_target_status "$DOTFILES_DIR/$source_rel" "$(resolve_ai_agent_target_path "$target_path")"
  done < <(active_ai_agent_targets "$installed" | jqr -r '[.sourcePath, .path] | @tsv')

  local source_dir="$DOTFILES_DIR/agents"
  if [[ " $installed " == *" copilot "* && -d "$source_dir" ]]; then
    local source_file
    while IFS= read -r -d '' source_file; do
      local base_name
      base_name="$(basename "${source_file%.md}")"
      show_target_status "$source_file" "$HOME/.copilot/agents/$base_name.agent.md"
    done < <(find "$source_dir" -maxdepth 1 -type f -name '*.md' ! -name '*.agent.md' -print0 | sort -z)
  fi
}
