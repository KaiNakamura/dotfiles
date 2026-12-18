#!/usr/bin/env python3
"""Merge Hermes Desktop keybinds into ui-preferences.json.

values["hermes.desktop.keybinds"] is a JSON object encoded as a string.
Other values and other keybind overrides are kept. A file that already has
these chords is not rewritten, so revision stays put.
"""

import json
import os
import secrets
import sys
import tempfile

KEYBINDS = "hermes.desktop.keybinds"

# Approved overrides. layout.editMode, view.reopenTab, and session.newTab
# are left as the user (or Hermes) set them. Each listed action's chord
# array is replaced as a whole, so session.prev/next keep the Hermes
# defaults (Ctrl+Shift+Tab / Ctrl+Tab and Ctrl+PageUp / Ctrl+PageDown)
# and add Alt+H / Alt+L.
OVERRIDES = {
    "composer.dictate": ["alt+a"],
    "session.prev": ["ctrl+shift+tab", "ctrl+pageup", "alt+h"],
    "session.next": ["ctrl+tab", "ctrl+pagedown", "alt+l"],
    "view.closeTab": ["alt+q"],
    # Ctrl+D switches to the default profile; unbound so it can't fire by mistake.
    "profile.default": [],
}
for _slot in range(1, 10):
    OVERRIDES[f"view.tabSlot.{_slot}"] = [f"alt+{_slot}"]


def encode_keybinds(binds):
    return json.dumps(binds, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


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

    binds, changed = merge_keybinds(load_keybinds(values.get(KEYBINDS)))
    if not created and not changed:
        print("hermes-desktop: keybinds already set")
        return

    values[KEYBINDS] = encode_keybinds(binds)
    if not created:
        doc["revision"] = next_revision(doc.get("revision"))
    atomic_write(path, doc)
    print("hermes-desktop: keybinds created" if created else "hermes-desktop: keybinds updated")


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
        for left_alone in ("layout.editMode", "view.reopenTab", "session.newTab"):
            assert left_alone not in binds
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
                "hermes.desktop.keybinds": json.dumps(
                    {
                        "layout.editMode": [],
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

        # Same chords, different JSON spacing: do not rewrite.
        pretty = json.dumps(binds, indent=4)
        path3 = os.path.join(root, "pretty.json")
        pretty_doc = {
            "version": 1,
            "generation": generation,
            "revision": 4,
            "values": {KEYBINDS: pretty, "other": 1},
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
        for left_alone in ("layout.editMode", "view.reopenTab", "session.newTab"):
            assert left_alone not in binds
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
