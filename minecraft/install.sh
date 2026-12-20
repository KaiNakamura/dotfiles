#!/bin/bash

set -e

# Official Minecraft Launcher Debian package (opt-in: ./install.sh minecraft).
# Download page: https://www.minecraft.net/en-us/download
# Direct .deb:   https://launcher.mojang.com/download/Minecraft.deb
PACKAGE="minecraft-launcher"
DEB_URL="https://launcher.mojang.com/download/Minecraft.deb"

installed=$(dpkg-query -W -f='${Version}' "$PACKAGE" 2>/dev/null || true)
if [ -n "$installed" ]; then
    echo "Minecraft Launcher is already installed ($installed), skipping..."
    exit 0
fi

tmp_dir="$(mktemp -d)"
cleanup() {
    rm -rf "$tmp_dir"
}
trap cleanup EXIT

deb="$tmp_dir/Minecraft.deb"
echo "Downloading Minecraft Launcher..."
curl -fsSL -o "$deb" "$DEB_URL"

# Local .deb installs need current package lists to resolve Depends.
sudo apt-get update -y
sudo apt install -y "$deb"
echo "Minecraft Launcher installed."
