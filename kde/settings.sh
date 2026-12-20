#!/bin/bash

# NOTE: Use `kcmshell5 --list` to see available modules, some other useful commands:
# `kreadconfig5 --file <file_name> --group <group_name> --key <key_name>`
# `kwriteconfig5 --file <file_name> --group <group_name> --key <key_name> <value>`

# ===== Appearance =====

# Theme: Breeze Dark
kwriteconfig5 --file kdeglobals --group KDE --key LookAndFeelPackage org.kde.breezedark.desktop

# Resolution Scale
kwriteconfig5 --file kwinrc --group Xwayland --key Scale 1.75

# Apply wallpaper
WORKDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$WORKDIR/apply-wallpaper.sh" ]]; then
    chmod +x "$WORKDIR/apply-wallpaper.sh"
    "$WORKDIR/apply-wallpaper.sh"
else
    echo "Warning: apply-wallpaper.sh not found in $WORKDIR"
fi

# ===== Window Focus Indicator (Klassy Window Decoration) =====

# Disable ShapeCorners if previously installed
kwriteconfig5 --file kwinrc --group Plugins --key kwin4_effect_shapecornersEnabled false

# Set Klassy as the window decoration
kwriteconfig5 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.klassy
kwriteconfig5 --file kwinrc --group org.kde.kdecoration2 --key theme Klassy

# Outline: accent colour, 3px
KLASSY_RC="$HOME/.config/klassyrc"
kwriteconfig5 --file "$KLASSY_RC" --group Windeco --key ThinWindowOutlineStyle WindowOutlineAccentColor
kwriteconfig5 --file "$KLASSY_RC" --group Windeco --key ThinWindowOutlineThickness 3.0

# Show outline on maximized and tiled windows
kwriteconfig5 --file "$KLASSY_RC" --group Windeco --key DrawBorderOnMaximizedWindows true

# Install maximized-window-gap KWin script (prevents shadow/outline clipping on maximized windows)
GAP_SCRIPT_SRC="$WORKDIR/kwin-scripts/maximized-window-gap"
GAP_SCRIPT_DST="$HOME/.local/share/kwin/scripts/maximized-window-gap"
if [[ -d "$GAP_SCRIPT_SRC" ]]; then
    mkdir -p "$GAP_SCRIPT_DST"
    cp -r "$GAP_SCRIPT_SRC"/* "$GAP_SCRIPT_DST"/
    kwriteconfig5 --file kwinrc --group Plugins --key maximized-window-gapEnabled true
fi

# ===== Behavior =====

# On login, always start with an empty session
kwriteconfig5 --file ksmserverrc --group General --key loginMode emptySession

# Number of Virtual Desktops
kwriteconfig5 --file kwinrc --group Desktops --key Number 10

# Focus stays on the screen the cursor is on when switching desktops
kwriteconfig5 --file kwinrc --group Windows --key SeparateScreenFocus true
kwriteconfig5 --file kwinrc --group Windows --key ActiveMouseScreen false

# Disable animations (set animation speed to instant)
kwriteconfig5 --file kwinrc --group Compositing --key AnimationSpeed 0

# Reduce blur strength (range 1-15, default 15 is too strong for terminal transparency)
kwriteconfig5 --file kwinrc --group Effect-blur --key BlurStrength 5
kwriteconfig5 --file kwinrc --group Effect-blur --key NoiseStrength 0

# Disable middle-click paste
# Note: Requires Wayland session and session restart to take effect
kwriteconfig5 --file kwinrc --group General --key MiddleClickPaste false

# Filter task switcher to show only windows from current desktop
kwriteconfig5 --file kwinrc --group TabBox --key ShowOnlyCurrentDesktop true

# Hide kubuntu-notification-helper reboot-required popups.
# After /var/run/reboot-required is set, unattended-upgrades apt transactions
# re-fire the popup on every dpkg-run-stamp change. Other helper notices stay on.
kwriteconfig5 --file notificationhelper --group Event --key hideRestartNotifier true

# ===== Default Applications =====

# Kitty
kwriteconfig5 --file kdeglobals --group General --key TerminalApplication ~/.local/kitty.app/bin/kitty
kwriteconfig5 --file kdeglobals --group General --key TerminalService kitty.desktop

# Default Browser
source "$(dirname "$0")/../lib/profile.sh"

if [[ "$DOTFILES_PROFILE" == "work" ]]; then
    BROWSER_DESKTOP="google-chrome.desktop"
else
    BROWSER_DESKTOP="firefox_firefox.desktop"
fi

kwriteconfig5 --file kdeglobals --group General --key BrowserApplication "$BROWSER_DESKTOP"
kwriteconfig5 --file mimeapps.list --group "Default Applications" --key application/pdf "$BROWSER_DESKTOP"
kwriteconfig5 --file mimeapps.list --group "Default Applications" --key text/html "$BROWSER_DESKTOP"
# NOTE: x-scheme-handler/http and x-scheme-handler/https are intentionally NOT set here.
# Those are owned by open-browser.desktop (registered via apply-open-browser.sh).

# ===== Input Devices =====

# Logitech K400 Plus: flip trackpad scrolling. Its trackpad reports as a mouse,
# so the touchpad natural-scroll toggle never reaches it. Keyed to this device only.
K400_NAME="Logitech K400 Plus"
# Wayland: KWin reads per-device libinput settings (vendor 0x046d, product 0x404d in decimal)
kwriteconfig5 --file kcminputrc --group Libinput --group 1133 --group 16461 --group "$K400_NAME" --key NaturalScroll true
# X11: persistent Xorg rule, plus apply now if the device is connected
sudo mkdir -p /etc/X11/xorg.conf.d
sudo tee /etc/X11/xorg.conf.d/40-k400-natural-scroll.conf > /dev/null <<XORG
Section "InputClass"
    Identifier "$K400_NAME natural scroll"
    MatchProduct "$K400_NAME"
    MatchIsPointer "on"
    MatchDriver "libinput"
    Option "NaturalScrolling" "true"
EndSection
XORG
if [[ "$XDG_SESSION_TYPE" == "x11" ]] && command -v xinput &> /dev/null; then
    xinput set-prop "pointer:$K400_NAME" "libinput Natural Scrolling Enabled" 1 2>/dev/null || true
fi
