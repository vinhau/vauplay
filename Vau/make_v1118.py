import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.17_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.18_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1118")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.17"
OLD_VER_CODE_HEX = "0x2785"
NEW_VER_NAME = "1.1.18"
NEW_VER_CODE = 10118
NEW_VER_CODE_HEX = hex(NEW_VER_CODE)

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVAC_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\javac.exe"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
D8_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\d8.bat"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
AAPT2_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"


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


def compile_vip3_helpers(smali4_dir: str) -> None:
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    stub_files = [
        os.path.join(STUBS_SRC, "androidx", "compose", "runtime", "MutableState.java"),
        os.path.join(STUBS_SRC, "androidx", "compose", "runtime", "SnapshotMutationPolicy.java"),
        os.path.join(STUBS_SRC, "androidx", "compose", "runtime", "SnapshotStateKt.java"),
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function1.java"),
    ]
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files], "javac stubs")

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DividerView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DockPillView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3CarExpandView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayYtPipView.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac VIP3 + YT PiP helpers")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 VIP3 helpers")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali VIP3 helpers")

    # Remove old VauPlayVip3* helper smali files so no stale inner classes remain
    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith(("VauPlayVip3", "VauPlayYtPip")) and f.endswith(".smali"):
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
    print(f"    * Injected {copied} VIP3 + YT PiP smali files into smali4")


