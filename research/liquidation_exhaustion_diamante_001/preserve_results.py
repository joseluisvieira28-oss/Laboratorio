import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path("results-archive")
REPO = os.environ["GITHUB_REPOSITORY"]
RELEASE = "477072940"
TAG = "evidence-cpi-af009-led001-2026-12-10"


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def main():
    ROOT.mkdir(exist_ok=True)
    inventory = []
    for run, prefix, expected in ((48609558975, "led001-source-", 1),
                                  (48610040586, "led001-shard-", 16),
                                  (48610413888, "led001-economic-evidence-final", 1)):
        items = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run}/artifacts?per_page=100"))["artifacts"]
        selected = [x for x in items if x["name"].startswith(prefix) and not x["expired"]]
        if len(selected) != expected:
            raise ValueError(f"Run {run} lacks expected artifact count: {len(selected)} versus {expected}")
        for item in selected:
            path = ROOT / (item["name"] + ".zip")
            url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{item['id']}/zip"
            auth = 'header = "Authorization: Bearer ' + os.environ["GH_TOKEN"] + '"\n'
            subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "100",
                            "--config", "-", "-o", str(path), url], input=auth, text=True, check=True)
            with path.open("rb") as handle:
                digest = "sha256:" + hashlib.file_digest(handle, "sha256").hexdigest()
            if digest != item["digest"] or path.stat().st_size != item["size_in_bytes"]:
                raise ValueError("Unverified original bytes " + item["name"])
            inventory.append({"artifact_id": item["id"], "name": path.name, "run": run,
                              "digest": digest, "bytes": path.stat().st_size})
    manifest = ROOT / "led001-economic-artifact-manifest.json"
    manifest.write_text(json.dumps(inventory, indent=2))
    paths = [str(ROOT / x["name"]) for x in inventory]
    gh("release", "upload", TAG, *paths, str(manifest))
    release = json.loads(gh("api", f"repos/{REPO}/releases/{RELEASE}"))
    assets = {asset["name"]: asset for asset in release["assets"]}
    assert release["draft"]
    for item in inventory:
        record = assets[item["name"]]
        assert record["digest"] == item["digest"] and record["size"] == item["bytes"]
    print(json.dumps({"verified_economic_assets": len(inventory), "url": release["html_url"]}), flush=True)


if __name__ == "__main__":
    main()
