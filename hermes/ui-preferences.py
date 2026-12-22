#!/usr/bin/env python3
"""Merge Hermes Desktop UI preferences into ui-preferences.json.

values["hermes.desktop.keybinds"] is a JSON object encoded as a string.
Managed keybind overrides are applied on every run. Other keybind overrides
are kept. Non-keybind defaults are written only when the key is missing, so
later manual tweaks survive. A file that already has these chords and keys
is not rewritten, so revision stays put.
"""

import json
import os
import secrets
import sys
import tempfile

KEYBINDS = "hermes.desktop.keybinds"

# Approved overrides. view.reopenTab and session.newTab are left as the
# user (or Hermes) set them. Each listed action's chord array is replaced
# as a whole, so session.prev/next keep the Hermes defaults
# (Ctrl+Shift+Tab / Ctrl+Tab and Ctrl+PageUp / Ctrl+PageDown) and add
# Alt+H / Alt+L.
OVERRIDES = {
    "composer.dictate": ["alt+a"],
    "session.prev": ["ctrl+shift+tab", "ctrl+pageup", "alt+h"],
    "session.next": ["ctrl+tab", "ctrl+pagedown", "alt+l"],
    "view.closeTab": ["alt+q"],
    # Ctrl+D switches to the default profile; unbound so it can't fire by mistake.
    "profile.default": [],
    # Layout edit mode ships bound; unbound so it can't fire by mistake.
    "layout.editMode": [],
}
for _slot in range(1, 10):
    OVERRIDES[f"view.tabSlot.{_slot}"] = [f"alt+{_slot}"]

FONT_SANS = (
    '"Segoe WPC", "Segoe UI", -apple-system, BlinkMacSystemFont, '
    '"SF Pro Text", "SF Pro Display", system-ui, sans-serif, '
    '"Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", '
    '"Noto Color Emoji", emoji'
)
FONT_MONO = (
    '"JetBrains Mono", "Cascadia Code", "Cascadia Mono", "DejaVu Sans Mono", '
    '"Liberation Mono", "Noto Sans Mono", "Noto Mono", "SF Mono", ui-monospace, '
    "Menlo, Monaco, Consolas, monospace, "
    '"Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", '
    '"Noto Color Emoji", emoji'
)
FONT_URL = "https://fonts.googleapis.com/css2?family=Courier+Prime:wght@400;700&display=swap"
TYPOGRAPHY = {
    "fontSans": FONT_SANS,
    "fontMono": FONT_MONO,
    "fontUrl": FONT_URL,
}
TERMINAL = {
    "foreground": "#1f2328",
    "black": "#24292f",
    "red": "#cf222e",
    "green": "#116329",
    "yellow": "#4d2d00",
    "blue": "#0969da",
    "magenta": "#8250df",
    "cyan": "#1b7c83",
    "white": "#6e7781",
    "brightBlack": "#57606a",
    "brightRed": "#a40e26",
    "brightGreen": "#1a7f37",
    "brightYellow": "#633c01",
    "brightBlue": "#218bff",
    "brightMagenta": "#a475f9",
    "brightCyan": "#3192aa",
    "brightWhite": "#8c959f",
}
DARK_TERMINAL = {
    "foreground": "#e6edf3",
    "black": "#484f58",
    "red": "#ff7b72",
    "green": "#3fb950",
    "yellow": "#d29922",
    "blue": "#58a6ff",
    "magenta": "#bc8cff",
    "cyan": "#39c5cf",
    "white": "#b1bac4",
    "brightBlack": "#6e7681",
    "brightRed": "#ffa198",
    "brightGreen": "#56d364",
    "brightYellow": "#e3b341",
    "brightBlue": "#79c0ff",
    "brightMagenta": "#d2a8ff",
    "brightCyan": "#56d4dd",
    "brightWhite": "#ffffff",
}

