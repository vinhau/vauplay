import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.0_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.1_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v131_run")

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

OLD_VER_NAME = "1.3.0"
NEW_VER_NAME = "1.3.1"
OLD_VER_CODE = 10300
NEW_VER_CODE = 10301
OLD_VER_CODE_HEX = "0x283c"
NEW_VER_CODE_HEX = "0x283d"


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


def add_open_launcher_action_smali(smali4_dir):
    dst = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayOpenLauncherAction.smali")
    code = """.class public final Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function0;

.field private final actions:Lnet/prototux/aare/ui/car/CarActions;

.method public constructor <init>(Lnet/prototux/aare/ui/car/CarActions;)V
    .registers 2

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;->actions:Lnet/prototux/aare/ui/car/CarActions;

    return-void
.end method

.method public bridge synthetic invoke()Ljava/lang/Object;
    .registers 2

    invoke-virtual {p0}, Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;->invoke()Lkotlin/Unit;

    move-result-object v0

    return-object v0
.end method

.method public invoke()Lkotlin/Unit;
    .registers 2

    :try_start_0
    iget-object v0, p0, Lnet/prototux/aare/vauplay/VauPlayOpenLauncherAction;->actions:Lnet/prototux/aare/ui/car/CarActions;

    if-eqz v0, :cond_9

    invoke-interface {v0}, Lnet/prototux/aare/ui/car/CarActions;->openLauncher()V
    :try_end_7
    .catchall {:try_start_0 .. :try_end_7} :catchall_9

    :cond_9
    :catchall_9
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method
"""
    open(dst, "w", encoding="utf-8").write(code)


def patch_rainbow_apps_buttons(smali4_dir):
    # 1a) Expose DesktopDockKt.AppsGlyph-8Feqmps as public
    p_ddk = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DesktopDockKt.smali")
    ddk = open(p_ddk, "r", encoding="utf-8").read()
    ddk = replace_once(
        ddk,
        ".method private static final AppsGlyph-8Feqmps(FLandroidx/compose/runtime/Composer;I)V",
        ".method public static final AppsGlyph-8Feqmps(FLandroidx/compose/runtime/Composer;I)V",
        "Make AppsGlyph-8Feqmps public",
    )
    open(p_ddk, "w", encoding="utf-8").write(ddk)

    # 1b) DashMapDualDialKt (MAP_HUD): render AppsGlyph-8Feqmps when ImageVector name == "Rounded.Apps"
    p_map = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    mp = open(p_map, "r", encoding="utf-8").read()
    mp = replace_once(
        mp,
        """    or-int v14, v0, v1

    const/4 v15, 0x0

    const/4 v9, 0x0

    invoke-static/range {v8 .. v15}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V""",
        """    or-int v14, v0, v1

    const/4 v15, 0x0

    const/4 v9, 0x0

    invoke-virtual {v8}, Landroidx/compose/ui/graphics/vector/ImageVector;->getName()Ljava/lang/String;

    move-result-object v0

    const-string v1, "Rounded.Apps"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_icon_norm

    const/high16 v0, 0x41a00000    # 20.0f

    const/4 v1, 0x6

    invoke-static {v0, v13, v1}, Lnet/prototux/aare/ui/car/DesktopDockKt;->AppsGlyph-8Feqmps(FLandroidx/compose/runtime/Composer;I)V

    goto :goto_icon_end

    :cond_icon_norm
    invoke-static/range {v8 .. v15}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V

    :goto_icon_end""",
        "MAP_HUD PodActionTile render rainbow AppsGlyph",
    )
    mp = replace_once(
        mp,
        """    move-wide/from16 v31, v42

    invoke-static/range {v31 .. v38}, Landroidx/compose/ui/graphics/Color;->copy-wmQWz5c$default(JFFFFILjava/lang/Object;)J

    move-result-wide v9""",
        """    const-wide v31, 0xff1a1d24L

    invoke-static/range {v31 .. v32}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9""",
        "MAP_HUD Apps button dark charcoal background",
    )
    open(p_map, "w", encoding="utf-8").write(mp)

    # 1c) DashVipGarage3Kt (Vau): render AppsGlyph-8Feqmps in Vip3DockBtn & insert rainbow Apps button on dock
    p_vg3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    vg3 = open(p_vg3, "r", encoding="utf-8").read()
    vg3 = replace_once(
        vg3,
        """    move-object v7, v1

    invoke-static/range {v7 .. v14}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V""",
        """    move-object v7, v1

    invoke-virtual {v7}, Landroidx/compose/ui/graphics/vector/ImageVector;->getName()Ljava/lang/String;

    move-result-object v0

    const-string v1, "Rounded.Apps"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_vip3_icon_norm

    const/high16 v0, 0x41b00000    # 22.0f

    const/4 v1, 0x6

    invoke-static {v0, v12, v1}, Lnet/prototux/aare/ui/car/DesktopDockKt;->AppsGlyph-8Feqmps(FLandroidx/compose/runtime/Composer;I)V

    goto :goto_vip3_icon_end

    :cond_vip3_icon_norm
    invoke-static/range {v7 .. v14}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V

    :goto_vip3_icon_end""",
        "Vau Vip3DockBtn render rainbow AppsGlyph",
    )
    vg3 = replace_once(
        vg3,
        """    .line 535
    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 544
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;""",
        """    .line 535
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
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;""",
        "Vau dock insert rainbow Apps button",
    )
    open(p_vg3, "w", encoding="utf-8").write(vg3)

    # 1d) Slight trim of Vau music dock text width (104dp -> 84dp) to fit new rainbow Apps button comfortably
    p_vp = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.smali")
    vp = open(p_vp, "r", encoding="utf-8").read()
    vp = replace_once(
        vp,
        "    const/high16 v0, 0x42d00000    # 104.0f",
        "    const/high16 v0, 0x42200000    # 40.0f",
        "Vau music dock text width 104dp -> 40dp (keeps right clock single-line)",
    )
    open(p_vp, "w", encoding="utf-8").write(vp)
    print("    * Added colorful 3x3 rainbow Apps button to both MAP_HUD & Vau docks")


