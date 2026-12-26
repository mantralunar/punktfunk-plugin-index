#!/usr/bin/env python3
"""Verify the exact catalogue pin, registry lookup, and actual package install."""
import argparse, base64, hashlib, json, os, pathlib, subprocess, tempfile, urllib.request
from build import ROOT, version_key

def fetch(url):
    with urllib.request.urlopen(url,timeout=45) as r:
        return r.read()

def smoke(base, installer):
    base=base.rstrip("/")+"/"
    idx=json.loads(fetch(base+"v1/index.json"))
    p=idx["plugins"][0]
    name,version,registry=p["pkg"],p["version"],p["registry"]
    expected=max((a.name.removeprefix("mantralunar-plugin-appimage-").removesuffix(".tgz") for a in (ROOT/"packages").glob("*.tgz")),key=version_key)
    assert version==expected, f"Stale deployment: expected {expected}, got {version}"
    assert registry==base+"registry/", f"Unexpected registry URL: {registry}"
    assert name=="@mantralunar/plugin-appimage"
    # Exercise the encoded scope lookup, not just the decoded file URL.
    pack=json.loads(fetch(registry+name.replace("/","%2f")))
    dist=pack["versions"][version]["dist"]
    assert dist["tarball"]==base+f"tarballs/mantralunar-plugin-appimage-{version}.tgz"
    blob=fetch(dist["tarball"])
    assert blob==(ROOT/"packages"/f"mantralunar-plugin-appimage-{version}.tgz").read_bytes(),"Served bytes differ from checked-in release"
    actual="sha512-"+base64.b64encode(hashlib.sha512(blob).digest()).decode()
    assert actual==p["integrity"]==dist["integrity"],"Integrity mismatch"
    assert hashlib.sha1(blob).hexdigest()==dist["shasum"],"SHA1 mismatch"
    with tempfile.TemporaryDirectory(prefix="pf-registry-smoke-") as tmp:
        folder=pathlib.Path(tmp)
        (folder/"package.json").write_text(json.dumps({"name":"registry-smoke","version":"1.0.0","private":True}))
        # Match Punktfunk's Bun scope routing. The static catalogue serves only
        # @mantralunar; dependencies retain their normal upstream registries.
        upstream="https://git.unom.io/api/packages/unom/npm/"
        if installer=="bun":
            (folder/"bunfig.toml").write_text(
                '[install]\nregistry = "https://registry.npmjs.org/"\n'
                '[install.scopes]\n'
                f'"@punktfunk" = {json.dumps(upstream)}\n'
                f'"@mantralunar" = {json.dumps(registry)}\n')
        else:
            (folder/".npmrc").write_text(
                f"registry=https://registry.npmjs.org/\n@punktfunk:registry={upstream}\n"
                f"@mantralunar:registry={registry}\n")
        env={**os.environ,"npm_config_cache":str(folder/"npm-cache"),"BUN_INSTALL_CACHE_DIR":str(folder/"bun-cache")}
        cmd=([installer,"install","--ignore-scripts","--no-audit","--no-fund",f"{name}@{version}"] if installer=="npm" else
             [installer,"add","--ignore-scripts",f"{name}@{version}"])
        subprocess.run(cmd,cwd=folder,env=env,check=True,timeout=180)
        installed=folder/"node_modules"/name
        manifest=json.loads((installed/"package.json").read_text())
        assert manifest["version"]==version
        assert manifest["punktfunk"]["id"]==p["id"]
        for dep in manifest["dependencies"]:
            assert (installed/"node_modules"/dep/"package.json").is_file() or (folder/"node_modules"/dep/"package.json").is_file(), f"Dependency missing: {dep}"
    print(f"PASS: {installer} installed {name}@{version} using static registry; hash matches")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base-url",required=True)
    p.add_argument("--installer",choices=["npm","bun"],default="npm")
    a=p.parse_args()
    smoke(a.base_url,a.installer)