# Custom accent retints of the built-in Nous theme. Compact JSON matches
# Hermes JSON.stringify (no spaces, non-ASCII kept as-is).
USER_THEMES = {
    "nous-accent-daff00": {
        "name": "nous-accent-daff00",
        "label": "Nous \u00b7 #daff00",
        "description": "GitHub chrome, Nous blue accent",
        "colors": {
            "background": "#ffffff",
            "foreground": "#1f2328",
            "card": "#f6f8fa",
            "cardForeground": "#1f2328",
            "muted": "#f6f6f6",
            "mutedForeground": "#656d76",
            "popover": "#ffffff",
            "popoverForeground": "#1f2328",
            "primary": "#667900",
            "primaryForeground": "#ffffff",
            "secondary": "#e8ecdf",
            "secondaryForeground": "#1f2328",
            "accent": "#ebeee3",
            "accentForeground": "#1f2328",
            "border": "#d0d7de",
            "input": "#ffffff",
            "ring": "#667900",
            "midground": "#667900",
            "midgroundForeground": "#ffffff",
            "composerRing": "#667900",
            "destructive": "#cf222e",
            "destructiveForeground": "#ffffff",
            "sidebarBackground": "#f6f8fa",
            "sidebarBorder": "#d0d7de",
            "userBubble": "#e3e8df",
            "userBubbleBorder": "#d0d7de",
        },
        "darkColors": {
            "background": "#0d1117",
            "foreground": "#e6edf3",
            "card": "#010409",
            "cardForeground": "#e6edf3",
            "muted": "#1a1e24",
            "mutedForeground": "#7d8590",
            "popover": "#161b22",
            "popoverForeground": "#e6edf3",
            "primary": "#daff00",
            "primaryForeground": "#161616",
            "secondary": "#242d21",
            "secondaryForeground": "#e6edf3",
            "accent": "#202920",
            "accentForeground": "#e6edf3",
            "border": "#30363d",
            "input": "#0d1117",
            "ring": "#daff00",
            "midground": "#daff00",
            "midgroundForeground": "#161616",
            "composerRing": "#daff00",
            "destructive": "#f85149",
            "destructiveForeground": "#ffffff",
            "sidebarBackground": "#010409",
            "sidebarBorder": "#30363d",
            "userBubble": "#0e1a14",
            "userBubbleBorder": "#30363d",
        },
        "typography": TYPOGRAPHY,
        "terminal": TERMINAL,
        "darkTerminal": DARK_TERMINAL,
        "accentOf": "nous",
    },
    "nous-accent-66d9ef": {
        "name": "nous-accent-66d9ef",
        "label": "Nous \u00b7 #66d9ef",
        "description": "GitHub chrome, Nous blue accent",
        "colors": {
            "background": "#ffffff",
            "foreground": "#1f2328",
            "card": "#f6f8fa",
            "cardForeground": "#1f2328",
            "muted": "#f6f6f6",
            "mutedForeground": "#656d76",
            "popover": "#ffffff",
            "popoverForeground": "#1f2328",
            "primary": "#00788a",
            "primaryForeground": "#ffffff",
            "secondary": "#e0ecee",
            "secondaryForeground": "#1f2328",
            "accent": "#e4eef1",
            "accentForeground": "#1f2328",
            "border": "#d0d7de",
            "input": "#ffffff",
            "ring": "#00788a",
            "midground": "#00788a",
            "midgroundForeground": "#ffffff",
            "composerRing": "#00788a",
            "destructive": "#cf222e",
            "destructiveForeground": "#ffffff",
            "sidebarBackground": "#f6f8fa",
            "sidebarBorder": "#d0d7de",
            "userBubble": "#dde8ec",
            "userBubbleBorder": "#d0d7de",
        },
        "darkColors": {
            "background": "#0d1117",
            "foreground": "#e6edf3",
            "card": "#010409",
            "cardForeground": "#e6edf3",
            "muted": "#1a1e24",
            "mutedForeground": "#7d8590",
            "popover": "#161b22",
            "popoverForeground": "#e6edf3",
            "primary": "#66d9ef",
            "primaryForeground": "#161616",
            "secondary": "#192830",
            "secondaryForeground": "#e6edf3",
            "accent": "#17252c",
            "accentForeground": "#e6edf3",
            "border": "#30363d",
            "input": "#0d1117",
            "ring": "#66d9ef",
            "midground": "#66d9ef",
            "midgroundForeground": "#161616",
            "composerRing": "#66d9ef",
            "destructive": "#f85149",
            "destructiveForeground": "#ffffff",
            "sidebarBackground": "#010409",
            "sidebarBorder": "#30363d",
            "userBubble": "#06161f",
            "userBubbleBorder": "#30363d",
        },
        "typography": TYPOGRAPHY,
        "terminal": TERMINAL,
        "darkTerminal": DARK_TERMINAL,
        "accentOf": "nous",
    },
}


