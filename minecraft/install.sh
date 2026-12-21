#!/bin/bash
# Official Minecraft Launcher from Mojang's .deb. apt-get pulls Depends,
# including libgdk-pixbuf2.0-0 from Ubuntu universe on 24.04.
set -e

if dpkg-query -W -f='${Status}' minecraft-launcher 2>/dev/null | grep -q 'install ok installed'; then
    echo "minecraft-launcher is already installed, skipping installation..."
    exit 0
fi

case "$(uname -s)" in
    Linux) ;;
    *)
        echo "minecraft: $(uname -s) host, skipping (install manually)" >&2
        exit 0
        ;;
esac

if ! command -v apt-get >/dev/null 2>&1; then
    echo "minecraft: non-apt Linux distro, skipping (install manually)" >&2
    exit 0
fi

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT
curl -fsSL -o "$tmpdir/Minecraft.deb" "https://launcher.mojang.com/download/Minecraft.deb"
sudo apt-get install -y "$tmpdir/Minecraft.deb"
