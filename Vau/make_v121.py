import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.0_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.1_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v121_run")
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

OLD_VER_NAME = "1.2.0"
NEW_VER_NAME = "1.2.1"
OLD_VER_CODE = 10200
NEW_VER_CODE = 10201
OLD_VER_CODE_HEX = "0x27d8"
NEW_VER_CODE_HEX = "0x27d9"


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


def patch_music_dock_wider(smali4_dir):
    # 1a) MAP_HUD (DashMapDualDialKt.smali): widen Left Media pill (1.0f -> 1.55f),
    # narrow Right Spacer (1.0f -> 0.55f), and trim Action pill slightly (36->34dp, 9->7dp, 14->10dp)
    # so the song title has plenty of room instead of collapsing.
    dd_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dd = open(dd_path, "r", encoding="utf-8").read()

    dd = replace_once(
        dd,
        """    const/high16 v19, 0x3f800000    # 1.0f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default""",
        """    const v19, 0x3fc66666    # 1.55f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default""",
        "MAP_HUD Left Media pill weight 1.0f -> 1.55f",
    )

    dd = replace_once(
        dd,
        """    .line 1052
    const/high16 v3, 0x41600000    # 14.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3""",
        """    .line 1052
    const/high16 v3, 0x41200000    # 10.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3""",
        "MAP_HUD Action pill padding 14dp -> 10dp",
    )

    dd = replace_once(
        dd,
        """    .line 1053
    const/high16 v6, 0x41100000    # 9.0f

    invoke-static {v6}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6""",
        """    .line 1053
    const/high16 v6, 0x40e00000    # 7.0f

    invoke-static {v6}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6""",
        "MAP_HUD Action pill spacing 9dp -> 7dp",
    )

    dd = replace_once(
        dd,
        """    const/high16 v6, 0x3f800000    # 1.0f

    const/4 v7, 0x0

    const/4 v8, 0x2

    const/4 v9, 0x0

    move-object/from16 v4, v47

    invoke-static/range {v4 .. v9}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        """    const v6, 0x3f0ccccd    # 0.55f

    const/4 v7, 0x0

    const/4 v8, 0x2

    const/4 v9, 0x0

    move-object/from16 v4, v47

    invoke-static/range {v4 .. v9}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        "MAP_HUD Right Spacer weight 1.0f -> 0.55f",
    )

    dd = replace_once(
        dd,
        """    const/high16 v4, 0x42100000    # 36.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v4, 0x42080000    # 34.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "MAP_HUD PodActionTile size 36dp -> 34dp",
    )

    dd = replace_once(
        dd,
        """    const/high16 v2, 0x41b00000    # 22.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v2, 0x41a00000    # 20.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "MAP_HUD PodActionTile icon 22dp -> 20dp",
    )

    open(dd_path, "w", encoding="utf-8").write(dd)

    # 1b) Vau / VIP 3 (VauPlayVip3State.smali): lengthen getDockMusicTextWidthDp() 56dp -> 104dp
    # and add resolveRightAppPkg(String) helper for default Waze resolution.
    vp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.smali")
    vp = open(vp_path, "r", encoding="utf-8").read()
    vp = replace_once(
        vp,
        """    :cond_6
    const/high16 v0, 0x42600000    # 56.0f

    :goto_8
    return v0
.end method""",
        """    :cond_6
    const/high16 v0, 0x42d00000    # 104.0f

    :goto_8
    return v0
.end method

.method public static resolveRightAppPkg(Ljava/lang/String;)Ljava/lang/String;
    .registers 2

    if-eqz p0, :cond_10

    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_10

    return-object p0

    :cond_10
    sget-object v0, Lnet/prototux/aare/vauplay/VauPlayVip3State;->sAppCtx:Landroid/content/Context;

    if-eqz v0, :cond_25

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->resolvePreferredWazePackage(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_25

    invoke-virtual {v0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/String;->isEmpty()Z

    move-result p0

    if-nez p0, :cond_25

    return-object v0

    :cond_25
    const-string v0, "com.waze"

    return-object v0
.end method""",
        "VauPlayVip3State music dock width 104dp + resolveRightAppPkg",
    )
    open(vp_path, "w", encoding="utf-8").write(vp)
    print("    * Lengthened music dock (MAP_HUD 1.55f + Vau 104dp)")