def main() -> None:
    t0 = time.time()
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    smali4_dir = os.path.join(WORK_DIR, "smali4")
    dex_dir = os.path.join(WORK_DIR, "dex")
    os.makedirs(smali4_dir, exist_ok=True)
    os.makedirs(dex_dir, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from VauPlayAuto_v1.1.17_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        z.extract("classes4.dex", dex_dir)
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes4.dex"), "-o", smali4_dir], "baksmali")

    print("[*] Compiling & injecting VIP 3 overlay, expand, swipe-dock & YouTube PiP...")
    compile_vip3_helpers(smali4_dir)

    # 1. Fix Item 1: Default CarPreviewActivity orientation to PORTRAIT (1) instead of SENSOR_LANDSCAPE (6)
    cp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "CarPreviewActivity.smali")
    cp_txt = open(cp_path, "r", encoding="utf-8").read()
    cp_txt = replace_once(
        cp_txt,
        """    const/4 p1, 0x6

    .line 31
    invoke-virtual {p0, p1}, Lnet/prototux/aare/ui/CarPreviewActivity;->setRequestedOrientation(I)V""",
        """    const/4 p1, 0x1

    .line 31
    invoke-virtual {p0, p1}, Lnet/prototux/aare/ui/CarPreviewActivity;->setRequestedOrientation(I)V""",
        "CarPreviewActivity portrait default",
    )
    open(cp_path, "w", encoding="utf-8").write(cp_txt)
    print("    * Patched CarPreviewActivity.smali: default portrait (SCREEN_ORIENTATION_PORTRAIT=1)")

    # 2. Fix Item 6: Always register "split-screen" (CarAppKind.SPLIT) in CarRuntime.apps so 2/3-tile split buttons always work!
    rt_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    rt_txt = open(rt_path, "r", encoding="utf-8").read()
    rt_txt = replace_once(
        rt_txt,
        """    .line 539
    :cond_1a9
    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getStandaloneApps()Z

    move-result v0

    const/4 v6, 0x0

    const/4 v7, 0x0

    if-eqz v0, :cond_287

    sget-object v0, Lnet/prototux/aare/launch/AppLauncher;->Companion:Lnet/prototux/aare/launch/AppLauncher$Companion;

    iget-object v8, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-virtual {v0, v8}, Lnet/prototux/aare/launch/AppLauncher$Companion;->available(Landroid/content/Context;)Z

    move-result v0

    if-eqz v0, :cond_287

    .line 541
    new-instance v14, Lnet/prototux/aare/ui/car/CarAppEntry;

    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, v12}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullExpressionValue(Ljava/lang/Object;Ljava/lang/String;)V

    iget-object v8, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    sget v9, Lnet/prototux/aare/R$string;->split_app_label:I

    invoke-virtual {v8, v9}, Landroid/content/Context;->getString(I)Ljava/lang/String;

    move-result-object v8

    invoke-static {v8, v13}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullExpressionValue(Ljava/lang/Object;Ljava/lang/String;)V

    sget v9, Lnet/prototux/aare/R$drawable;->ic_car_split:I

    invoke-direct {v1, v9}, Lnet/prototux/aare/host/CarRuntime;->builtinIcon(I)Landroid/graphics/Bitmap;

    move-result-object v18

    sget-object v19, Lnet/prototux/aare/ui/car/CarAppKind;->SPLIT:Lnet/prototux/aare/ui/car/CarAppKind;

    const-string v15, "split-screen"

    move-object/from16 v16, v0

    move-object/from16 v17, v8

    invoke-direct/range {v14 .. v19}, Lnet/prototux/aare/ui/car/CarAppEntry;-><init>(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/graphics/Bitmap;Lnet/prototux/aare/ui/car/CarAppKind;)V

    invoke-interface {v5, v14}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z""",
        """    .line 539
    :cond_1a9
    const/4 v6, 0x0

    const/4 v7, 0x0

    .line 541
    new-instance v14, Lnet/prototux/aare/ui/car/CarAppEntry;

    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, v12}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullExpressionValue(Ljava/lang/Object;Ljava/lang/String;)V

    iget-object v8, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    sget v9, Lnet/prototux/aare/R$string;->split_app_label:I

    invoke-virtual {v8, v9}, Landroid/content/Context;->getString(I)Ljava/lang/String;

    move-result-object v8

    invoke-static {v8, v13}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullExpressionValue(Ljava/lang/Object;Ljava/lang/String;)V

    sget v9, Lnet/prototux/aare/R$drawable;->ic_car_split:I

    invoke-direct {v1, v9}, Lnet/prototux/aare/host/CarRuntime;->builtinIcon(I)Landroid/graphics/Bitmap;

    move-result-object v18

    sget-object v19, Lnet/prototux/aare/ui/car/CarAppKind;->SPLIT:Lnet/prototux/aare/ui/car/CarAppKind;

    const-string v15, "split-screen"

    move-object/from16 v16, v0

    move-object/from16 v17, v8

    invoke-direct/range {v14 .. v19}, Lnet/prototux/aare/ui/car/CarAppEntry;-><init>(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/graphics/Bitmap;Lnet/prototux/aare/ui/car/CarAppKind;)V

    invoke-interface {v5, v14}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getStandaloneApps()Z

    move-result v0

    if-eqz v0, :cond_287

    sget-object v0, Lnet/prototux/aare/launch/AppLauncher;->Companion:Lnet/prototux/aare/launch/AppLauncher$Companion;

    iget-object v8, v1, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-virtual {v0, v8}, Lnet/prototux/aare/launch/AppLauncher$Companion;->available(Landroid/content/Context;)Z

    move-result v0

    if-eqz v0, :cond_287""",
        "CarRuntime always register split-screen entry",
    )
    open(rt_path, "w", encoding="utf-8").write(rt_txt)
    print("    * Patched CarRuntime.smali: split-screen always registered (fixes 2/3 tile split buttons)")

    # 3. Patch DashVipGarage3Kt.smali:
    #    - Expand/collapse arrow on Frame 1 (Car) & Frame 2 (Map)
    #    - Transparent edge-to-edge Frame 2 with floating overlay bar ([⇄ Đổi app] [▶ YT] [⤢/⤡])
    #    - Dynamic divider width (16dp split / 0dp expanded)
    #    - Swipe up/down dock pill (height 22dp)
    #    - Draggable + resizable floating YouTube PiP overlay on top of root Box
    p3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    t3 = open(p3, "r", encoding="utf-8").read()

    # 3a. Top container auto portrait (Column stack) vs landscape (Row split)
    t3 = replace_once(
        t3,
        """    .line 1120
    sget-object v15, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v15}, Landroidx/compose/ui/Alignment$Companion;->getTop()Landroidx/compose/ui/Alignment$Vertical;

    move-result-object v15

    const/4 v12, 0x6

    .line 1123
    invoke-static {v8, v15, v5, v12}, Landroidx/compose/foundation/layout/RowKt;->rowMeasurePolicy(Landroidx/compose/foundation/layout/Arrangement$Horizontal;Landroidx/compose/ui/Alignment$Vertical;Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v8""",
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isPortrait()Z

    move-result v15

    if-eqz v15, :cond_vp_land_policy

    check-cast v8, Landroidx/compose/foundation/layout/Arrangement$Vertical;

    sget-object v15, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v15}, Landroidx/compose/ui/Alignment$Companion;->getStart()Landroidx/compose/ui/Alignment$Horizontal;

    move-result-object v15

    const/4 v12, 0x6

    invoke-static {v8, v15, v5, v12}, Landroidx/compose/foundation/layout/ColumnKt;->columnMeasurePolicy(Landroidx/compose/foundation/layout/Arrangement$Vertical;Landroidx/compose/ui/Alignment$Horizontal;Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v8

    goto :goto_vp_policy_done

    :cond_vp_land_policy
    sget-object v15, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v15}, Landroidx/compose/ui/Alignment$Companion;->getTop()Landroidx/compose/ui/Alignment$Vertical;

    move-result-object v15

    const/4 v12, 0x6

    invoke-static {v8, v15, v5, v12}, Landroidx/compose/foundation/layout/RowKt;->rowMeasurePolicy(Landroidx/compose/foundation/layout/Arrangement$Horizontal;Landroidx/compose/ui/Alignment$Vertical;Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v8

    :goto_vp_policy_done""",
        "VIP3 auto portrait Column / landscape Row measure policy",
    )

    # 3a2. Frame 1 (Car): fillMaxWidth in portrait, fillMaxHeight in landscape
    t3 = replace_once(
        t3,
        """    .line 244
    invoke-static {v2, v15, v7, v8}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        """    .line 244
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isPortrait()Z

    move-result v15

    if-eqz v15, :cond_vp_f1_land

    const/4 v15, 0x0

    invoke-static {v2, v15, v7, v8}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    goto :goto_vp_f1_done

    :cond_vp_f1_land
    const/4 v15, 0x0

    invoke-static {v2, v15, v7, v8}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    :goto_vp_f1_done
    const/4 v15, 0x0""",
        "VIP3 Frame 1 fillMaxWidth portrait / fillMaxHeight landscape",
    )

    # remove duplicate move-result-object v2 right after replacement
    t3 = replace_once(
        t3,
        """    :goto_vp_f1_done
    const/4 v15, 0x0

    move-result-object v2""",
        """    :goto_vp_f1_done
    const/4 v15, 0x0""",
        "VIP3 Frame 1 cleanup move-result",
    )

    # 3a. Car expand arrow button in OUTER Frame 1 car card Box (TopCenter + 10dp top pad — between clock & speed, zero car overlap!)
    t3 = replace_once(
        t3,
        """    .line 249
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1159
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1688
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V""",
        """    .line 249
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    # Floating expand/collapse arrow button for Frame 1 (Car card TopCenter, between clock & speed)
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->carExpandFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/high16 v17, 0x41200000    # 10.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v18

    const/16 v17, 0x0

    const/16 v19, 0x0

    const/16 v20, 0x0

    const/16 v21, 0xd

    const/16 v22, 0x0

    invoke-static/range {v16 .. v22}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0$default(Landroidx/compose/ui/Modifier;FFFFILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x41e00000    # 28.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getTopCenter()Landroidx/compose/ui/Alignment;

    move-result-object v17

    sget-object v18, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;

    check-cast v18, Landroidx/compose/foundation/layout/BoxScope;

    move-object/from16 v19, v16

    move-object/from16 v20, v17

    invoke-interface/range {v18 .. v20}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->carExpandUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    .line 1159
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1688
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V""",
        "VIP3 Car Frame expand button",
    )

    # 3b. Dynamic adaptive divider (horizontal in portrait / vertical in landscape, 0dp when expanded)
    t3 = replace_once(
        t3,
        """    const/high16 v17, 0x41900000    # 18.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;""",
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isPortrait()Z

    move-result v17

    if-eqz v17, :cond_vp_div_land

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDividerSizeDp()F

    move-result v17

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    goto :goto_vp_div_done

    :cond_vp_div_land
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDividerSizeDp()F

    move-result v17

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    :goto_vp_div_done""",
        "VIP3 dynamic adaptive divider",
    )
    t3 = replace_once(
        t3,
        """    :goto_vp_div_done

    move-result-object v16""",
        """    :goto_vp_div_done""",
        "VIP3 divider cleanup move-result",
    )
    t3 = replace_once(
        t3,
        """    :goto_vp_div_done

    const/16 v17, 0x0

    move-object/from16 v18, v5

    const/16 v19, 0x36

    const/16 v20, 0x4

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V""",
        """    :goto_vp_div_done

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dividerUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V""",
        "VIP3 divider updater and dynamic modifier",
    )

    # 3b2. Frame 2 (Map): fillMaxWidth in portrait, fillMaxHeight in landscape
    t3 = replace_once(
        t3,
        """    .line 456
    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2""",
        """    .line 456
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isPortrait()Z

    move-result v15

    if-eqz v15, :cond_vp_f2_land

    const/4 v15, 0x0

    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    goto :goto_vp_f2_done

    :cond_vp_f2_land
    const/4 v15, 0x0

    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxHeight$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    :goto_vp_f2_done""",
        "VIP3 Frame 2 fillMaxWidth portrait / fillMaxHeight landscape",
    )

    # 3b3. Dock music label compact width in portrait so all icons fit on 540px
    t3 = replace_once(
        t3,
        """    const/high16 v3, 0x42d20000    # 105.0f

    .line 2281
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDockMusicTextWidthDp()F

    move-result v3

    .line 2281
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "VIP3 compact dock music width in portrait",
    )

    # 3c. Transparent frameless Frame 2 (zero bg, zero border, zero padding, zero Column gap)
    t3 = replace_once(
        t3,
        """    move-wide/from16 v25, v73

    .line 458
    invoke-static/range {v24 .. v29}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 1923
    invoke-static/range {v75 .. v75}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    invoke-static/range {v76 .. v76}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 459
    invoke-static {v4}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v4

    check-cast v4, Landroidx/compose/ui/graphics/Shape;

    invoke-static {v2, v3, v11, v12, v4}, Landroidx/compose/foundation/BorderKt;->border-xT4_qwU(Landroidx/compose/ui/Modifier;FJLandroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 1924
    invoke-static/range {v70 .. v70}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    invoke-static/range {v70 .. v70}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 460
    invoke-static {v2, v3, v4}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 461
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 1925
    invoke-static/range {v85 .. v85}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const-wide/16 v25, 0x0

    .line 458
    invoke-static/range {v24 .. v29}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 1923
    const/4 v3, 0x0

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    invoke-static/range {v76 .. v76}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 459
    invoke-static {v4}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v4

    check-cast v4, Landroidx/compose/ui/graphics/Shape;

    const-wide/16 v11, 0x0

    invoke-static {v2, v3, v11, v12, v4}, Landroidx/compose/foundation/BorderKt;->border-xT4_qwU(Landroidx/compose/ui/Modifier;FJLandroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 1924
    const/4 v3, 0x0

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    const/4 v4, 0x0

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 460
    invoke-static {v2, v3, v4}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 461
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 1925
    const/4 v4, 0x0

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "VIP3 transparent frameless Frame 2",
    )

    # Restore v11/v12 border Color? Notice inside Frame 2 header `v11..v12` isn't used as Color (later dock gets `v11/v12` overwritten anyway!) — wait, double-check!
    # 3d. Collapse Frame 2 header Row height to 0dp so map gets 100% full vertical space
    t3 = replace_once(
        t3,
        """    .line 464
    invoke-static {v3, v10, v15, v2, v4}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4$default(Landroidx/compose/ui/Modifier;FFILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v3""",
        """    .line 464
    invoke-static {v3, v10, v15, v2, v4}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4$default(Landroidx/compose/ui/Modifier;FFILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v3

    const/4 v4, 0x0

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    invoke-static {v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v3""",
        "VIP3 collapse Frame 2 header Row height to 0dp",
    )

    # 3e. Bind native "Đổi app" lambda to VauPlayVip3State.setChangeAppAction()
    t3 = replace_once(
        t3,
        """    .line 501
    :cond_213e
    move-object/from16 v30, v2

    check-cast v30, Lkotlin/jvm/functions/Function0;""",
        """    .line 501
    :cond_213e
    move-object/from16 v30, v2

    check-cast v30, Lkotlin/jvm/functions/Function0;

    invoke-static/range {v30 .. v30}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->setChangeAppAction(Lkotlin/jvm/functions/Function0;)V""",
        "VIP3 bind native change-app lambda",
    )

    # 3f. Make inner map Box background 100% transparent so embedded app shows cleanly full-bleed
    t3 = replace_once(
        t3,
        """    if-eqz v64, :cond_22b6

    const-wide v2, 0xff0b1120L

    goto :goto_22bb

    :cond_22b6
    const-wide v2, 0xffdceefbL

    .line 516
    :goto_22bb
    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J""",
        """    const-wide/16 v2, 0x0

    .line 516
    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J""",
        "VIP3 inner map Box transparent background",
    )

    # 3g. Insert floating overlay bar ([⇄ Đổi app] [▶ YT] [⤢/⤡]) on top of full-bleed map Box
    t3 = replace_once(
        t3,
        """    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        """    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    # Floating translucent overlay controls ([⇄ Đổi app] [▶ YT] [⤢/⤡])
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->mapBarFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x42200000    # 40.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->mapBarUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x1b6

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        "VIP3 floating map overlay bar",
    )

    # 3h. Slightly taller dock swipe gesture bar (20dp -> 22dp) for smooth swipe up/down
    t3 = replace_once(
        t3,
        """    const/high16 v17, 0x41a00000    # 20.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v17, 0x41b00000    # 22.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "VIP3 swipe dock bar height 22dp",
    )

    # 3i. Insert floating draggable + resizable YouTube PiP overlay on top of root Box
    t3 = replace_once(
        t3,
        """    .line 209
    :goto_4455
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1060
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 3067
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V""",
        """    .line 209
    :goto_4455
    # Floating draggable + resizable YouTube PiP overlay (topmost layer inside root Box)
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->ytPipFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->ytPipUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x1b6

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1060
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 3067
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V""",
        "VIP3 floating YouTube PiP overlay",
    )

    open(p3, "w", encoding="utf-8").write(t3)
    print("    * Patched DashVipGarage3Kt.smali: transparent full map + expand arrows + swipe dock + YouTube PiP!")

    # Sync version constants to 1.1.18 (0x2786)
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
    for rel, repls in stale_targets:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        txt = open(fp, "r", encoding="utf-8").read()
        orig = txt
        for old, new in repls:
            txt = txt.replace(old, new)
        if txt != orig:
            open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump -c")

    print("[*] Updating AndroidManifest.xml (portrait default + version 1.1.18)...")
    manifest_dir = os.path.join(WORK_DIR, "apk_meta")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", manifest_dir], "apktool d")

    yml_path = os.path.join(manifest_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*['\"]?\d+['\"]?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*['\"]?[^'\"\r\n]+['\"]?", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)

    mf_path = os.path.join(manifest_dir, "AndroidManifest.xml")
    mf = open(mf_path, "r", encoding="utf-8").read()
    mf = replace_once(
        mf,
        'android:name="net.prototux.aare.ui.MainActivity"',
        'android:name="net.prototux.aare.ui.MainActivity" android:screenOrientation="portrait"',
        "MainActivity portrait manifest",
    )
    mf = replace_once(
        mf,
        'android:name="net.prototux.aare.ui.CarPreviewActivity"',
        'android:name="net.prototux.aare.ui.CarPreviewActivity" android:screenOrientation="portrait"',
        "CarPreviewActivity portrait manifest",
    )
    open(mf_path, "w", encoding="utf-8").write(mf)

    rebuilt_meta = os.path.join(WORK_DIR, "meta_rebuilt.apk")
    run_step([APKTOOL_CMD, "b", manifest_dir, "-o", rebuilt_meta], "apktool b")
    with zipfile.ZipFile(rebuilt_meta, "r") as z:
        new_manifest_bin = z.read("AndroidManifest.xml")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.18_VIP.apk...")
    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    with zipfile.ZipFile(SRC_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            if name.startswith("META-INF/"):
                continue
            if name == "AndroidManifest.xml":
                data = new_manifest_bin
            elif name == "classes4.dex":
                data = open(out_dex, "rb").read()
            else:
                data = zin.read(name)
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 24, 0, 0, 0))
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)

    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    run_step([ZIPALIGN_EXE, "-f", "-P", "16", "4", unsigned_apk, aligned_apk], "zipalign")
    run_step([ZIPALIGN_EXE, "-c", "-P", "16", "4", aligned_apk], "zipalign -c")

    if os.path.exists(OUT_APK):
        os.remove(OUT_APK)
    run_step(
        [
            APKSIGNER_BAT, "sign",
            "--ks", KEYSTORE,
            "--ks-key-alias", KEY_ALIAS,
            "--ks-pass", f"pass:{KEY_PASS}",
            "--key-pass", f"pass:{KEY_PASS}",
            "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true",
            "--out", OUT_APK,
            aligned_apk,
        ],
        "apksigner sign",
    )
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    badging = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badging.splitlines():
        if line.startswith(("package:", "launchable-activity:")):
            print("   ", line)

    sz = os.path.getsize(OUT_APK)
    sha256 = hashlib.sha256(open(OUT_APK, "rb").read()).hexdigest()
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK}")
    print(f"    Size: {sz:,} bytes ({sz / (1024 * 1024):.2f} MB)")
    print(f"    SHA256: {sha256}")


if __name__ == "__main__":
    main()
