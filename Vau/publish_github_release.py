import base64
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "vinhau/vauplay"
TAG = "v1.3.5"
VER_NAME = "1.3.5"
VER_CODE = 10305
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APK_PATH = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.5_VIP.apk")
ASSET_NAME = "VauPlayAuto_v1.3.5_VIP.apk"

NOTES = (
    "VauPlay Auto v1.3.5 VIP:\n"
    "- Doi nut Apps 9 cham tren dock bang lai Ban do (MAP_HUD) thanh nut Quay lai (←, goi VauPlayVip3State.backAction()).\n"
    "- Tang kich thuoc nut dock ben bang lai Ban do (PodActionTile): o nut 34dp -> 40dp, icon 20dp -> 24dp."
)


def get_token() -> str:
    cred_out = subprocess.check_output(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n",
        text=True,
    )
    for line in cred_out.splitlines():
        if line.startswith("password="):
            tok = line.split("=", 1)[1].strip()
            if tok:
                return tok
    raise RuntimeError("No GitHub credential found via git credential fill")


def gh_req(token: str, method: str, url: str, data: bytes | None = None, content_type: str = "application/json"):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "VauPlayAuto-Release",
    }
    if data is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            body = r.read()
            return r.status, json.loads(body.decode("utf-8")) if body else {}
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} {method} {url}: {err[:400]}")


def main() -> None:
    token = get_token()
    apk_bytes = open(APK_PATH, "rb").read()
    apk_size = len(apk_bytes)
    apk_sha = hashlib.sha256(apk_bytes).hexdigest()

    # 1. Get or create release
    try:
        _, rel = gh_req(token, "GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
        print(f"[*] Found existing release {TAG} (id={rel['id']})")
    except RuntimeError:
        payload = json.dumps({
            "tag_name": TAG,
            "target_commitish": "main",
            "name": f"VauPlay Auto {TAG} VIP",
            "body": NOTES,
            "draft": False,
            "prerelease": False,
        }).encode("utf-8")
        _, rel = gh_req(token, "POST", f"https://api.github.com/repos/{REPO}/releases", payload)
        print(f"[+] Created release {TAG} (id={rel['id']})")

    for a in rel.get("assets", []):
        if a.get("name") == ASSET_NAME:
            gh_req(token, "DELETE", f"https://api.github.com/repos/{REPO}/releases/assets/{a['id']}")
            print(f"[*] Removed previous asset {ASSET_NAME}")

    # 2. Upload APK asset
    upload_url = rel["upload_url"].split("{", 1)[0] + f"?name={ASSET_NAME}"
    status, asset = gh_req(token, "POST", upload_url, apk_bytes, content_type="application/vnd.android.package-archive")
    dl_url = asset["browser_download_url"]
    print(f"[+] Uploaded {ASSET_NAME}: {asset['size']:,} bytes (HTTP {status})")
    print(f"    Download URL: {dl_url}")

    # 3. Update main/update.json
    _, cur = gh_req(token, "GET", f"https://api.github.com/repos/{REPO}/contents/update.json?ref=main")
    new_json_obj = {
        "versionCode": VER_CODE,
        "versionName": VER_NAME,
        "apkUrl": dl_url,
        "sha256": apk_sha,
        "size": apk_size,
        "notes": NOTES,
    }
    new_json_str = json.dumps(new_json_obj, indent=2, ensure_ascii=False) + "\n"
    commit_payload = json.dumps({
        "message": f"chore(ota): bump update.json to {TAG}",
        "content": base64.b64encode(new_json_str.encode("utf-8")).decode("ascii"),
        "sha": cur["sha"],
        "branch": "main",
    }).encode("utf-8")
    _, commit_res = gh_req(token, "PUT", f"https://api.github.com/repos/{REPO}/contents/update.json", commit_payload)
    print(f"[+] Updated main/update.json -> commit {commit_res['commit']['sha']}")
    print(f"    Release URL: {rel['html_url']}")
    print(f"    SHA256: {apk_sha}")


if __name__ == "__main__":
    main()
