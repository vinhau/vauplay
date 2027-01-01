import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.38_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.39_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1139_run")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.38"
OLD_VER_CODE_HEX = hex(10138)
NEW_VER_NAME = "1.1.39"
NEW_VER_CODE = 10139
NEW_VER_CODE_HEX = hex(NEW_VER_CODE)

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
AAPT2_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"


def run_step(cmd, label):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"[!] FAILED {label} (rc={res.returncode}):")
        print(res.stdout[-3000:])
        print(res.stderr[-3000:])
        sys.exit(res.returncode)
    return res


def replace_once(text, old, new, label):
    cnt = text.count(old)
    if cnt != 1:
        raise RuntimeError(f"Expected 1 occurrence of {label}, found {cnt}")
    return text.replace(old, new, 1)


def main():
    t0 = time.time()
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.1.38...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    # 1) DashMapDualDialKt.smali:
    #    - Add left balancing spacer Box(width=120.dp) before Clock Column
    #    - Center Clock Column horizontally (getCenterHorizontally())
    #    - Remove the TopBar Music / NowPlaying pill completely
    dd_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dd = open(dd_path, "r", encoding="utf-8").read()

    # Insert left spacer Box(width=120.dp) right before Clock Column and center Clock Column
    dd = replace_once(
        dd,
        """    .line 131
    invoke-static {v11, v9, v10}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    const v9, 0x4ff7456f""",
        """    .line 131
    invoke-static {v11, v9, v10}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    sget-object v6, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v6, Landroidx/compose/ui/Modifier;

    const/high16 v9, 0x42f00000    # 120.0f

    invoke-static {v9}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v9

    invoke-static {v6, v9}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v6

    invoke-static {v6, v11, v12}, Landroidx/compose/foundation/layout/BoxKt;->Box(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    const v9, 0x4ff7456f""",
        "DashMapDualDialKt add left spacer to center Clock",
    )

    dd = replace_once(
        dd,
        """    .line 1634
    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getStart()Landroidx/compose/ui/Alignment$Horizontal;

    move-result-object v9""",
        """    .line 1634
    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getCenterHorizontally()Landroidx/compose/ui/Alignment$Horizontal;

    move-result-object v9""",
        "DashMapDualDialKt center Clock Column alignment",
    )

    # Remove the TopBar Music / NowPlaying pill block between Clock endNode and Right Row
    pill_start_marker = """    .line 136
    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getNotices()Landroidx/compose/runtime/snapshots/SnapshotStateList;"""
    pill_end_marker = """    .line 185
    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;"""
    i1 = dd.index(pill_start_marker)
    i2 = dd.index(pill_end_marker, i1)
    restore_regs = (
        "    const/16 v0, 0x36\n\n"
        "    const-string v3, \"CC(Layout)P(!1,2)181@7550L19,182@7621L103:Layout.kt#80mrfh\"\n\n"
        "    const-string v5, \"CC(ReusableComposeNode)N(factory,update):Composables.kt#9igjgp\"\n\n"
        "    const/high16 v37, 0x41c00000    # 24.0f\n\n"
        "    const/high16 v44, 0x3f800000    # 1.0f\n\n"
        "    const/high16 v45, 0x41400000    # 12.0f\n\n"
        "    const/high16 v46, 0x40c00000    # 6.0f\n\n"
        "    const-wide v48, 0xff0a84ffL\n\n"
        "    const/high16 v51, 0x41000000    # 8.0f\n\n"
        "    const-string v6, \"C102@5269L9:Row.kt#2w3rfo\"\n\n"
        "    move-object/from16 v52, v6\n\n"
    )
    dd = dd[:i1] + restore_regs + dd[i2:]
    open(dd_path, "w", encoding="utf-8").write(dd)
    print("    * Removed MAP_HUD TopBar music pill and centered clock")

    # 2) CarVoice.smali:
    #    - Route ("tìm đường"): default to Waze (com.chisadin.linhtinh if installed, else com.waze, else Google Maps)
    #      and support Waze deep link for com.chisadin.linhtinh
    #    - Play ("tìm nhạc"): default to YouTube Morphe (app.morphe.android.youtube if installed, else com.google.android.youtube)
    cv_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(cv_path, "r", encoding="utf-8").read()

    # 2a) CarVoice.route: default nav package -> Waze (com.chisadin.linhtinh / com.waze)
    cv = replace_once(
        cv,
        """    const/4 v3, 0x1

    const-string v4, "com.google.android.apps.maps"

    const/4 v5, 0x0""",
        """    const/4 v3, 0x1

    const-string v4, "com.chisadin.linhtinh"

    invoke-direct {p0, v4}, Lnet/prototux/aare/host/CarVoice;->installed(Ljava/lang/String;)Z

    move-result v5

    if-nez v5, :cond_waze_ok

    const-string v4, "com.waze"

    invoke-direct {p0, v4}, Lnet/prototux/aare/host/CarVoice;->installed(Ljava/lang/String;)Z

    move-result v5

    if-nez v5, :cond_waze_ok

    const-string v4, "com.google.android.apps.maps"

    :cond_waze_ok
    const/4 v5, 0x0""",
        "CarVoice.route default to Waze (com.chisadin.linhtinh / com.waze)",
    )
    cv = replace_once(
        cv,
        """    .line 431
    invoke-static {p2, v4}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v1

    const-string v2, "geo:0,0?q="

    if-eqz v1, :cond_f8

    new-instance p3, Ljava/lang/StringBuilder;

    const-string v1, "google.navigation:q="

    invoke-direct {p3, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p3, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p3

    invoke-virtual {p3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p3

    goto :goto_121

    .line 432
    :cond_f8
    invoke-static {p2, p3}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p3

    if-eqz p3, :cond_114""",
        """    .line 431
    const-string v1, "com.google.android.apps.maps"

    invoke-static {p2, v1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v1

    const-string v2, "geo:0,0?q="

    if-eqz v1, :cond_f8

    new-instance p3, Ljava/lang/StringBuilder;

    const-string v1, "google.navigation:q="

    invoke-direct {p3, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p3, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p3

    invoke-virtual {p3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p3

    goto :goto_121

    .line 432
    :cond_f8
    invoke-static {p2, p3}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p3

    if-nez p3, :cond_waze_uri

    const-string p3, "com.chisadin.linhtinh"

    invoke-static {p2, p3}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p3

    if-eqz p3, :cond_114

    :cond_waze_uri""",
        "CarVoice.route use Waze URI for com.chisadin.linhtinh and com.waze",
    )

    # 2b) CarVoice.play: prefer YouTube Morphe (app.morphe.android.youtube) for music search
    cv = replace_once(
        cv,
        """    const-string v5, "com.google.android.youtube"

    if-eqz v1, :cond_31c

    move-object v10, v5

    goto :goto_350

    :cond_31c
    if-eqz v12, :cond_326""",
        """    const-string v5, "app.morphe.android.youtube"

    invoke-direct {v0, v5}, Lnet/prototux/aare/host/CarVoice;->installed(Ljava/lang/String;)Z

    move-result v6

    if-nez v6, :cond_ytm_ok

    const-string v5, "com.google.android.youtube"

    :cond_ytm_ok
    if-eqz v1, :cond_31c

    move-object v10, v5

    goto :goto_350

    :cond_31c
    invoke-direct {v0, v5}, Lnet/prototux/aare/host/CarVoice;->installed(Ljava/lang/String;)Z

    move-result v1

    if-eqz v1, :cond_check_pref

    move-object v10, v5

    goto :goto_350

    :cond_check_pref
    if-eqz v12, :cond_326""",
        "CarVoice.play default to YouTube Morphe (app.morphe.android.youtube)",
    )
    open(cv_path, "w", encoding="utf-8").write(cv)
    print("    * Updated CarVoice: route -> Waze, play -> YouTube Morphe")

    # 3) Sync version constants to 1.1.39 (10139)
    bc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc, c1 = re.subn(r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+", f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}", bc)
    bc, c2 = re.subn(r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"', f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"', bc)
    assert c1 == 1 and c2 == 1
    open(bc_path, "w", encoding="utf-8").write(bc)

    stale_targets = [
        ("UpdateChecker.smali", [(OLD_VER_CODE_HEX, NEW_VER_CODE_HEX), (f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}'), (f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "PhoneHomeKt.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "MainActivityKt.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("vauplay", "VauPlayMods.smali"), [(OLD_VER_CODE_HEX, NEW_VER_CODE_HEX), (OLD_VER_NAME, NEW_VER_NAME)]),
        (os.path.join("account", "Account.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}')]),
        (os.path.join("account", "Account$uploadLog$2.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}')]),
        (os.path.join("account", "CrashReporter.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}')]),
        (os.path.join("car", "CarPhotoFetcher.smali"), [(f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}')]),
        (os.path.join("car", "DriveReport.smali"), [(f'"{OLD_VER_NAME}"', f'"{NEW_VER_NAME}"'), (f'VauPlayAuto/{OLD_VER_NAME}', f'VauPlayAuto/{NEW_VER_NAME}')]),
    ]
    for rel, pairs in stale_targets:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        if os.path.exists(fp):
            txt = open(fp, "r", encoding="utf-8").read()
            for o, n in pairs:
                txt = txt.replace(o, n)
            open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")

    # 4) Assemble & verify classes4.dex
    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    # 5) Update AndroidManifest.xml version via apktool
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

    # 6) Repackage, align, sign (keeping .so and .mp3 ZIP_STORED!)
    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.39_VIP.apk...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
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

    badging = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badging.splitlines()[:3]:
        print("   ", line)
    size = os.path.getsize(OUT_APK)
    sha = hashlib.sha256(open(OUT_APK, "rb").read()).hexdigest()
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK}")
    print(f"    Size: {size:,} bytes ({size / (1024 * 1024):.2f} MB)")
    print(f"    SHA256: {sha}")


if __name__ == "__main__":
    main()
