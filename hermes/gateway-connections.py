#!/usr/bin/env python3
"""Point Hermes Desktop at the hub in gateway-connections.json.

Creates a v2 registry with This device plus the hub remote when the file is
missing. An existing file keeps other connections, tokens, headers, and extra
top-level fields. A remote or cloud entry whose URL matches after stripping
trailing slashes is reused, including its id and label. primary, lastUsed, and
launchMode primary are set to that hub entry. A file that already has this
shape is not rewritten, so revision stays put.
"""

import json
import os
import sys
import tempfile

HUB_ID = "homelab"
HUB_LABEL = "Homelab"
LOCAL_ENTRY = {"id": "local", "kind": "local", "label": "This device"}


def normalize_url(url):
    return str(url or "").strip().rstrip("/")


def next_revision(rev):
    if isinstance(rev, bool) or rev is None:
        return 1
    if isinstance(rev, int):
        return rev + 1
    if isinstance(rev, str) and rev.isdigit():
        return int(rev) + 1
    return 1


def atomic_write(path, doc):
    directory = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".gateway-connections.", suffix=".tmp")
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


def unique_id(base, taken):
    if base not in taken and base != "local":
        return base
    n = 2
    while True:
        candidate = f"{base}-{n}"
        if candidate not in taken and candidate != "local":
            return candidate
        n += 1


def unique_label(base, taken):
    used = {str(label or "").strip().lower() for label in taken}
    if base.strip().lower() not in used:
        return base
    n = 2
    while True:
        candidate = f"{base} {n}"
        if candidate.strip().lower() not in used:
            return candidate
        n += 1


def hub_entry(url, connections):
    taken_ids = []
    taken_labels = []
    for item in connections:
        if isinstance(item, dict):
            taken_ids.append(str(item.get("id") or ""))
            taken_labels.append(item.get("label"))
    return {
        "id": unique_id(HUB_ID, taken_ids),
        "kind": "remote",
        "label": unique_label(HUB_LABEL, taken_labels),
        "url": url,
        "authMode": "oauth",
    }


def find_hub(connections, url):
    want = normalize_url(url)
    for item in connections:
        if not isinstance(item, dict):
            continue
        if item.get("kind") not in ("remote", "cloud"):
            continue
        if normalize_url(item.get("url")) == want:
            return item
    return None


def ensure_local(connections):
    for item in connections:
        if isinstance(item, dict) and item.get("kind") == "local":
            return False
    connections.insert(0, dict(LOCAL_ENTRY))
    return True


def merge_doc(doc, url):
    """Return (doc, changed). Mutates doc in place."""
    changed = False
    if doc.get("version") != 2:
        doc["version"] = 2
        changed = True

    connections = doc.get("connections")
    if connections is None:
        connections = []
        doc["connections"] = connections
        changed = True
    if not isinstance(connections, list):
        raise SystemExit("hermes-desktop: connections is not an array")

    if ensure_local(connections):
        changed = True

    hub = find_hub(connections, url)
    if hub is None:
        hub = hub_entry(url, connections)
        connections.append(hub)
        changed = True

    hub_id = hub.get("id")
    if not hub_id:
        raise SystemExit("hermes-desktop: hub connection is missing an id")

    if doc.get("primary") != hub_id:
        doc["primary"] = hub_id
        changed = True
    if doc.get("lastUsed") != hub_id:
        doc["lastUsed"] = hub_id
        changed = True
    if doc.get("launchMode") != "primary":
        doc["launchMode"] = "primary"
        changed = True
    return doc, changed