def patch_app_switch_safety(smali4_dir):
    p_act = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$actions$1.smali")
    act = open(p_act, "r", encoding="utf-8").read()
    act = replace_once(
        act,
        """    const-string v0, "pkg"

    invoke-static {p2, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    .line 896
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    if-eqz p1, :cond_1a

    .line 893
    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getSettings()Lnet/prototux/aare/Settings;

    move-result-object p1

    invoke-virtual {p1, p2}, Lnet/prototux/aare/Settings;->setVip3CenterPkg(Ljava/lang/String;)V

    .line 894
    iget-object p0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object p0

    invoke-virtual {p0, p2}, Lnet/prototux/aare/ui/car/CarUiState;->setVip3CenterPkg(Ljava/lang/String;)V

    return-void

    .line 896
    :cond_1a
    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getSettings()Lnet/prototux/aare/Settings;

    move-result-object p1

    invoke-virtual {p1, p2}, Lnet/prototux/aare/Settings;->setVip3RightPkg(Ljava/lang/String;)V

    .line 897
    iget-object p0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object p0

    invoke-virtual {p0, p2}, Lnet/prototux/aare/ui/car/CarUiState;->setVip3RightPkg(Ljava/lang/String;)V

    return-void""",
        """    if-nez p2, :cond_nonnull

    const-string p2, ""

    :cond_nonnull
    :try_start_sw
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    if-eqz p1, :cond_1a

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getSettings()Lnet/prototux/aare/Settings;

    move-result-object p1

    invoke-virtual {p1, p2}, Lnet/prototux/aare/Settings;->setVip3CenterPkg(Ljava/lang/String;)V

    iget-object p0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object p0

    invoke-virtual {p0, p2}, Lnet/prototux/aare/ui/car/CarUiState;->setVip3CenterPkg(Ljava/lang/String;)V

    return-void

    :cond_1a
    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getSettings()Lnet/prototux/aare/Settings;

    move-result-object p1

    invoke-virtual {p1, p2}, Lnet/prototux/aare/Settings;->setVip3RightPkg(Ljava/lang/String;)V

    iget-object p0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object p0

    invoke-virtual {p0, p2}, Lnet/prototux/aare/ui/car/CarUiState;->setVip3RightPkg(Ljava/lang/String;)V
    :try_end_sw
    .catchall {:try_start_sw .. :try_end_sw} :catchall_sw

    :catchall_sw
    return-void""",
        "Guard setVip3FrameApp against null/crash",
    )
    open(p_act, "w", encoding="utf-8").write(act)
    print("    * Guarded CarRuntime$actions$1.setVip3FrameApp against null/crash")


