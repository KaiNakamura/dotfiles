#!/bin/bash

set -e

GODOT_VERSION="4.8"
GODOT_FLAVOR="stable"

INSTALL_DIR="$HOME/.local/godot"
BINARY="$INSTALL_DIR/godot"

# Check if the requested version is already installed. --version prints
# e.g. "4.6.1.stable.official.14d19694e", so match on the version and flavor.
INSTALLED_VERSION=""
if [[ -x "$BINARY" ]]; then
    INSTALLED_VERSION=$("$BINARY" --headless --version 2>/dev/null || true)
fi

if [[ "$INSTALLED_VERSION" == "${GODOT_VERSION}.${GODOT_FLAVOR}."* ]]; then
    echo "Godot ${GODOT_VERSION}-${GODOT_FLAVOR} is already installed, skipping download..."
else
    if [[ -n "$INSTALLED_VERSION" ]]; then
        echo "Found Godot ${INSTALLED_VERSION}, replacing it"
    fi
    echo "Downloading Godot ${GODOT_VERSION}-${GODOT_FLAVOR}..."

    URL="https://downloads.godotengine.org/?version=${GODOT_VERSION}&flavor=${GODOT_FLAVOR}&slug=linux.x86_64.zip&platform=linux.64"

    TMP_ZIP=$(mktemp --suffix=.zip)
    curl -L "$URL" -o "$TMP_ZIP"
    unzip -o "$TMP_ZIP" -d /tmp/godot_extract
    rm -f "$TMP_ZIP"

    mkdir -p "$INSTALL_DIR"
    mv "/tmp/godot_extract/Godot_v${GODOT_VERSION}-${GODOT_FLAVOR}_linux.x86_64" "$BINARY"
    chmod +x "$BINARY"
    rm -rf /tmp/godot_extract

    echo "Godot installed to $BINARY"
fi

# Export templates, needed by `godot --export-*`. Godot looks for them in
# export_templates/<version>.<flavor>/ with no nested templates/ directory.
TEMPLATES_ROOT="$HOME/.local/share/godot/export_templates"
TEMPLATES_DIR="$TEMPLATES_ROOT/${GODOT_VERSION}.${GODOT_FLAVOR}"

if [[ -f "$TEMPLATES_DIR/version.txt" && -f "$TEMPLATES_DIR/linux_release.x86_64" && -f "$TEMPLATES_DIR/linux_debug.x86_64" ]]; then
    echo "Godot ${GODOT_VERSION}-${GODOT_FLAVOR} export templates are already installed, skipping download..."
else
    echo "Downloading Godot ${GODOT_VERSION}-${GODOT_FLAVOR} export templates (~1.4 GB)..."

    TEMPLATES_URL="https://downloads.godotengine.org/?version=${GODOT_VERSION}&flavor=${GODOT_FLAVOR}&slug=export_templates.tpz&platform=templates"

    mkdir -p "$TEMPLATES_ROOT"
    TPZ_FILE=$(mktemp --suffix=.tpz)
    EXTRACT_DIR=$(mktemp -d)
    # Staged under TEMPLATES_ROOT so the final mv is a same-filesystem rename
    STAGE_DIR=$(mktemp -d -p "$TEMPLATES_ROOT" .staging.XXXXXX)
    trap 'rm -rf "$TPZ_FILE" "$EXTRACT_DIR" "$STAGE_DIR"' EXIT

    curl -fL "$TEMPLATES_URL" -o "$TPZ_FILE"
    unzip -q -o "$TPZ_FILE" -d "$EXTRACT_DIR"

    for f in version.txt linux_release.x86_64 linux_debug.x86_64; do
        if [[ ! -f "$EXTRACT_DIR/templates/$f" ]]; then
            echo "Export templates archive is missing templates/$f" >&2
            exit 1
        fi
    done

    mv "$EXTRACT_DIR"/templates/* "$STAGE_DIR"/
    chmod +x "$STAGE_DIR"/linux_*.x86_64
    rm -rf "$TEMPLATES_DIR"
    mv "$STAGE_DIR" "$TEMPLATES_DIR"
    chmod 755 "$TEMPLATES_DIR"

    rm -rf "$TPZ_FILE" "$EXTRACT_DIR"
    trap - EXIT

    echo "Godot export templates installed to $TEMPLATES_DIR"
fi

# Symlink to PATH
mkdir -p ~/.local/bin
ln -sf "$BINARY" ~/.local/bin/godot

# Download icon
echo "Downloading Godot icon..."
# The tag of the version installed, not master: the icon is no longer at the
# root of master, and without -f curl saved the 404 page as the icon.
ICON_URL="https://raw.githubusercontent.com/godotengine/godot/${GODOT_VERSION}-${GODOT_FLAVOR}/icon.svg"
curl -fL "$ICON_URL" -o "$INSTALL_DIR/icon.svg" || echo "Could not download the Godot icon"

# Create .desktop file
echo "Creating .desktop file..."
mkdir -p ~/.local/share/applications
cp ./godot.desktop ~/.local/share/applications/godot.desktop
sed -i "s|GODOT_INSTALL_DIR|${INSTALL_DIR}|g" ~/.local/share/applications/godot.desktop

# Update desktop database so KDE picks it up immediately
update-desktop-database ~/.local/share/applications/ 2>/dev/null || true

echo "Godot setup complete."