def patch_vip3_to_vau_and_waze_default(smali4_dir, dec_dir):
    # 3a) Rename VIP 3 / VIP Garage 3 -> Vau across smali4
    p_cr = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$start$6.smali")
    t = open(p_cr, "r", encoding="utf-8").read()
    t = replace_once(t, 'const-string v2, "Xe c\\u1ee7a VIP 3"', 'const-string v2, "Xe c\\u1ee7a Vau"', "CarRuntime$start$6 VIP 3 -> Vau")
    open(p_cr, "w", encoding="utf-8").write(t)

    p_bg = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "DashboardStoreScreenKt$VipGarageCustomizerDialog$vip3BgPicker$1$1$1$1.smali")
    t = open(p_bg, "r", encoding="utf-8").read()
    t = replace_once(
        t,
        'const-string/jumbo p1, "\\u0110\\u00e3 l\\u01b0u \\u1ea3nh n\\u1ec1n ri\\u00eang cho VIP 3!"',
        'const-string/jumbo p1, "\\u0110\\u00e3 l\\u01b0u \\u1ea3nh n\\u1ec1n ri\\u00eang cho Vau!"',
        "vip3BgPicker toast VIP 3 -> Vau",
    )
    open(p_bg, "w", encoding="utf-8").write(t)

    # 3b) DashVipGarage3Kt.smali: rename "VIP 3" and resolve blank vip3RightPkg to Waze by default
    p_vg3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    vg3 = open(p_vg3, "r", encoding="utf-8").read()
    vg3 = replace_once(
        vg3,
        'const-string v15, "Ch\\u1ecdn xe VIP 3 (40 d\\u00f2ng xe)"',
        'const-string v15, "Ch\\u1ecdn xe Vau (40 d\\u00f2ng xe)"',
        "DashVipGarage3Kt garage title VIP 3 -> Vau",
    )
    vg3 = replace_once(
        vg3,
        """    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v0

    check-cast v0, Ljava/lang/CharSequence;""",
        """    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->resolveRightAppPkg(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    check-cast v0, Ljava/lang/CharSequence;""",
        "DashVipGarage3Kt resolveRightAppPkg check",
    )
    vg3 = replace_once(
        vg3,
        """    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v0

    invoke-static {v7, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z""",
        """    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->resolveRightAppPkg(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v7, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z""",
        "DashVipGarage3Kt resolveRightAppPkg match",
    )
    open(p_vg3, "w", encoding="utf-8").write(vg3)

    # 3c) Settings.smali: default vip3_right_pkg -> "com.waze"
    p_set = os.path.join(smali4_dir, "net", "prototux", "aare", "Settings.smali")
    st = open(p_set, "r", encoding="utf-8").read()
    st = replace_once(
        st,
        """    const-string/jumbo v0, "vip3_right_pkg"

    const-string v1, ""

    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;""",
        """    const-string/jumbo v0, "vip3_right_pkg"

    const-string v1, "com.waze"

    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;""",
        "Settings.getVip3RightPkg default -> com.waze",
    )
    open(p_set, "w", encoding="utf-8").write(st)

    # 3d) DashboardStoreScreenKt.smali: rename VIP 3 -> Vau, Section 5 -> 1 frame (Waze default)
    p_ds = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "DashboardStoreScreenKt.smali")
    ds = open(p_ds, "r", encoding="utf-8").read()
    ds = replace_once(ds, 'const-string/jumbo v11, "\\u2605 VIP 3"', 'const-string/jumbo v11, "\\u2605 Vau"', "DashCardMeta ★ VIP 3 -> ★ Vau")
    ds = replace_once(
        ds,
        'const-string v0, "4. \\u1ea2nh n\\u1ec1n \\u0111\\u1eb1ng sau (Xe c\\u1ee7a VIP 3)"',
        'const-string v0, "4. \\u1ea2nh n\\u1ec1n \\u0111\\u1eb1ng sau (Xe c\\u1ee7a Vau)"',
        "Section 4 VIP 3 -> Vau",
    )
    ds = replace_once(
        ds,
        'const-string v0, "5. Ch\\u1ecdn \\u1ee9ng d\\u1ee5ng 2 khung (VIP 3)"',
        'const-string v0, "5. Ch\\u1ecdn \\u1ee9ng d\\u1ee5ng khung Vau"',
        "Section 5 title VIP 3 -> Vau 1 frame",
    )
    ds = replace_once(
        ds,
        'const-string v0, "B\\u1ea3n \\u0111\\u1ed3 (M\\u1eb7c \\u0111\\u1ecbnh)"',
        'const-string v0, "Waze (M\\u1eb7c \\u0111\\u1ecbnh)"',
        "Section 5 fallback label -> Waze (Mặc định)",
    )
    ds = replace_once(
        ds,
        'const-string v0, "Khung ph\\u1ea3i"',
        'const-string v0, "Khung m\\u1edf m\\u1eb7c \\u0111\\u1ecbnh"',
        "Section 5 frame label -> Khung mở mặc định",
    )
    ds = replace_once(
        ds,
        'const-string v1, "Ch\\u1ecdn app cho Khung ph\\u1ea3i"',
        'const-string v1, "Ch\\u1ecdn app m\\u1edf m\\u1eb7c \\u0111\\u1ecbnh (Vau)"',
        "Section 5 picker dialog title -> Vau",
    )

    # Remove the first card ("Khung giữa" / vip3CenterPkg) in Section 5 Row, preserving v29, v112..v115
    k1_start = """    .line 1501
    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    k1_end = """    .line 1513
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    i1 = ds.index(k1_start)
    i2 = ds.index(k1_end, i1)
    restore_k1 = (
        "    move-object/from16 v29, v0\n\n"
        "    move-object/from16 v112, v94\n\n"
        "    move-object/from16 v113, v109\n\n"
        "    move-object/from16 v114, v110\n\n"
        "    move-object/from16 v115, v111\n\n"
    )
    ds = ds[:i1] + restore_k1 + ds[i2:]
    open(p_ds, "w", encoding="utf-8").write(ds)

    # 3e) Update decoded_res/res/values*/strings.xml for dash_style_vip_garage_3
    res_dir = os.path.join(dec_dir, "res")
    for sub in ("values", "values-vi"):
        sp = os.path.join(res_dir, sub, "strings.xml")
        if os.path.exists(sp):
            sxml = open(sp, "r", encoding="utf-8").read()
            sxml = sxml.replace(">VIP Garage 3<", ">Vau<")
            sxml = sxml.replace(">Xe của VIP 3<", ">Xe của Vau<")
            open(sp, "w", encoding="utf-8").write(sxml)
    print("    * Renamed VIP 3 -> Vau & configured Section 5 single-frame Waze default")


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

    print("[*] Extracting & disassembling classes4.dex from v1.2.0...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    print(f"[*] Decoding resources & manifest (version {NEW_VER_NAME})...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")

    patch_music_dock_wider(smali4_dir)
    patch_vip3_to_vau_and_waze_default(smali4_dir, dec_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.2.1_VIP.apk...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
    greeting_bytes = open(GREETING_MP3, "rb").read()
    with zipfile.ZipFile(SRC_APK, "r") as zin, \
         zipfile.ZipFile(res_apk, "r") as zres, \
         zipfile.ZipFile(unaligned_apk, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        manifest_bytes = zres.read("AndroidManifest.xml")
        arsc_bytes = zres.read("resources.arsc")
        for info in zin.infolist():
            fn = info.filename
            if fn.startswith("META-INF/"):
                continue
            if fn == "AndroidManifest.xml":
                data = manifest_bytes
            elif fn == "resources.arsc":
                data = arsc_bytes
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
