# Plasma launcher icon for Hermes Desktop.
# Icon=hermes does not resolve from ~/.local/share/icons/hicolor when that
# directory has no index.theme. Icon= is the PNG path, as with kitty and godot.
# Packaged windows match com.nousresearch.hermes.desktop. A from-source window
# reports app_id Hermes, so StartupWMClass carries that name.
# shellcheck shell=sh

ensure_hicolor_index() {
    _index=$1/index.theme
    [ -f "$_index" ] && return 0
    mkdir -p "$1"
    # Same directory list Plasma already uses for the system hicolor theme.
    if [ -f /usr/share/icons/hicolor/index.theme ]; then
        cp /usr/share/icons/hicolor/index.theme "$_index"
        return 0
    fi
    cat > "$_index" <<'EOF'
[Icon Theme]
Name=Hicolor
Comment=User icon theme
Hidden=true
Directories=24x24/apps,32x32/apps,48x48/apps,256x256/apps

[24x24/apps]
Size=24
Context=Applications
Type=Fixed

[32x32/apps]
Size=32
Context=Applications
Type=Fixed

[48x48/apps]
Size=48
Context=Applications
Type=Fixed

[256x256/apps]
Size=256
Context=Applications
Type=Fixed
EOF
}

# Largest installed raster Hermes wrote. Empty if none.
hermes_icon_png() {
    _hicolor=$1
    for _size in 256x256 48x48 32x32 24x24; do
        _cand=$_hicolor/$_size/apps/hermes.png
        if [ -f "$_cand" ]; then
            if readlink -f "$_cand" 2>/dev/null; then
                return 0
            fi
            printf '%s\n' "$_cand"
            return 0
        fi
    done
    return 1
}

# _entry _icon: absolute Icon= (empty leaves Icon= alone) and StartupWMClass=Hermes.
patch_desktop_entry() {
    _entry=$1
    _icon=$2
    _tmp=$(mktemp)
    awk -v icon="$_icon" '
        NR == 1 { sub(/^\357\273\277/, "") }
        /^Icon=/ && icon != "" { print "Icon=" icon; icon_done = 1; next }
        /^StartupWMClass=/ { print "StartupWMClass=Hermes"; wm_done = 1; next }
        { print }
        END {
            if (icon != "" && !icon_done) print "Icon=" icon
            if (!wm_done) print "StartupWMClass=Hermes"
        }
    ' "$_entry" > "$_tmp"
    # Second install leaves a matching entry untouched.
    if cmp -s "$_entry" "$_tmp" 2>/dev/null; then
        rm -f "$_tmp"
        return 0
    fi
    cat "$_tmp" > "$_entry"
    rm -f "$_tmp"
    chmod 755 "$_entry"
}

refresh_desktop_caches() {
    _apps=$1
    _hicolor=$2
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$_hicolor" >/dev/null 2>&1 || true
    elif command -v gtk4-update-icon-cache >/dev/null 2>&1; then
        gtk4-update-icon-cache -f -t "$_hicolor" >/dev/null 2>&1 || true
    fi
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$_apps" >/dev/null 2>&1 || true
    fi
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
    elif command -v kbuildsycoca5 >/dev/null 2>&1; then
        kbuildsycoca5 --noincremental >/dev/null 2>&1 || true
    fi
}

fix_hermes_linux_desktop() {
    _data=${XDG_DATA_HOME:-$HOME/.local/share}
    _apps=$_data/applications
    _hicolor=$_data/icons/hicolor
    ensure_hicolor_index "$_hicolor"

    _icon=$(hermes_icon_png "$_hicolor" || true)
    if [ -n "$_icon" ]; then
        # Icon= is a string value. A quote is literal; a space is the \s escape.
        _icon=$(printf '%s' "$_icon" | sed 's/\\/\\\\/g; s/ /\\s/g')
    else
        echo "hermes-desktop: no hicolor hermes.png; leaving Icon= unchanged" >&2
    fi

    _patched=0
    for _name in com.nousresearch.hermes.desktop hermes.desktop; do
        _entry=$_apps/$_name
        if [ -f "$_entry" ]; then
            patch_desktop_entry "$_entry" "$_icon"
            _patched=1
        fi
    done
    if [ "$_patched" -eq 0 ]; then
        echo "hermes-desktop: no desktop entry to update" >&2
    fi
    refresh_desktop_caches "$_apps" "$_hicolor"
}
