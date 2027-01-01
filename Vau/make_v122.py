import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.1_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.2_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v122_run")
GREETING_MP3 = os.path.join(BASE_DIR, "assets_mods", "passenger_greeting.mp3")

JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.2.1"
NEW_VER_NAME = "1.2.2"
OLD_VER_CODE = 10201
NEW_VER_CODE = 10202
OLD_VER_CODE_HEX = "0x27d9"
NEW_VER_CODE_HEX = "0x27da"


def run_step(cmd, label):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"[{label}] failed (rc={r.returncode}):\n{r.stdout}\n{r.stderr}")
    return r


def replace_once(text, old, new, desc):
    cnt = text.count(old)
    if cnt != 1:
        raise RuntimeError(f"Expected 1 occurrence for [{desc}], found {cnt}")
    return text.replace(old, new, 1)


def patch_compact_plate(smali4_dir):
    p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarVipUtilsKt.smali")
    txt = open(p, "r", encoding="utf-8").read()

    # Compact plate height: 28dp -> 22dp
    txt = replace_once(
        txt,
        """    if-eqz v27, :cond_1b5

    const/high16 v4, 0x41e00000    # 28.0f""",
        """    if-eqz v27, :cond_1b5

    const/high16 v4, 0x41b00000    # 22.0f""",
        "Compact plate height 28dp -> 22dp",
    )

    # Compact VN flag badge width: 26dp -> 18dp
    txt = replace_once(
        txt,
        """    const/high16 v8, 0x41d00000    # 26.0f

    goto :goto_3e2

    :cond_3e0
    const/high16 v8, 0x42080000    # 34.0f""",
        """    const/high16 v8, 0x41900000    # 18.0f

    goto :goto_3e2

    :cond_3e0
    const/high16 v8, 0x42080000    # 34.0f""",
        "Compact VN flag badge width 26dp -> 18dp",
    )

    # Compact text horizontal padding: 10dp -> 5dp
    txt = replace_once(
        txt,
        """    if-eqz v27, :cond_591

    const/high16 v4, 0x41200000    # 10.0f

    goto :goto_593

    :cond_591
    const/high16 v4, 0x41800000    # 16.0f""",
        """    if-eqz v27, :cond_591

    const/high16 v4, 0x40a00000    # 5.0f

    goto :goto_593

    :cond_591
    const/high16 v4, 0x41800000    # 16.0f""",
        "Compact plate text horizontal padding 10dp -> 5dp",
    )

    # Compact dot/text spacing: 7dp -> 3dp
    txt = replace_once(
        txt,
        """    if-eqz v27, :cond_5a9

    const/high16 v4, 0x40e00000    # 7.0f

    goto :goto_5ab

    :cond_5a9
    const/high16 v4, 0x41200000    # 10.0f""",
        """    if-eqz v27, :cond_5a9

    const/high16 v4, 0x40400000    # 3.0f

    goto :goto_5ab

    :cond_5a9
    const/high16 v4, 0x41200000    # 10.0f""",
        "Compact plate spacing 7dp -> 3dp",
    )

    # Compact plate font size: 13sp -> 10sp
    txt = replace_once(
        txt,
        """    if-eqz v27, :cond_68c

    const/16 v0, 0xd

    goto :goto_68e

    :cond_68c
    const/16 v0, 0x11""",
        """    if-eqz v27, :cond_68c

    const/16 v0, 0xa

    goto :goto_68e

    :cond_68c
    const/16 v0, 0x11""",
        "Compact plate font size 13sp -> 10sp",
    )

    # Compact letter spacing: 1.2sp -> 0.3sp
    txt = replace_once(
        txt,
        """    if-eqz v27, :cond_6ad

    const-wide v4, 0x3ff3333333333333L    # 1.2""",
        """    if-eqz v27, :cond_6ad

    const-wide v4, 0x3fd3333333333333L    # 0.3""",
        "Compact plate letter spacing 1.2sp -> 0.3sp",
    )

    open(p, "w", encoding="utf-8").write(txt)
    print("    * Patched CarVipUtilsKt.smali: compact license plate (22dp height, 10sp text, 18dp VN badge)")


def sync_version(smali4_dir):
    bc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc, c1 = re.subn(
        r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+",
        f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}",
        bc,
    )
    bc, c2 = re.subn(
        r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"',
        f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"',
        bc,
    )
    assert c1 == 1 and c2 == 1
    open(bc_path, "w", encoding="utf-8").write(bc)

    stale_targets = [
        ("UpdateChecker.smali", [(OLD_VER_CODE_HEX, NEW_VER_CODE_HEX), (f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}"), (f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "PhoneHomeKt.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "MainActivityKt.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("vauplay", "VauPlayMods.smali"), [(OLD_VER_CODE_HEX, NEW_VER_CODE_HEX), (OLD_VER_NAME, NEW_VER_NAME)]),
        (os.path.join("account", "Account.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("account", "Account$uploadLog$2.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("account", "CrashReporter.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("car", "CarPhotoFetcher.smali"), [(f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("car", "DriveReport.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f"VauPlayAuto/{OLD_VER_NAME}", f"VauPlayAuto/{NEW_VER_NAME}")]),
    ]
    for rel, pairs in stale_targets:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        if os.path.exists(fp):
            txt = open(fp, "r", encoding="utf-8").read()
            for o, n in pairs:
                txt = txt.replace(o, n)
            open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")


def main():
    t0 = time.time()
    assert os.path.exists(SRC_APK), f"Missing {SRC_APK}"
    assert os.path.exists(GREETING_MP3), f"Missing {GREETING_MP3}"

    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.2.1...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    patch_compact_plate(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating AndroidManifest.xml (version {NEW_VER_NAME})...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")
    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.2.2_VIP.apk...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
    greeting_bytes = open(GREETING_MP3, "rb").read()
    with zipfile.ZipFile(SRC_APK, "r") as zin, \
         zipfile.ZipFile(res_apk, "r") as zres, \
         zipfile.ZipFile(unaligned_apk, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        manifest_bytes = zres.read("AndroidManifest.xml")
        for info in zin.infolist():
            fn = info.filename
            if fn.startswith("META-INF/"):
                continue
            if fn == "AndroidManifest.xml":
                data = manifest_bytes
            elif fn == "classes4.dex":
                with open(out_dex, "rb") as f:
                    data = f.read()
            elif fn == "assets/passenger_greeting.mp3":
                data = greeting_bytes
            else:
                data = zin.read(fn)
            zi = zipfile.ZipInfo(fn)
            if fn == "resources.arsc" or fn.endswith((".so", ".mp3")):
                zi.compress_type = zipfile.ZIP_STORED
            else:
                zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)

    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    run_step([ZIPALIGN_EXE, "-f", "-p", "4", unaligned_apk, aligned_apk], "zipalign")
    os.makedirs(os.path.dirname(OUT_APK), exist_ok=True)
    run_step(
        [
            APKSIGNER_BAT, "sign",
            "--ks", KEYSTORE,
            "--ks-key-alias", KEY_ALIAS,
            "--ks-pass", f"pass:{KEY_PASS}",
            "--key-pass", f"pass:{KEY_PASS}",
            "--out", OUT_APK,
            aligned_apk,
        ],
        "apksigner",
    )

    dt = time.time() - t0
    sz = os.path.getsize(OUT_APK)
    print(f"[+] DONE in {dt:.1f}s -> {OUT_APK}")
    print(f"    Size: {sz:,} bytes ({sz / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
