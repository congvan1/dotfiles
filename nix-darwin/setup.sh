#!/usr/bin/env bash
set -euo pipefail

# setup.sh - Auto-configure Nix Flake for current user/host

# 1. Detect System Info
CURRENT_USER=$(whoami)
CURRENT_HOST=$(scutil --get LocalHostName)
CURRENT_HOME=$HOME

echo "Detected System Info:"
echo "  User: $CURRENT_USER"
echo "  Host: $CURRENT_HOST"
echo "  Home: $CURRENT_HOME"
echo ""

# 2. Define Paths
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
FLAKE_FILE="$SCRIPT_DIR/flake.nix"
HOME_FILE="$SCRIPT_DIR/home.nix"

ensure_nix() {
  if command -v nix >/dev/null 2>&1 || [ -x /nix/var/nix/profiles/default/bin/nix ]; then
    return 0
  fi

  echo "Nix is not installed or not on PATH."
  echo "Installing Determinate Nix using the macOS package installer..."

  local installer_dir
  installer_dir=$(mktemp -d "${TMPDIR:-/tmp}/dotfiles-nix.XXXXXX")
  if ! curl --fail --location --show-error \
    https://install.determinate.systems/determinate-pkg/stable/Universal \
    -o "$installer_dir/Determinate.pkg"; then
    rm -rf "$installer_dir"
    echo "Could not download Determinate.pkg. Check your connection and rerun this script." >&2
    return 1
  fi

  if ! sudo /usr/sbin/installer -pkg "$installer_dir/Determinate.pkg" -target /; then
    rm -rf "$installer_dir"
    echo "Determinate installation failed. A previous failed APFS installation may need recovery:" >&2
    echo "https://docs.determinate.systems/troubleshooting/installation-failed-macos/" >&2
    echo "Resolve the installer error, then rerun this script." >&2
    return 1
  fi
  rm -rf "$installer_dir"
}

nix_cmd() {
  if command -v nix >/dev/null 2>&1; then
    command -v nix
  elif [ -x /nix/var/nix/profiles/default/bin/nix ]; then
    echo "/nix/var/nix/profiles/default/bin/nix"
  else
    echo "nix was not found after installation" >&2
    return 1
  fi
}

# Install Nix before changing configuration, and make it available in this shell.
ensure_nix
NIX_BIN="$(nix_cmd)"
export PATH="$(dirname "$NIX_BIN"):$PATH"
"$NIX_BIN" --version

# 3. Backup Original Files (keep the first backup across retries)
[ -f "$FLAKE_FILE.bak" ] || cp "$FLAKE_FILE" "$FLAKE_FILE.bak"
[ -f "$HOME_FILE.bak" ] || cp "$HOME_FILE" "$HOME_FILE.bak"

# 4. Update flake.nix
# Replace Hostname (assuming format "darwinConfigurations.\"OLD_HOST\"")
# We use regex to find the string inside darwinConfigurations
sed -i '' "s/darwinConfigurations\.\"[^\"]*\"/darwinConfigurations.\"$CURRENT_HOST\"/" "$FLAKE_FILE"

# Replace User 'van' -> Current User
# Replace primaryUser
sed -i '' "s/system.primaryUser = \"[^\"]*\";/system.primaryUser = \"$CURRENT_USER\";/" "$FLAKE_FILE"
# Replace users.users.van
sed -i '' "s/users.users\.[a-zA-Z0-9_]*/users.users.$CURRENT_USER/g" "$FLAKE_FILE"
# Replace home directory
sed -i '' "s|/Users/[a-zA-Z0-9_]*|$CURRENT_HOME|g" "$FLAKE_FILE"
# Replace home-manager user
sed -i '' "s/home-manager.users\.[a-zA-Z0-9_]*/home-manager.users.$CURRENT_USER/g" "$FLAKE_FILE"


# 5. Update home.nix
# Replace username
sed -i '' "s/home.username = \"[^\"]*\";/home.username = \"$CURRENT_USER\";/" "$HOME_FILE"
# Replace home directory
sed -i '' "s|home.homeDirectory = \"[^\"]*\";|home.homeDirectory = \"$CURRENT_HOME\";|" "$HOME_FILE"

echo "Configuration files updated."

# 6. Run Rebuild
echo "Updating flake lock..."
"$NIX_BIN" flake lock "$SCRIPT_DIR"

echo "Running darwin-rebuild..."
if command -v darwin-rebuild >/dev/null 2>&1; then
  sudo darwin-rebuild switch --flake "$SCRIPT_DIR#$CURRENT_HOST"
else
  sudo "$NIX_BIN" --extra-experimental-features "nix-command flakes" \
    run github:nix-darwin/nix-darwin/master#darwin-rebuild -- \
    switch --flake "$SCRIPT_DIR#$CURRENT_HOST"
fi

echo "Done!"
