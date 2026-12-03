#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
gemini_cfg="${GEMINI_CONFIG_DIR:-${HOME}/.gemini/config}"

mkdir -p "${gemini_cfg}/plugins" "${gemini_cfg}/rules"

link_safe() {
  local src="$1"
  local dst="$2"
  if [[ -L "$dst" ]]; then
    if [[ "$(readlink -f "$dst")" == "$(readlink -f "$src")" ]]; then
      printf 'OK (symlink): %s -> %s\n' "$dst" "$src"
      return 0
    fi
    ln -sfn "$src" "$dst"
    printf 'Updated symlink: %s -> %s\n' "$dst" "$src"
    return 0
  fi
  if [[ -e "$dst" ]]; then
    local backup="${dst}.bak-$(date +%Y%m%d-%H%M%S)"
    mv "$dst" "$backup"
    printf 'Backed up existing file: %s -> %s\n' "$dst" "$backup"
  fi
  ln -s "$src" "$dst"
  printf 'Linked: %s -> %s\n' "$dst" "$src"
}

# 1. Mount labflow Antigravity plugin (includes native plugin rules/AGENTS.md and skills/)
link_safe "$script_dir" "${gemini_cfg}/plugins/labflow"

# 2. Link host-level global AGENTS.md if present
if [[ -f "${script_dir}/global/AGENTS.md" ]]; then
  link_safe "${script_dir}/global/AGENTS.md" "${gemini_cfg}/AGENTS.md"
fi

# 3. Link any active modular global rules (skipping README.md) and prune dangling links from this repo
shopt -s nullglob
for rule in "${script_dir}/global/rules/"*.md; do
  base="$(basename "$rule")"
  [[ "$base" == "README.md" ]] && continue
  link_safe "$rule" "${gemini_cfg}/rules/${base}"
done
for existing in "${gemini_cfg}/rules/"*.md; do
  if [[ -L "$existing" && ! -e "$existing" ]]; then
    rm "$existing"
    printf 'Pruned dangling modular rule symlink: %s\n' "$existing"
  fi
done