def patch_ime_virtual_display(smali4_dir):
    # Enable SHOULD_SHOW_SYSTEM_DECORATIONS (0x200) + SUPPORTS_TOUCH (0x40) -> 0x1e4b on VirtualDisplay
    p_lhs = os.path.join(smali4_dir, "net", "prototux", "aare", "launch", "LaunchHostService.smali")
    lhs = open(p_lhs, "r", encoding="utf-8").read()
    lhs = replace_once(
        lhs,
        """    const/16 v0, 0x1c03

    const/16 v2, 0xb

    const/16 v3, 0x1c0b

    .line 376
    filled-new-array {v3, v0, v2}, [I

    move-result-object v8

    const/4 v0, 0x0

    move v9, v0

    :goto_19
    const/4 v0, 0x3""",
        """    const/16 v0, 0x1c03

    const/16 v2, 0x1e4b

    const/16 v3, 0x1c0b

    const/16 v4, 0xb

    .line 376
    filled-new-array {v2, v3, v0, v4}, [I

    move-result-object v8

    const/4 v0, 0x0

    move v9, v0

    :goto_19
    const/4 v0, 0x4""",
        "LaunchHostService VirtualDisplay add IME/touch flags 0x1e4b",
    )
    open(p_lhs, "w", encoding="utf-8").write(lhs)
    print("    * Added VIRTUAL_DISPLAY_FLAG_SHOULD_SHOW_SYSTEM_DECORATIONS + SUPPORTS_TOUCH (0x1e4b)")


def patch_voice_map_search(smali4_dir):
    # Fix latent VerifyError in VoiceCommandParser.<clinit>(): v3 was overwritten with String "oke vao "
    # instead of int 0xd (13) used as an array index later in <clinit>().
    p_vcp = os.path.join(smali4_dir, "net", "prototux", "aare", "voice", "VoiceCommandParser.smali")
    vcp = open(p_vcp, "r", encoding="utf-8").read()
    vcp = replace_once(
        vcp,
        """    const/16 v2, 0x17

    const-string v3, "oke vao "

    aput-object v3, v1, v2

    .line 16
    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const/16 v2, 0x17

    const-string v3, "oke vao "

    aput-object v3, v1, v2

    const/16 v3, 0xd

    const/16 v0, 0xf

    .line 16
    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "Fix VoiceCommandParser.<clinit> v3 int register",
    )
    open(p_vcp, "w", encoding="utf-8").write(vcp)

    p_cv = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(p_cv, "r", encoding="utf-8").read()
    cv = replace_once(
        cv,
        '    const-string v1, "https://waze.com/ul?q="',
        '    const-string v1, "waze://?q="',
        "CarVoice use native waze:// URI for voice search",
    )
    open(p_cv, "w", encoding="utf-8").write(cv)
    print("    * Fixed VoiceCommandParser.<clinit> VerifyError & updated CarVoice to native waze:// URI")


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

    print("[*] Extracting & disassembling classes4.dex from v1.3.0...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    add_open_launcher_action_smali(smali4_dir)
    patch_rainbow_apps_buttons(smali4_dir)
    patch_app_switch_safety(smali4_dir)
    patch_ime_virtual_display(smali4_dir)
    patch_voice_map_search(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating AndroidManifest.xml (version {NEW_VER_NAME} + windowSoftInputMode=adjustResize)...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")

    mf_path = os.path.join(dec_dir, "AndroidManifest.xml")
    mf = open(mf_path, "r", encoding="utf-8").read()
    mf = replace_once(
        mf,
        'android:name="net.prototux.aare.ui.MainActivity">',
        'android:name="net.prototux.aare.ui.MainActivity" android:windowSoftInputMode="adjustResize">',
        "MainActivity adjustResize",
    )
    mf = replace_once(
        mf,
        'android:name="net.prototux.aare.ui.CarPreviewActivity" android:theme="@style/Theme.Aare"/>',
        'android:name="net.prototux.aare.ui.CarPreviewActivity" android:theme="@style/Theme.Aare" android:windowSoftInputMode="adjustResize"/>',
        "CarPreviewActivity adjustResize",
    )
    open(mf_path, "w", encoding="utf-8").write(mf)

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.3.1_VIP.apk...")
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
