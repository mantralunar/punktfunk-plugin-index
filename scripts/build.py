#!/usr/bin/env python3
"""Generate a static npm-compatible package registry and Punktfunk index."""
import argparse
import base64
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tarfile
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
NAME = "@mantralunar/plugin-appimage"

def digest(kind, data):
    return base64.b64encode(hashlib.new(kind, data).digest()).decode("ascii")

def version_key(v):
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", v):
        raise ValueError("Only stable MAJOR.MINOR.PATCH versions supported: " + v)
    return tuple(map(int, v.split(".")))

def put_json(file, obj):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")

def release_date(archive, version, overrides):
    """Use a prior explicit review date or the date the maintainer added the archive."""
    if version in overrides:
        date = overrides[version]
        if not isinstance(date, str) or datetime.date.fromisoformat(date).isoformat() != date:
            raise ValueError(f"Invalid release date for {version}")
        return date
    relative = archive.relative_to(ROOT).as_posix()
    history = subprocess.run(
        ["git", "log", "--full-history", "--reverse", "--diff-filter=A",
         "--format=%cI", "--", relative],
        cwd=ROOT, capture_output=True, text=True, check=False)
    if history.returncode or not history.stdout.strip():
        raise ValueError(
            f"No Git addition date for {relative}; commit the new archive and use a full checkout "
            "(or supply an explicit date in release-reviews.json).")
    first_commit = datetime.datetime.fromisoformat(history.stdout.splitlines()[0])
    return first_commit.astimezone(datetime.timezone.utc).date().isoformat()


def build(base, out):
    base = base.rstrip("/") + "/"
    url = urlsplit(base)
    if not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("Invalid base URL")
    if url.scheme != "https" and not (url.scheme == "http" and url.hostname in ("127.0.0.1","localhost")):
        raise ValueError("HTTPS required, except local testing")
    if out.exists():
        raise ValueError("Output directory must not already exist")
    overrides_file = ROOT/"release-reviews.json"
    overrides = json.loads(overrides_file.read_text()) if overrides_file.exists() else {}
    if not isinstance(overrides, dict):
        raise ValueError("release-reviews.json must be a version-to-date object")
    reviews = {}
    manifests = {}
    for archive in sorted((ROOT/"packages").glob("*.tgz")):
        raw = archive.read_bytes()
        with tarfile.open(archive, "r:gz") as tf:
            info = tf.getmember("package/package.json")
            if not info.isfile() or info.size > 1024*1024:
                raise ValueError("Invalid manifest")
            m = json.load(tf.extractfile(info))
            if m.get("name") != NAME or m.get("punktfunk", {}).get("id") != "appimage":
                raise ValueError("Unexpected package identity")
            v = m["version"]
            version_key(v)
            if archive.name != f"mantralunar-plugin-appimage-{v}.tgz" or v in manifests:
                raise ValueError("Unexpected archive filename or duplicate version")
            for dep in m.get("dependencies", {}):
                if f"package/node_modules/{dep}/package.json" not in tf.getnames():
                    raise ValueError(f"Runtime dependency not bundled: {dep}")
        dest = out/"tarballs"/archive.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive, dest)
        m["dist"] = {"tarball": base+"tarballs/"+archive.name,
                     "integrity": "sha512-"+digest("sha512",raw),
                     "shasum": hashlib.sha1(raw).hexdigest()}
        reviews[v] = release_date(archive, v, overrides)
        manifests[v] = m
    if not manifests:
        raise ValueError("No packages found")
    latest = max(manifests, key=version_key)
    m = manifests[latest]
    reviewed = reviews[latest]
    packument = {"_id": NAME, "name": NAME, "description": m["description"],
                 "dist-tags": {"latest": latest}, "versions": manifests}
    # Standard npm scoped packument request is /@scope%2fpackage.
    # A static server must percent-decode the path to this extensionless file.
    put_json(out/"registry"/"@mantralunar"/"plugin-appimage", packument)
    now = datetime.datetime.now(datetime.timezone.utc)
    index = {"schema": 1, "name": "MantraLunar", "generated": now.isoformat(timespec="seconds").replace("+00:00","Z"),
             "plugins": [{"id":"appimage","pkg":NAME,"registry":base+"registry/",
                 "title":"AppImage","description":"Imports AppImage games using embedded AppStream metadata and artwork.",
                 "icon":"package","author":"MantraLunar","homepage":base,"license":m.get("license","MIT"),
                 "version":latest,"integrity":m["dist"]["integrity"],"platforms":["linux"],
                 "categories":["library"],"minHost":"0.49.0",
                 "verification":{"reviewedAt":reviewed}}],
             "security":[]}
    put_json(out/"v1"/"index.json", index)
    # Generated on every build; no bot commits or extra repository permissions.
    put_json(out/"release-reviews.json", {
        v: reviews[v] for v in sorted(reviews, key=version_key)
    })
    (out/".nojekyll").touch()
    (out/"index.html").write_text('<!doctype html><meta charset="utf-8"><title>MantraLunar plugin catalogue</title><h1>MantraLunar plugin catalogue</h1><p>Experimental static registry. Add <a href="v1/index.json">v1/index.json</a> to Punktfunk.</p>', encoding="utf-8")
    print("Published metadata for", NAME, latest, "at", base)

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base-url",required=True)
    p.add_argument("--output",type=pathlib.Path,required=True)
    a=p.parse_args()
    build(a.base_url,a.output)
