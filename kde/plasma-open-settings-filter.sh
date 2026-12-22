#!/bin/bash
# Drop KDE's automatic "System Settings -> Shortcuts" popup that xdg-desktop-portal-kde
# (Plasma 5.27) opens via systemsettings://kcm_keys/<app> every time an app binds
# global shortcuts (Chrome, Hermes Desktop). Everything else is passed through.
for arg in "$@"; do
    case "$arg" in
        systemsettings://kcm_keys*)
            exit 0
            ;;
    esac
done
exec /usr/bin/plasma-open-settings "$@"