def encode_json(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def encode_keybinds(binds):
    return json.dumps(binds, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


# Seed-if-missing defaults. Values are strings, matching Hermes storage.
DEFAULTS = {
    "hermes.desktop.alwaysExternalLinks.v1": "true",
    "hermes.desktop.showAllProfiles": "false",
    "hermes.desktop.agentsGroupedByWorkspace": "true",
    "hermes.desktop.sidebarGrouping": "date",
    "hermes.desktop.sidebarShowArchived": "false",
    "hermes-desktop-theme-v2": "nous-accent-66d9ef",
    "hermes-desktop-profile-themes-v1": encode_json({"cyvl-intern": "nous-accent-daff00"}),
    "hermes.desktop.profileColors": encode_json({"content-creator": "hsl(0 68% 58%)"}),
    "hermes-desktop-user-themes-v1": encode_json(USER_THEMES),
}


def load_keybinds(raw):
    if raw is None or raw == "":
        return {}
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except json.JSONDecodeError as exc:
        raise SystemExit(f"hermes-desktop: hermes.desktop.keybinds is not JSON ({exc})") from exc
    if not isinstance(parsed, dict):
        raise SystemExit("hermes-desktop: hermes.desktop.keybinds is not an object")
    return parsed


def next_revision(rev):
    if isinstance(rev, bool) or rev is None:
        return 1
    if isinstance(rev, int):
        return rev + 1
    if isinstance(rev, str) and rev.isdigit():
        return int(rev) + 1
    return 1


def merge_keybinds(binds):
    """Return (binds, changed). Does not add the keys this install leaves alone."""
    changed = False
    for action, chords in OVERRIDES.items():
        if binds.get(action) != chords:
            binds[action] = list(chords)
            changed = True
    return binds, changed


def seed_defaults(values):
    """Write each default only when that key is absent. Return whether anything changed."""
    changed = False
    for key, value in DEFAULTS.items():
        if key not in values:
            values[key] = value
            changed = True
    return changed


def atomic_write(path, doc):
    directory = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".ui-preferences.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def merge_file(path):
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, mode=0o700, exist_ok=True)
    created = not os.path.isfile(path)
    if created:
        doc = {
            "version": 1,
            "generation": secrets.token_hex(8),
            "revision": 1,
            "values": {},
        }
    else:
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"hermes-desktop: {path} is not JSON ({exc})") from exc
        if not isinstance(doc, dict):
            raise SystemExit(f"hermes-desktop: {path} is not a JSON object")

    values = doc.get("values")
    if values is None:
        values = {}
        doc["values"] = values
    if not isinstance(values, dict):
        raise SystemExit("hermes-desktop: values is not an object")

    binds, keybinds_changed = merge_keybinds(load_keybinds(values.get(KEYBINDS)))
    defaults_changed = seed_defaults(values)
    if not created and not keybinds_changed and not defaults_changed:
        print("hermes-desktop: ui preferences already set")
        return

    if created or keybinds_changed:
        values[KEYBINDS] = encode_keybinds(binds)
    if not created:
        doc["revision"] = next_revision(doc.get("revision"))
    atomic_write(path, doc)
    print("hermes-desktop: ui preferences created" if created else "hermes-desktop: ui preferences updated")


def _assert_seeded(values):
    for key, value in DEFAULTS.items():
        assert values[key] == value, key
    themes = json.loads(values["hermes-desktop-user-themes-v1"])
    assert themes["nous-accent-daff00"]["label"] == "Nous \u00b7 #daff00"
    assert themes["nous-accent-66d9ef"]["accentOf"] == "nous"
    assert json.loads(values["hermes-desktop-profile-themes-v1"]) == {"cyvl-intern": "nous-accent-daff00"}
    assert json.loads(values["hermes.desktop.profileColors"]) == {"content-creator": "hsl(0 68% 58%)"}


