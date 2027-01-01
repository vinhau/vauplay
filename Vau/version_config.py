import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION_FILE = os.path.join(BASE_DIR, "version.json")


def get_version() -> tuple[str, int]:
    with open(VERSION_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return str(data["versionName"]), int(data["versionCode"])


def bump_version() -> tuple[str, int]:
    name, code = get_version()
    parts = [int(x) for x in name.split(".")]
    while len(parts) < 3:
        parts.append(0)
    parts[-1] += 1
    new_name = ".".join(str(x) for x in parts)
    new_code = parts[0] * 10000 + parts[1] * 100 + parts[2]
    if new_code <= code:
        new_code = code + 1
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        json.dump({"versionName": new_name, "versionCode": new_code}, f, indent=2)
        f.write("\n")
    return new_name, new_code
