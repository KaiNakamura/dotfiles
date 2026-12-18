#!/bin/bash

# Suppress the System Settings -> Shortcuts popup that xdg-desktop-portal-kde (Plasma 5.27)
# opens every time an app binds global shortcuts. Installs a wrapper for the
# systemsettings:// URL handler that drops systemsettings://kcm_keys* links.

# Check if running KDE Plasma
if [[ "$XDG_CURRENT_DESKTOP" != *"KDE"* ]]; then
    echo "Current desktop: ${XDG_CURRENT_DESKTOP:-unknown}"
    echo "Skipping settings popup fix (KDE not detected)"
    exit 0
fi

WORKDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WRAPPER_SRC="$WORKDIR/plasma-open-settings-filter.sh"
WRAPPER_DST="$HOME/.local/bin/plasma-open-settings-filter.sh"
SYSTEM_DESKTOP="/usr/share/applications/org.kde.plasma.settings.open.desktop"
DESKTOP_DIR="$HOME/.local/share/applications"
DESKTOP_DST="$DESKTOP_DIR/org.kde.plasma.settings.open.desktop"

if [[ ! -f "$SYSTEM_DESKTOP" ]]; then
    echo "  $SYSTEM_DESKTOP not found; skipping settings popup fix"
    exit 0
fi

mkdir -p "$HOME/.local/bin" "$DESKTOP_DIR"
changed=0

# Install the wrapper script
if ! cmp -s "$WRAPPER_SRC" "$WRAPPER_DST"; then
    cp "$WRAPPER_SRC" "$WRAPPER_DST"
    changed=1
    echo "  Installed $WRAPPER_DST"
fi
chmod +x "$WRAPPER_DST"

# Build the user override from the system entry, pointing Exec at the wrapper
tmp_desktop=$(mktemp)
trap 'rm -f "$tmp_desktop"' EXIT
awk -v exec_line="Exec=$WRAPPER_DST %u" '
    /^Exec=/ && !done { print exec_line; done = 1; next }
    { print }
' "$SYSTEM_DESKTOP" > "$tmp_desktop"

if ! cmp -s "$tmp_desktop" "$DESKTOP_DST"; then
    if [[ -f "$DESKTOP_DST" ]]; then
        backup="$DESKTOP_DST.bak.$(date +%Y%m%d_%H%M%S)"
        cp -p "$DESKTOP_DST" "$backup"
        echo "  Backed up existing override to $backup"
    fi
    cp "$tmp_desktop" "$DESKTOP_DST"
    changed=1
    echo "  Installed $DESKTOP_DST"
fi

if [[ $changed -eq 1 ]]; then
    if command -v update-desktop-database &> /dev/null; then
        update-desktop-database "$DESKTOP_DIR" || true
    fi
    if command -v kbuildsycoca5 &> /dev/null; then
        kbuildsycoca5 --noincremental > /dev/null 2>&1 || true
    elif command -v kbuildsycoca6 &> /dev/null; then
        kbuildsycoca6 --noincremental > /dev/null 2>&1 || true
    fi
    echo "Settings popup fix installed."
else
    echo "Settings popup fix already up to date."
fi