def merge_file(path, url):
    url = normalize_url(url)
    if not url:
        raise SystemExit("hermes-desktop: desktop hub URL is empty")

    directory = os.path.dirname(path) or "."
    os.makedirs(directory, mode=0o700, exist_ok=True)
    created = not os.path.isfile(path)
    if created:
        doc = {
            "version": 2,
            "primary": "local",
            "launchMode": "primary",
            "lastUsed": "local",
            "connections": [dict(LOCAL_ENTRY)],
            "revision": 1,
        }
    else:
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"hermes-desktop: {path} is not JSON ({exc})") from exc
        if not isinstance(doc, dict):
            raise SystemExit(f"hermes-desktop: {path} is not a JSON object")

    doc, changed = merge_doc(doc, url)
    if not created and not changed:
        print("hermes-desktop: hub connection already set")
        return

    if created:
        doc["revision"] = 1
    else:
        doc["revision"] = next_revision(doc.get("revision"))
    atomic_write(path, doc)
    print("hermes-desktop: hub connection created" if created else "hermes-desktop: hub connection updated")


def _self_test():
    import shutil

    url = "https://hermes.pufferfish-cod.ts.net"
    root = tempfile.mkdtemp(prefix="hermes-gw-conn-")
    try:
        path = os.path.join(root, "gateway-connections.json")
        merge_file(path, url + "/")
        with open(path, encoding="utf-8") as fh:
            first = fh.read()
        doc = json.loads(first)
        assert doc["version"] == 2
        assert doc["revision"] == 1
        assert doc["primary"] == HUB_ID
        assert doc["lastUsed"] == HUB_ID
        assert doc["launchMode"] == "primary"
        assert doc["connections"][0] == LOCAL_ENTRY
        assert doc["connections"][1] == {
            "id": HUB_ID,
            "kind": "remote",
            "label": HUB_LABEL,
            "url": url,
            "authMode": "oauth",
        }
        assert oct(os.stat(path).st_mode & 0o777) == "0o600"

        merge_file(path, url)
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == first

        existing = {
            "version": 2,
            "primary": "local",
            "launchMode": "last-used",
            "lastUsed": "local",
            "revision": 9,
            "importedFrom": {"/tmp/Hermes": {"at": 1}},
            "quarantined": [{"reason": "bad", "entry": {"id": "x"}}],
            "disconnectedCloudMachines": [{"id": "cloud-1"}],
            "extra": True,
            "connections": [
                dict(LOCAL_ENTRY),
                {
                    "id": "office",
                    "kind": "remote",
                    "label": "Office",
                    "url": "https://office.example",
                    "authMode": "token",
                    "token": {"encoding": "plain", "value": "secret"},
                    "headers": {"X-Access": {"encoding": "plain", "value": "hdr"}},
                },
            ],
        }
        path2 = os.path.join(root, "existing.json")
        with open(path2, "w", encoding="utf-8") as fh:
            json.dump(existing, fh)
        before = open(path2, encoding="utf-8").read()
        merge_file(path2, url)
        doc = json.loads(open(path2, encoding="utf-8").read())
        assert doc["revision"] == 10
        assert doc["primary"] == HUB_ID
        assert doc["lastUsed"] == HUB_ID
        assert doc["launchMode"] == "primary"
        assert doc["importedFrom"] == {"/tmp/Hermes": {"at": 1}}
        assert doc["quarantined"] == [{"reason": "bad", "entry": {"id": "x"}}]
        assert doc["disconnectedCloudMachines"] == [{"id": "cloud-1"}]
        assert doc["extra"] is True
        office = next(c for c in doc["connections"] if c["id"] == "office")
        assert office["token"] == {"encoding": "plain", "value": "secret"}
        assert office["headers"] == {"X-Access": {"encoding": "plain", "value": "hdr"}}
        hub = next(c for c in doc["connections"] if c["id"] == HUB_ID)
        assert hub["url"] == url
        assert hub["authMode"] == "oauth"
        second = open(path2, encoding="utf-8").read()
        merge_file(path2, url + "/")
        assert open(path2, encoding="utf-8").read() == second
        assert before != second

        matched = {
            "version": 2,
            "primary": "local",
            "launchMode": "primary",
            "lastUsed": "local",
            "revision": 4,
            "connections": [
                dict(LOCAL_ENTRY),
                {
                    "id": "home-hub",
                    "kind": "remote",
                    "label": "Home hub",
                    "url": url + "/",
                    "authMode": "oauth",
                    "token": {"encoding": "plain", "value": "keep"},
                },
            ],
        }
        path3 = os.path.join(root, "matched.json")
        with open(path3, "w", encoding="utf-8") as fh:
            json.dump(matched, fh)
        merge_file(path3, url)
        doc = json.loads(open(path3, encoding="utf-8").read())
        assert doc["revision"] == 5
        assert doc["primary"] == "home-hub"
        assert doc["lastUsed"] == "home-hub"
        hubs = [c for c in doc["connections"] if normalize_url(c.get("url")) == url]
        assert len(hubs) == 1
        assert hubs[0]["id"] == "home-hub"
        assert hubs[0]["label"] == "Home hub"
        assert hubs[0]["url"] == url + "/"
        assert hubs[0]["token"] == {"encoding": "plain", "value": "keep"}
        matched_bytes = open(path3, "rb").read()
        merge_file(path3, url)
        assert open(path3, "rb").read() == matched_bytes

        collision = {
            "version": 2,
            "primary": "local",
            "launchMode": "primary",
            "lastUsed": "local",
            "revision": 2,
            "connections": [
                dict(LOCAL_ENTRY),
                {
                    "id": HUB_ID,
                    "kind": "remote",
                    "label": HUB_LABEL,
                    "url": "https://other.example",
                    "authMode": "oauth",
                },
            ],
        }
        path4 = os.path.join(root, "collision.json")
        with open(path4, "w", encoding="utf-8") as fh:
            json.dump(collision, fh)
        merge_file(path4, url)
        doc = json.loads(open(path4, encoding="utf-8").read())
        assert doc["primary"] == "homelab-2"
        added = next(c for c in doc["connections"] if c["id"] == "homelab-2")
        assert added["label"] == "Homelab 2"
        assert added["url"] == url
        other = next(c for c in doc["connections"] if c["id"] == HUB_ID)
        assert other["url"] == "https://other.example"

        missing_local = {
            "version": 2,
            "primary": "office",
            "launchMode": "primary",
            "lastUsed": "office",
            "revision": 3,
            "connections": [
                {
                    "id": "office",
                    "kind": "remote",
                    "label": "Office",
                    "url": "https://office.example",
                    "authMode": "oauth",
                }
            ],
        }
        path5 = os.path.join(root, "missing-local.json")
        with open(path5, "w", encoding="utf-8") as fh:
            json.dump(missing_local, fh)
        merge_file(path5, url)
        doc = json.loads(open(path5, encoding="utf-8").read())
        assert doc["connections"][0] == LOCAL_ENTRY
        assert doc["primary"] == HUB_ID
        assert any(c.get("id") == "office" for c in doc["connections"])

        listed = os.path.join(root, "listed.json")
        with open(listed, "w", encoding="utf-8") as fh:
            json.dump({"version": 2, "revision": 1, "connections": {}}, fh)
        listed_bytes = open(listed, "rb").read()
        try:
            merge_file(listed, url)
        except SystemExit:
            pass
        else:
            raise SystemExit("non-array connections should fail")
        assert open(listed, "rb").read() == listed_bytes

        bad = os.path.join(root, "bad.json")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("{")
        bad_bytes = open(bad, "rb").read()
        try:
            merge_file(bad, url)
        except SystemExit:
            pass
        else:
            raise SystemExit("invalid JSON should fail")
        assert open(bad, "rb").read() == bad_bytes

        try:
            merge_file(os.path.join(root, "empty-url.json"), " / ")
        except SystemExit:
            pass
        else:
            raise SystemExit("empty URL should fail")
    finally:
        shutil.rmtree(root)
    print("gateway-connections: self-test ok")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) == 3:
        merge_file(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit("usage: gateway-connections.py <gateway-connections.json> <desktop-url>")
