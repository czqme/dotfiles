#!/bin/bash
set -euo pipefail

if [ "$EUID" -eq 0 ] || [ ! -x /opt/local/bin/port ]; then
  printf 'Run chezmoi as your normal user after installing MacPorts in /opt/local.\n' >&2
  exit 1
fi

# chezmoi itself is installed before init. Install each remaining port separately.
packages=(
  git gh neovim ripgrep jq
  fzf tmux tree htop wget
  mise zellij zoxide fd
  realpath  # Required by uv on macOS 12.
)
failed=()
for package in "${packages[@]}"; do
  # Keep existing active versions. MacPorts upgrades are handled separately.
  if /opt/local/bin/port -q installed "$package" | /usr/bin/grep -E ' \(active\)$' >/dev/null; then
    continue
  fi
  if ! sudo /opt/local/bin/port install "$package"; then
    failed+=("$package")
  fi
done

if [ "${#failed[@]}" -gt 0 ]; then
  printf 'MacPorts installation failed for %s. Fix the reported errors and rerun chezmoi apply.\n' "${failed[*]}" >&2
  exit 1
fi
