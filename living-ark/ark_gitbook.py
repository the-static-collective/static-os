"""Read-only, incremental GitBook published-space snapshots for Living Ark.

Requires a locally configured GITBOOK_TOKEN. No credentials enter snapshots,
passports, logs, or the GitHub source repository.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.gitbook.com/v1"
ID = re.compile(r"^[A-Za-z0-9_-]+$")


def request(path, token, transport=None):
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("Invalid GitBook API path")
    req = urllib.request.Request(
        API + path, headers={"Authorization": "Bearer " + token,
                             "Accept": "application/json", "User-Agent": "Living-Ark/3.7"})
    if transport is None:
        transport = urllib.request.urlopen
    with transport(req, timeout=45) as response:
        data = response.read(24 * 1024 * 1024 + 1)
    if len(data) > 24 * 1024 * 1024:
        raise RuntimeError("GitBook response exceeded 24 MiB")
    return json.loads(data)


def paged(path, token, transport=None):
    items, page, cursors = [], None, set()
    while True:
        sep = "&" if "?" in path else "?"
        target = path + (sep + "page=" + urllib.parse.quote(page, safe="") if page else "")
        body = request(target, token, transport)
        if not isinstance(body, dict) or not isinstance(body.get("items"), list):
            raise RuntimeError("Unexpected GitBook pagination response")
        items.extend(body["items"])
        nxt = body.get("next")
        if not nxt:
            return items
        if not isinstance(nxt, dict) or not isinstance(nxt.get("page"), str):
            raise RuntimeError("Unexpected GitBook page cursor")
        page = nxt["page"]
        if page in cursors:
            raise RuntimeError("Repeated GitBook cursor")
        cursors.add(page)


def discover(token, transport=None):
    orgs = paged("/orgs?limit=100", token, transport)
    sources = []
    for org in orgs:
        org_id = org.get("id")
        if not isinstance(org_id, str) or not ID.fullmatch(org_id):
            raise RuntimeError("Invalid organization identifier")
        spaces = paged("/orgs/" + org_id + "/spaces?limit=100", token, transport)
        for space in spaces:
            space_id = space.get("id")
            if not isinstance(space_id, str) or not ID.fullmatch(space_id):
                raise RuntimeError("Invalid space identifier")
            sources.append((org_id, space_id))
    return sorted(set(sources))


def flatten(pages):
    result = []
    def visit(nodes, parent=None):
        for node in nodes:
            if not isinstance(node, dict) or not ID.fullmatch(str(node.get("id", ""))):
                raise RuntimeError("Invalid page identifier")
            result.append({"id": node["id"], "parent": parent, "path": node.get("path"),
                           "title": node.get("title"), "type": node.get("type"),
                           "documentId": node.get("documentId")})
            visit(node.get("pages") or [], node["id"])
    visit(pages)
    return result


def store_json(path, obj):
    raw = (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".partial")
    try:
        tmp.write_bytes(raw)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return hashlib.sha256(raw).hexdigest()


def snapshot(root, org_id, space_id, token, transport=None):
    if not ID.fullmatch(org_id) or not ID.fullmatch(space_id):
        raise ValueError("Invalid GitBook source ID")
    revision = request("/spaces/" + space_id + "/content", token, transport)
    rid = revision.get("id")
    if not isinstance(rid, str) or not ID.fullmatch(rid):
        raise RuntimeError("GitBook did not return a revision ID")
    pages = flatten(revision.get("pages", []))
    space_root = root / "GitBook" / org_id / space_id
    target = space_root / "revisions" / rid
    manifest_path = target / "manifest.json"
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if old.get("revision") == rid and old.get("complete") is True:
            for entry in old.get("documents", []):
                path = target / "documents" / (entry["id"] + ".json")
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                    raise RuntimeError("Existing GitBook snapshot is corrupt")
            return {"status": "OK", "revision": rid, "pages": len(pages),
                    "documents": len(old["documents"]), "unchanged": True}
    if target.exists():
        raise RuntimeError("Incomplete GitBook revision folder; inspect before retry")
    stage = space_root / "staging" / rid
    if stage.exists():
        raise RuntimeError("Incomplete GitBook staging folder; inspect before retry")
    stage.mkdir(parents=True, exist_ok=False)
    try:
        store_json(stage / "revision.json", revision)
        documents = []
        for page in pages:
            if page["type"] == "group":
                continue
            pid = page["id"]
            body = request("/spaces/" + space_id + "/content/page/" + pid, token, transport)
            digest = store_json(stage / "documents" / (pid + ".json"), body)
            documents.append({"id": pid, "sha256": digest})
        latest = request("/spaces/" + space_id + "/content", token, transport)
        if latest.get("id") != rid:
            raise RuntimeError("GitBook revision changed during capture; snapshot not committed")
        store_json(stage / "manifest.json",
                   {"schema": "living-ark.gitbook.v1", "organization": org_id,
                    "space": space_id, "revision": rid, "complete": True,
                    "page_count": len(pages), "documents": documents,
                    "limitations": ["published revision only", "uploaded asset bytes not exported",
                                    "draft change requests and comments not exported"]})
        target.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(target)
        store_json(space_root / "latest.json", {"revision": rid})
        return {"status": "OK", "revision": rid, "pages": len(pages),
                "documents": len(documents), "unchanged": False}
    except Exception:
        # Retain staging for diagnosis, never pretend that a partial capture succeeded.
        raise


def backup(root, token, slice_spec, selected, key, save):
    results = []
    for org, space in discover(token):
        source = org + "/" + space
        if not selected(key("GitBook", source), slice_spec):
            continue
        try:
            detail = snapshot(root, org, space, token)
            detail.update(provider="GitBook", repository=source)
        except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
            detail = {"provider": "GitBook", "repository": source,
                      "status": "FAILED", "note": type(exc).__name__ + ": " + str(exc)}
        results.append(detail)
        save(detail)
    return results
