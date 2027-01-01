import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.15_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.16_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1116")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

NEW_VER_NAME = "1.1.16"
NEW_VER_CODE = 10116
NEW_VER_CODE_HEX = hex(NEW_VER_CODE)

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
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


def replace_once(text: str, target: str, replacement: str, label: str) -> str:
    cnt = text.count(target)
    if cnt != 1:
        raise RuntimeError(f"[{label}] Expected 1 match, found {cnt}")
    return text.replace(target, replacement, 1)


def main() -> None:
    t0 = time.time()
    assert os.path.isfile(SRC_APK), f"Missing {SRC_APK}"
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    smali4_dir = os.path.join(WORK_DIR, "smali4")
    dex_dir = os.path.join(WORK_DIR, "dex")
    os.makedirs(smali4_dir, exist_ok=True)
    os.makedirs(dex_dir, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from VauPlayAuto_v1.1.15_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        z.extract("classes4.dex", dex_dir)
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes4.dex"), "-o", smali4_dir], "baksmali")

    # Patch DashVipGarage3Kt:
    # - Frame 1 (Car): weight 0.34f -> 1.0f (fills remaining width naturally on any screen ratio)
    # - Frame 2 (Maps / switchable app): remove weight(0.66f), use fillMaxHeight() + aspectRatio(0.72f, matchHeightConstraintsFirst=true)
    #   so Frame 2 is ALWAYS a true vertical portrait frame (~3:4) ideal for portrait map apps!
    # - Tune header "Đổi app" pill slightly compact (11sp, 14dp icon, 8x4dp pad) so title + button never clip in portrait width
    p3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    t3 = open(p3, "r", encoding="utf-8").read()

    t3 = replace_once(
        t3,
        """    const/16 v19, 0x2

    const/16 v20, 0x0

    const v17, 0x3eae147b    # 0.34f

    const/16 v18, 0x0

    .line 243
    invoke-static/range {v15 .. v20}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        """    const/16 v19, 0x2

    const/16 v20, 0x0

    const/high16 v17, 0x3f800000    # 1.0f (flex Car frame)

    const/16 v18, 0x0

    .line 243
    invoke-static/range {v15 .. v20}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        "VIP3 Frame 1 weight 0.34f -> 1.0f",
    )

    t3 = replace_once(
        t3,
        """    const/high16 v51, 0x41800000    # 16.0f

    const/high16 v54, 0x41200000    # 10.0f

    const/high16 v77, 0x40a00000    # 5.0f""",
        """    const/high16 v51, 0x41600000    # 14.0f

    const/high16 v54, 0x41000000    # 8.0f

    const/high16 v77, 0x40800000    # 4.0f""",
        "VIP3 compact Đổi app pill for portrait Frame 2",
    )

    t3 = replace_once(
        t3,
        """    .line 454
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    move-object/from16 v16, v2

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v19, 0x2

    const/16 v20, 0x0

    const v17, 0x3f28f5c3    # 0.66f

    const/16 v18, 0x0

    move-object/from16 v15, v72

    .line 455
    invoke-static/range {v15 .. v20}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    const/4 v3, 0x0

    const/4 v4, 0x1

    const/4 v15, 0x0

    .line 456
    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        """    .line 454
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v2, Landroidx/compose/ui/Modifier;

    const/4 v3, 0x0

    const/4 v4, 0x1

    const/4 v15, 0x0

    .line 456
    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    # Portrait Frame 2 (~3:4 vertical aspect ratio for portrait map apps)
    const v17, 0x3f3851ec    # 0.72f

    const/16 v18, 0x1

    const/16 v19, 0x0

    const/16 v20, 0x0

    invoke-static/range {v16 .. v20}, Landroidx/compose/foundation/layout/AspectRatioKt;->aspectRatio$default(Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        "VIP3 Frame 2 landscape weight -> portrait aspectRatio(0.72f, true)",
    )

    t3 = replace_once(
        t3,
        """    const/16 v2, 0xd

    .line 507
    invoke-static {v2}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v20

    sget-object v2, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;

    move-result-object v23

    const/16 v39, 0x0

    const v40, 0x3ffaa

    const-string/jumbo v15, "\\u0110\\u1ed5i app\"""",
        """    const/16 v2, 0xb

    .line 507
    invoke-static {v2}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v20

    sget-object v2, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;

    move-result-object v23

    const/16 v39, 0x0

    const v40, 0x3ffaa

    const-string/jumbo v15, "\\u0110\\u1ed5i app\"""",
        "VIP3 Đổi app 13sp -> 11sp for portrait header",
    )

    # Fix Frame 1 car image clipping on wide flex frame: FillWidth -> Fit + fillMaxSize centered
    t3 = replace_once(
        t3,
        """    .line 311
    sget-object v2, Landroidx/compose/ui/layout/ContentScale;->Companion:Landroidx/compose/ui/layout/ContentScale$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/layout/ContentScale$Companion;->getFillWidth()Landroidx/compose/ui/layout/ContentScale;

    move-result-object v19

    .line 312
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v2, Landroidx/compose/ui/Modifier;

    const/4 v7, 0x0

    const/4 v10, 0x1

    const/4 v11, 0x0

    invoke-static {v2, v7, v10, v11}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    sget-object v7, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v7}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;""",
        """    .line 311
    sget-object v2, Landroidx/compose/ui/layout/ContentScale;->Companion:Landroidx/compose/ui/layout/ContentScale$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/layout/ContentScale$Companion;->getFit()Landroidx/compose/ui/layout/ContentScale;

    move-result-object v19

    .line 312
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v2, Landroidx/compose/ui/Modifier;

    const/4 v7, 0x0

    const/4 v10, 0x1

    const/4 v11, 0x0

    invoke-static {v2, v7, v10, v11}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    sget-object v7, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v7}, Landroidx/compose/ui/Alignment$Companion;->getCenter()Landroidx/compose/ui/Alignment;""",
        "VIP3 Frame 1 car image Fit + fillMaxSize centered (prevent roof crop)",
    )

    open(p3, "w", encoding="utf-8").write(t3)
    print("    * Patched DashVipGarage3Kt.smali: Frame 1 = flex 1.0f + Fit car, Frame 2 = portrait 0.72f (matchHeight=true)")

    # Sync version constants to 1.1.16 (0x2784)
    bc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc, c1 = re.subn(r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+", f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}", bc)
    bc, c2 = re.subn(r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"', f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"', bc)
    assert c1 == 1 and c2 == 1
    open(bc_path, "w", encoding="utf-8").write(bc)

    stale_targets = [
        ("UpdateChecker.smali", [("const/16 v2, 0x2783", f"const/16 v2, {NEW_VER_CODE_HEX}"), ("const/16 v1, 0x2783", f"const/16 v1, {NEW_VER_CODE_HEX}"), ("VauPlayAuto/1.1.15", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("ui", "PhoneHomeKt.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "MainActivityKt.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("vauplay", "VauPlayMods.smali"), [("const/16 v12, 0x2783", f"const/16 v12, {NEW_VER_CODE_HEX}"), ("const/16 v0, 0x2783", f"const/16 v0, {NEW_VER_CODE_HEX}"), ("1.1.15", NEW_VER_NAME)]),
        (os.path.join("account", "Account.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "Account$uploadLog$2.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "CrashReporter.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("car", "CarPhotoFetcher.smali"), [("VauPlayAuto/1.1.15", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("car", "DriveReport.smali"), [('"1.1.15"', f'"{NEW_VER_NAME}"')]),
    ]
    for rel, repls in stale_targets:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        if not os.path.isfile(fp):
            continue
        txt = open(fp, "r", encoding="utf-8").read()
        orig = txt
        for old, new in repls:
            txt = txt.replace(old, new)
        if txt != orig:
            open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")

    patched_dex = os.path.join(dex_dir, "classes4_patched.dex")
    print("[*] Assembling & verifying classes4.dex...")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", patched_dex], "smali assemble")
    run_step([DEXDUMP_EXE, "-c", patched_dex], "dexdump -c")

    # Bump AndroidManifest.xml version
    dec_dir = os.path.join(WORK_DIR, "decoded")
    rebuilt_res_apk = os.path.join(WORK_DIR, "rebuilt_res.apk")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool decode")
    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, n1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, n2 = re.subn(r"versionName:\s*'?[\d\.]+'?", f"versionName: {NEW_VER_NAME}", yml)
    assert n1 == 1 and n2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", rebuilt_res_apk], "apktool build")
    with zipfile.ZipFile(rebuilt_res_apk, "r") as zr:
        new_manifest = zr.read("AndroidManifest.xml")

    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    if os.path.exists(OUT_APK):
        os.remove(OUT_APK)

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.16_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC", ".MF")):
                continue
            if name == "AndroidManifest.xml":
                zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time
                zout.writestr(zi, new_manifest, compress_type=info.compress_type)
                continue
            if name == "classes4.dex":
                zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time
                with open(patched_dex, "rb") as f:
                    zout.writestr(zi, f.read(), compress_type=info.compress_type)
                continue
            data = zin.read(name)
            zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time; zi.external_attr = info.external_attr
            zout.writestr(zi, data, compress_type=info.compress_type)

    run_step([ZIPALIGN_EXE, "-f", "-P", "16", "4", unsigned_apk, aligned_apk], "zipalign")
    run_step([
        APKSIGNER_BAT, "sign",
        "--ks", KEYSTORE, "--ks-pass", f"pass:{KEY_PASS}",
        "--ks-key-alias", KEY_ALIAS, "--key-pass", f"pass:{KEY_PASS}",
        "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
        "--out", OUT_APK, aligned_apk,
    ], "apksigner sign")

    run_step([ZIPALIGN_EXE, "-c", "-P", "16", "4", OUT_APK], "zipalign verify")
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    badg = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badg.splitlines():
        if line.startswith(("package:", "launchable-activity:")):
            print("   ", line)

    with open(os.path.join(BASE_DIR, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"versionName": NEW_VER_NAME, "versionCode": NEW_VER_CODE}, f, indent=2)
        f.write("\n")

    size = os.path.getsize(OUT_APK)
    sha256 = hashlib.sha256(open(OUT_APK, "rb").read()).hexdigest()
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK}")
    print(f"    Size: {size:,} bytes ({size / (1024*1024):.2f} MB)")
    print(f"    SHA256: {sha256}")


if __name__ == "__main__":
    main()
