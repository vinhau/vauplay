import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_MOD_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.1_VIP_mod.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.13_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1113")
SMALI4_DIR = os.path.join(BASE_DIR, "build_v111", "smali4")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

NEW_VER_NAME = "1.1.13"
NEW_VER_CODE = 10113
NEW_VER_CODE_HEX = hex(NEW_VER_CODE)

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
AAPT2_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"


def run_step(cmd: list[str], label: str) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[!] {label} FAILED ({res.returncode}):")
        if res.stdout:
            print("STDOUT:\n", res.stdout)
        if res.stderr:
            print("STDERR:\n", res.stderr)
        sys.exit(1)
    return res


def main() -> None:
    assert os.path.isfile(SRC_MOD_APK), f"Missing {SRC_MOD_APK}"
    assert os.path.isdir(SMALI4_DIR), f"Missing {SMALI4_DIR}"

    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    # 1. Decode with apktool to bump versionCode / versionName in AndroidManifest.xml only
    dec_dir = os.path.join(WORK_DIR, "decoded")
    rebuilt_res_apk = os.path.join(WORK_DIR, "rebuilt_res.apk")
    print("[*] Decoding APK manifest via apktool -s...")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_MOD_APK, "-o", dec_dir], "apktool decode")

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml_new, n1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml_new, n2 = re.subn(r"versionName:\s*'?[\d\.]+'?", f"versionName: {NEW_VER_NAME}", yml_new)
    assert n1 == 1 and n2 == 1, f"Failed to update apktool.yml (n1={n1}, n2={n2})"
    open(yml_path, "w", encoding="utf-8").write(yml_new)

    print(f"[*] Rebuilding AndroidManifest.xml for v{NEW_VER_NAME} ({NEW_VER_CODE})...")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", rebuilt_res_apk], "apktool build")

    with zipfile.ZipFile(rebuilt_res_apk, "r") as zr:
        new_manifest = zr.read("AndroidManifest.xml")

    # 2. Bump BuildConfig.smali in build_v111\smali4 and reassemble classes4.dex
    bc_path = os.path.join(SMALI4_DIR, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc_new, c1 = re.subn(
        r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+",
        f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}",
        bc,
    )
    bc_new, c2 = re.subn(
        r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"',
        f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"',
        bc_new,
    )
    assert c1 == 1 and c2 == 1, f"Failed to update BuildConfig.smali (c1={c1}, c2={c2})"
    open(bc_path, "w", encoding="utf-8").write(bc_new)

    patched_dex = os.path.join(WORK_DIR, "classes4.dex")
    print("[*] Reassembling classes4.dex with bumped BuildConfig...")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", SMALI4_DIR, "-o", patched_dex], "smali assemble")
    run_step([DEXDUMP_EXE, "-c", patched_dex], "dexdump -c")

    # 3. Repackage verbatim from verified VauPlayAuto_v1.1.1_VIP_mod.apk
    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    if os.path.exists(OUT_APK):
        os.remove(OUT_APK)

    print("[*] Repackaging APK verbatim with new AndroidManifest.xml + classes4.dex...")
    with zipfile.ZipFile(SRC_MOD_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC", ".MF")):
                continue
            if name == "AndroidManifest.xml":
                zi = zipfile.ZipInfo(name)
                zi.compress_type = info.compress_type
                zi.date_time = info.date_time
                zout.writestr(zi, new_manifest, compress_type=info.compress_type)
                continue
            if name == "classes4.dex":
                zi = zipfile.ZipInfo(name)
                zi.compress_type = info.compress_type
                zi.date_time = info.date_time
                with open(patched_dex, "rb") as f:
                    zout.writestr(zi, f.read(), compress_type=info.compress_type)
                continue
            data = zin.read(name)
            zi = zipfile.ZipInfo(name)
            zi.compress_type = info.compress_type
            zi.date_time = info.date_time
            zi.external_attr = info.external_attr
            zout.writestr(zi, data, compress_type=info.compress_type)

    print("[*] Aligning (zipalign -P 16 4)...")
    run_step([ZIPALIGN_EXE, "-f", "-P", "16", "4", unsigned_apk, aligned_apk], "zipalign")

    print("[*] Signing (v1 + v2 + v3)...")
    run_step(
        [
            APKSIGNER_BAT,
            "sign",
            "--ks", KEYSTORE,
            "--ks-pass", f"pass:{KEY_PASS}",
            "--ks-key-alias", KEY_ALIAS,
            "--key-pass", f"pass:{KEY_PASS}",
            "--v1-signing-enabled", "true",
            "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true",
            "--out", OUT_APK,
            aligned_apk,
        ],
        "apksigner sign",
    )

    print("[*] Verifying...")
    run_step([ZIPALIGN_EXE, "-c", "-P", "16", "4", OUT_APK], "zipalign verify")
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    badg = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badg.splitlines():
        if line.startswith(("package:", "launchable-activity:")):
            print("   ", line)

    with zipfile.ZipFile(OUT_APK, "r") as z:
        for mp3 in ("assets/passenger_greeting.mp3", "assets/passenger_arrival.mp3"):
            assert z.getinfo(mp3).compress_type == zipfile.ZIP_STORED, f"{mp3} not STORED"

    # Update local version.json
    ver_json = os.path.join(BASE_DIR, "version.json")
    with open(ver_json, "w", encoding="utf-8") as f:
        json.dump({"versionName": NEW_VER_NAME, "versionCode": NEW_VER_CODE}, f, indent=2)
        f.write("\n")

    size = os.path.getsize(OUT_APK)
    sha256 = hashlib.sha256(open(OUT_APK, "rb").read()).hexdigest()
    print(f"[+] READY -> {OUT_APK}")
    print(f"    Size: {size:,} bytes ({size / (1024*1024):.2f} MB)")
    print(f"    SHA256: {sha256}")


if __name__ == "__main__":
    main()
