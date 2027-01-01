import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.1_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.2_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v132_run")

MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
JAVA_STUBS = os.path.join(BASE_DIR, "java_stubs")

JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
JAVAC_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\javac.exe"
D8_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\d8.bat"
APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.3.1"
NEW_VER_NAME = "1.3.2"
OLD_VER_CODE = 10301
NEW_VER_CODE = 10302
OLD_VER_CODE_HEX = "0x283d"
NEW_VER_CODE_HEX = "0x283e"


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


def fix_quick_control_popover_crash(smali4_dir):
    p_map = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    mp = open(p_map, "r", encoding="utf-8").read()
    old = """    move-object v2, v1

    move-object v5, v15

    move-object/from16 v1, p0

    .line 382
    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->QuickControlPopover(Lnet/prototux/aare/ui/car/DashboardStyle;Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V"""
    new = """    move-object/from16 v2, p1

    move-object v5, v15

    move-object/from16 v1, p0

    .line 382
    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->QuickControlPopover(Lnet/prototux/aare/ui/car/DashboardStyle;Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V"""
    mp = replace_once(mp, old, new, "DashMapDualDialKt QuickControlPopover pass p1 (CarActions) instead of stale v1")
    open(p_map, "w", encoding="utf-8").write(mp)
    print("    * Fixed DashMapDualDialKt QuickControlPopover null actions crash (use p1 directly)")


def remove_apps_9dot_from_vau(smali4_dir):
    p_vg3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    vg3 = open(p_vg3, "r", encoding="utf-8").read()
    apps_block = """    .line 535
    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    sget-object v15, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v15}, Landroidx/compose/material/icons/rounded/AppsKt;->getApps(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xff1a1d24L

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    new-instance v19, Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;

    move-object/from16 v2, v19

    invoke-direct {v2, v12}, Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V

    check-cast v19, Lkotlin/jvm/functions/Function0;

    move-object/from16 v20, v5

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 544
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;"""
    restored_block = """    .line 535
    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 544
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;"""
    vg3 = replace_once(vg3, apps_block, restored_block, "Remove 9-dot Apps button from Vau dock")
    open(p_vg3, "w", encoding="utf-8").write(vg3)

    # Restore VauPlayVip3State.getDockMusicTextWidthDp() from 40.0f to 104.0f
    p_st = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.smali")
    st = open(p_st, "r", encoding="utf-8").read()
    old_w = """    :cond_6
    const/high16 v0, 0x42200000    # 40.0f

    :goto_8
    return v0"""
    new_w = """    :cond_6
    const/high16 v0, 0x42d00000    # 104.0f

    :goto_8
    return v0"""
    st = replace_once(st, old_w, new_w, "Restore Vau dock music text width to 104dp")
    open(p_st, "w", encoding="utf-8").write(st)
    print("    * Removed 9-dot Apps button from Vau dock & restored music pill width to 104dp")


def compile_wakeword_helper(smali4_dir):
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "wake_cls")
    mods_dex = os.path.join(WORK_DIR, "wake_dex")
    mods_smali = os.path.join(WORK_DIR, "wake_smali")
    for d in (stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    stub_files = [
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "host", "CarRuntime.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    wake_java = os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWakeWord.java")
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, wake_java],
        "javac VauPlayWakeWord",
    )

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step(
        [D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files],
        "d8 VauPlayWakeWord",
    )
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali VauPlayWakeWord")

    # Remove old VauPlayWakeWord smali files before copying
    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith("VauPlayWakeWord") and f.endswith(".smali"):
            os.remove(os.path.join(vp_dir, f))

    copied = 0
    for r, _, fs in os.walk(mods_smali):
        for f in fs:
            if f.endswith(".smali"):
                src = os.path.join(r, f)
                rel = os.path.relpath(src, mods_smali)
                dst = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1
    print(f"    * Compiled & injected {copied} updated VauPlayWakeWord smali files (with Oke Google)")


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
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.3.1...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    fix_quick_control_popover_crash(smali4_dir)
    remove_apps_9dot_from_vau(smali4_dir)
    compile_wakeword_helper(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating apktool.yml version -> {NEW_VER_NAME} ({NEW_VER_CODE})...")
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

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.3.2_VIP.apk...")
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

    dt = time.time() - t0
    sz = os.path.getsize(OUT_APK)
    print(f"[+] DONE in {dt:.1f}s -> {OUT_APK}")
    print(f"    Size: {sz:,} bytes ({sz / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