def _self_test():
    import shutil

    root = tempfile.mkdtemp(prefix="hermes-ui-pref-")
    try:
        path = os.path.join(root, "ui-preferences.json")
        merge_file(path)
        with open(path, encoding="utf-8") as fh:
            first = fh.read()
        doc = json.loads(first)
        assert doc["version"] == 1
        assert len(doc["generation"]) == 16 and all(c in "0123456789abcdef" for c in doc["generation"])
        assert doc["revision"] == 1
        binds = json.loads(doc["values"][KEYBINDS])
        for action, chords in OVERRIDES.items():
            assert binds[action] == chords, action
        assert binds["session.prev"] == ["ctrl+shift+tab", "ctrl+pageup", "alt+h"]
        assert binds["session.next"] == ["ctrl+tab", "ctrl+pagedown", "alt+l"]
        assert binds["layout.editMode"] == []
        for left_alone in ("view.reopenTab", "session.newTab"):
            assert left_alone not in binds
        _assert_seeded(doc["values"])
        assert oct(os.stat(path).st_mode & 0o777) == "0o600"

        merge_file(path)
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == first

        generation = "abcdef0123456789"
        existing = {
            "version": 1,
            "generation": generation,
            "revision": 9,
            "extra": True,
            "values": {
                "hermes.desktop.theme": "dark",
                "hermes.desktop.alwaysExternalLinks.v1": "false",
                "hermes.desktop.sidebarGrouping": "status",
                "hermes.desktop.keybinds": json.dumps(
                    {
                        "layout.editMode": ["ctrl+e"],
                        "view.reopenTab": ["ctrl+shift+t"],
                        "session.newTab": ["alt+n"],
                        "composer.voice": ["alt+v"],
                        "composer.dictate": ["ctrl+d"],
                    },
                    separators=(",", ":"),
                ),
            },
        }
        path2 = os.path.join(root, "existing.json")
        with open(path2, "w", encoding="utf-8") as fh:
            json.dump(existing, fh)
        before = open(path2, encoding="utf-8").read()
        merge_file(path2)
        doc = json.loads(open(path2, encoding="utf-8").read())
        assert doc["revision"] == 10
        assert doc["generation"] == generation
        assert doc["extra"] is True
        assert doc["values"]["hermes.desktop.theme"] == "dark"
        assert doc["values"]["hermes.desktop.alwaysExternalLinks.v1"] == "false"
        assert doc["values"]["hermes.desktop.sidebarGrouping"] == "status"
        assert doc["values"]["hermes.desktop.showAllProfiles"] == "false"
        assert doc["values"]["hermes-desktop-theme-v2"] == "nous-accent-66d9ef"
        binds = json.loads(doc["values"][KEYBINDS])
        assert binds["layout.editMode"] == []
        assert binds["view.reopenTab"] == ["ctrl+shift+t"]
        assert binds["session.newTab"] == ["alt+n"]
        assert binds["composer.voice"] == ["alt+v"]
        assert binds["composer.dictate"] == ["alt+a"]
        assert binds["session.prev"] == ["ctrl+shift+tab", "ctrl+pageup", "alt+h"]
        assert binds["session.next"] == ["ctrl+tab", "ctrl+pagedown", "alt+l"]
        assert binds["view.tabSlot.9"] == ["alt+9"]
        assert binds["profile.default"] == []
        second = open(path2, encoding="utf-8").read()
        merge_file(path2)
        assert open(path2, encoding="utf-8").read() == second
        assert before != second

        # Same chords, different JSON spacing: do not rewrite when defaults exist.
        pretty = json.dumps(binds, indent=4)
        path3 = os.path.join(root, "pretty.json")
        pretty_values = {KEYBINDS: pretty, "other": 1}
        pretty_values.update(DEFAULTS)
        pretty_doc = {
            "version": 1,
            "generation": generation,
            "revision": 4,
            "values": pretty_values,
        }
        with open(path3, "w", encoding="utf-8") as fh:
            json.dump(pretty_doc, fh)
            fh.write("\n")
        pretty_bytes = open(path3, "rb").read()
        merge_file(path3)
        assert open(path3, "rb").read() == pretty_bytes

        path4 = os.path.join(root, "partial.json")
        with open(path4, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "version": 1,
                    "generation": generation,
                    "revision": 2,
                    "values": {KEYBINDS: encode_keybinds({"composer.dictate": ["alt+a"]})},
                },
                fh,
            )
        merge_file(path4)
        doc = json.loads(open(path4, encoding="utf-8").read())
        assert doc["revision"] == 3
        binds = json.loads(doc["values"][KEYBINDS])
        assert binds["composer.dictate"] == ["alt+a"]
        assert binds["session.prev"] == ["ctrl+shift+tab", "ctrl+pageup", "alt+h"]
        assert binds["session.next"] == ["ctrl+tab", "ctrl+pagedown", "alt+l"]
        assert binds["view.closeTab"] == ["alt+q"]
        assert binds["view.tabSlot.1"] == ["alt+1"]
        assert binds["profile.default"] == []
        assert binds["layout.editMode"] == []
        for left_alone in ("view.reopenTab", "session.newTab"):
            assert left_alone not in binds
        _assert_seeded(doc["values"])
        merge_file(path4)
        assert json.loads(open(path4, encoding="utf-8").read())["revision"] == 3

        # session.prev/next that only have Alt+H/L still get the default chords.
        path5 = os.path.join(root, "alt-only.json")
        with open(path5, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "version": 1,
                    "generation": generation,
                    "revision": 5,
                    "values": {
                        KEYBINDS: encode_keybinds(
                            {
                                "session.prev": ["alt+h"],
                                "session.next": ["alt+l"],
                                "composer.dictate": ["alt+a"],
                            }
                        )
                    },
                },
                fh,
            )
        merge_file(path5)
        doc = json.loads(open(path5, encoding="utf-8").read())
        assert doc["revision"] == 6
        binds = json.loads(doc["values"][KEYBINDS])
        assert binds["session.prev"] == ["ctrl+shift+tab", "ctrl+pageup", "alt+h"]
        assert binds["session.next"] == ["ctrl+tab", "ctrl+pagedown", "alt+l"]
        assert binds["composer.dictate"] == ["alt+a"]
        merge_file(path5)
        assert json.loads(open(path5, encoding="utf-8").read())["revision"] == 6

        # Keybinds already match, but missing defaults still seed without touching user keys.
        path6 = os.path.join(root, "seed-missing.json")
        seeded_binds = encode_keybinds(dict(OVERRIDES))
        with open(path6, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "version": 1,
                    "generation": generation,
                    "revision": 7,
                    "values": {
                        KEYBINDS: seeded_binds,
                        "hermes.desktop.showAllProfiles": "true",
                        "custom.keep": "yes",
                    },
                },
                fh,
            )
        merge_file(path6)
        doc = json.loads(open(path6, encoding="utf-8").read())
        assert doc["revision"] == 8
        assert doc["values"][KEYBINDS] == seeded_binds
        assert doc["values"]["hermes.desktop.showAllProfiles"] == "true"
        assert doc["values"]["custom.keep"] == "yes"
        assert doc["values"]["hermes.desktop.alwaysExternalLinks.v1"] == "true"
        assert doc["values"]["hermes-desktop-theme-v2"] == "nous-accent-66d9ef"
        seeded_bytes = open(path6, "rb").read()
        merge_file(path6)
        assert open(path6, "rb").read() == seeded_bytes
        assert json.loads(open(path6, encoding="utf-8").read())["revision"] == 8

        listed = os.path.join(root, "listed.json")
        with open(listed, "w", encoding="utf-8") as fh:
            json.dump({"version": 1, "revision": 1, "values": {KEYBINDS: "[]"}}, fh)
        listed_bytes = open(listed, "rb").read()
        try:
            merge_file(listed)
        except SystemExit:
            pass
        else:
            raise SystemExit("non-object keybinds should fail")
        assert open(listed, "rb").read() == listed_bytes

        bad = os.path.join(root, "bad.json")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("{")
        bad_bytes = open(bad, "rb").read()
        try:
            merge_file(bad)
        except SystemExit:
            pass
        else:
            raise SystemExit("invalid JSON should fail")
        assert open(bad, "rb").read() == bad_bytes
    finally:
        shutil.rmtree(root)
    print("ui-preferences: self-test ok")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) == 2:
        merge_file(sys.argv[1])
    else:
        raise SystemExit("usage: ui-preferences.py <ui-preferences.json>")
