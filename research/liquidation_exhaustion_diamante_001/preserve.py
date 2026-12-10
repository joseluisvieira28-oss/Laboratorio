import concurrent.futures
import hashlib
import json
import os
import subprocess
from pathlib import Path

REPO = os.environ["GITHUB_REPOSITORY"]
TAG = "evidence-cpi-af009-led001-2026-12-10"
INV = Path(__file__).with_name("source_artifacts.json")
DEST = Path("release-assets")


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def archive(item):
    target = DEST / item["name"]
    url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{item['id']}/zip"
    env = os.environ | {"ARTIFACT_AUTH": "Authorization: Bearer " + os.environ["GH_TOKEN"]}
    curl = ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
            "--max-time", "420", "--output", str(target), "--config", "-", url]
    subprocess.run(curl, input='header = "' + env["ARTIFACT_AUTH"] + '"\n', text=True, check=True)
    with target.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if target.stat().st_size != item["bytes"] or digest != item["sha256"]:
        raise ValueError("Artifact integrity mismatch: " + item["name"])
    print(json.dumps(item), flush=True)
    return target


def main():
    DEST.mkdir(exist_ok=True)
    inventory = json.loads(INV.read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        paths = list(pool.map(archive, inventory))
    url = gh("release", "create", TAG, "--draft", "--target", os.environ["GITHUB_SHA"],
             "--title", "Research evidence archive | CPI and Aggressor Flow",
             "--notes", "Checksummed Actions ZIPs for draft research. Public market data. Research only.")
    print("Draft archive:", url, flush=True)
    gh("release", "upload", TAG, *map(str, paths), str(INV))
    release_id = url.rstrip("/").rsplit("/", 1)[-1]
    if not release_id.isdigit():
        matches = json.loads(gh("api", f"repos/{REPO}/releases?per_page=100"))
        release_id = next(str(r["id"]) for r in matches if r["tag_name"] == TAG)
    release = json.loads(gh("api", f"repos/{REPO}/releases/{release_id}"))
    assert release["draft"]
    assets = {asset["name"]: asset for asset in release["assets"]}
    for item in inventory:
        asset = assets[item["name"]]
        if asset["size"] != item["bytes"] or asset.get("digest") != "sha256:" + item["sha256"]:
            raise ValueError("Hosted asset integrity mismatch: " + item["name"])
    print(json.dumps({"verified_assets": len(inventory), "bytes": sum(x["bytes"] for x in inventory),
                      "release_id": release["id"], "url": release["html_url"], "draft": release["draft"]}), flush=True)


if __name__ == "__main__":
    main()
