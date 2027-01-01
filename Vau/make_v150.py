import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.4.4_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.5.0_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v150_run")

MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
JAVA_STUBS = os.path.join(BASE_DIR, "java_stubs")
RES_EXTRAS = os.path.join(BASE_DIR, "res_extras")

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

OLD_VER_NAME = "1.4.4"
NEW_VER_NAME = "1.5.0"
OLD_VER_CODE = 10404
NEW_VER_CODE = 10500
OLD_VER_CODE_HEX = "0x28a4"
NEW_VER_CODE_HEX = "0x2904"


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


def compile_helpers(smali4_dir):
    stubs_src = os.path.join(WORK_DIR, "stubs_src")
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_src, stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    pkg_aare = os.path.join(stubs_src, "net", "prototux", "aare")
    pkg_vp = os.path.join(pkg_aare, "vauplay")
    pkg_car = os.path.join(pkg_aare, "car")
    pkg_host = os.path.join(pkg_aare, "host")
    for p in (pkg_aare, pkg_vp, pkg_car, pkg_host):
        os.makedirs(p, exist_ok=True)

    with open(os.path.join(pkg_aare, "Settings.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare;\n"
            "import android.content.Context;\n"
            "public final class Settings {\n"
            "    public Settings(Context context) {}\n"
            "    public final String getDashboardStyle() { return \"vip_garage\"; }\n"
            "    public final String getVipCarModel() { return \"\"; }\n"
            "    public final String getVipCarPaint() { return \"original\"; }\n"
            "    public final boolean getVietmapBubble() { return false; }\n"
            "    public final boolean getVerboseProtocolLog() { return false; }\n"
            "    public final String getVietmapStyle() { return \"sign\"; }\n"
            "    public final void setVietmapStyle(String v) {}\n"
            "    public final String getVietmapSize() { return \"medium\"; }\n"
            "    public final void setVietmapSize(String v) {}\n"
            "    public final String getAssistantPackage() { return \"aare:voice\"; }\n"
            "    public final void setAssistantPackage(String v) {}\n"
            "}\n"
        )

    with open(os.path.join(pkg_car, "VietmapSpeed.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.car;\n"
            "import android.content.Context;\n"
            "public final class VietmapSpeed {\n"
            "    public enum Status { OFF, NOT_INSTALLED, NO_WIDGET, NO_PERMISSION, READY }\n"
            "    public static final class Reading {\n"
            "        public final Integer getSpeed() { return null; }\n"
            "        public final Integer getLimit() { return null; }\n"
            "        public final boolean getOver() { return false; }\n"
            "    }\n"
            "    public static final VietmapSpeed INSTANCE = new VietmapSpeed();\n"
            "    public final Integer parseNumber$app(CharSequence text) { return null; }\n"
            "    public final void retry(Context context) {}\n"
            "    public static void publishReading(Integer speed, Integer limit) {}\n"
            "    public static void publishStatus(int code) {}\n"
            "}\n"
        )

    with open(os.path.join(pkg_host, "AssistantApp.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.host;\n"
            "import android.graphics.Bitmap;\n"
            "public final class AssistantApp {\n"
            "    public final String getPackageName() { return \"\"; }\n"
            "    public final String getLabel() { return \"\"; }\n"
            "    public final Bitmap getIcon() { return null; }\n"
            "    public final boolean getHasCarApp() { return false; }\n"
            "}\n"
        )

    with open(os.path.join(pkg_vp, "VauPlayMods.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import android.content.Context;\n"
            "public final class VauPlayMods {\n"
            "    public static String getSpeedAppPackage(Context ctx) { return \"com.chisadin.linhtinh\"; }\n"
            "    public static void setSpeedAppPackage(Context ctx, String pkg) {}\n"
            "}\n"
        )

    with open(os.path.join(pkg_vp, "VauPlayVip3State.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import kotlin.Unit;\n"
            "import kotlin.jvm.functions.Function0;\n"
            "public final class VauPlayVip3State {\n"
            "    public static Object getCarRuntime() { return null; }\n"
            "    public static String getMapHudYoutubePkg() { return null; }\n"
            "    public static void setMapHudYoutubePkg(String pkg) {}\n"
            "    public static void closeMapHudYoutube() {}\n"
            "    public static boolean isMapHudYoutubeLarge() { return false; }\n"
            "    public static void toggleMapHudYoutubeLarge() {}\n"
            "    public static void setDockVisible(boolean visible) {}\n"
            "    public static Function0<Unit> backAction() { return null; }\n"
            "}\n"
        )

    stub_files = [
        os.path.join(JAVA_STUBS, "kotlin", "Unit.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function1.java"),
        os.path.join(JAVA_STUBS, "androidx", "compose", "runtime", "MutableState.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(pkg_aare, "Settings.java"),
        os.path.join(pkg_car, "VietmapSpeed.java"),
        os.path.join(pkg_host, "AssistantApp.java"),
        os.path.join(pkg_vp, "VauPlayMods.java"),
        os.path.join(pkg_vp, "VauPlayVip3State.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    java_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWazeSpeedBridge.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayLuxAiOrb.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVoiceFast.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlaySpeedBubbleView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlaySpeedSettingsView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAssistantSettingsView.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *java_files],
        "javac helpers",
    )

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step(
        [D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files],
        "d8 helpers",
    )
    run_step(
        [JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali],
        "baksmali helpers",
    )

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    prefixes = (
        "VauPlayWazeSpeedBridge",
        "VauPlayLuxAiOrb",
        "VauPlayVoiceFast",
        "VauPlaySpeedBubbleView",
        "VauPlaySpeedSettingsView",
        "VauPlayAssistantSettingsView",
        "VauPlaySpeedOverlayHost",
        "VauPlaySpeedSettingsHost",
        "VauPlayAssistantSettingsHost",
    )
    for f in os.listdir(vp_dir):
        if f.endswith(".smali") and any(f.startswith(p) for p in prefixes):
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

    write_compose_hosts(vp_dir)
    print(f"    * Recompiled & injected {copied} smali files + 3 Compose AndroidView hosts")


def write_compose_hosts(vp_dir):
    # 1. VauPlaySpeedOverlayHost -> embeds 8-style VauPlaySpeedBubbleView inside VietmapBubble
    overlay_host = """.class public final Lnet/prototux/aare/vauplay/VauPlaySpeedOverlayHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/car/VietmapSpeed$Reading;Ljava/lang/String;FLandroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x56415561

    invoke-interface {p3, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlaySpeedBubbleView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    invoke-static {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlaySpeedBubbleView;->updaterFor(Lnet/prototux/aare/car/VietmapSpeed$Reading;Ljava/lang/String;F)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p3}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlaySpeedOverlayHost.smali"), "w", encoding="utf-8").write(overlay_host)

    # 2. VauPlaySpeedSettingsHost -> embeds 2-app icon picker + 8-style visual grid + 3 size pills
    speed_settings_host = """.class public final Lnet/prototux/aare/vauplay/VauPlaySpeedSettingsHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/Settings;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x56415562

    invoke-interface {p3, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlaySpeedSettingsView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlaySpeedSettingsView;->updaterFor(Lnet/prototux/aare/Settings;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p3}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlaySpeedSettingsHost.smali"), "w", encoding="utf-8").write(speed_settings_host)

    # 3. VauPlayAssistantSettingsHost -> embeds LuxCar-style Trợ lý VAUPLAY UI
    assist_settings_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayAssistantSettingsHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Ljava/lang/String;Lnet/prototux/aare/Settings;Ljava/util/List;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V
    .registers 11

    const v0, 0x56415563

    invoke-interface {p4, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayAssistantSettingsView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0, p1, p2, p3}, Lnet/prototux/aare/vauplay/VauPlayAssistantSettingsView;->updaterFor(Ljava/lang/String;Lnet/prototux/aare/Settings;Ljava/util/List;Landroidx/compose/runtime/MutableState;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p4

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p4}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayAssistantSettingsHost.smali"), "w", encoding="utf-8").write(assist_settings_host)


def patch_vietmap_bubble(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "VietmapBubbleKt.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    start_marker = '    const-string v4, "C:VietmapBubble.kt#kgdz4p"\n\n    .line 104\n    invoke-static {v5, v0, v4}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V\n\n'
    end_marker = '    .line 104\n    :goto_31b\n    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V'
    i1 = txt.find(start_marker)
    i2 = txt.find(end_marker)
    if i1 == -1 or i2 == -1 or i2 <= i1:
        raise RuntimeError(f"Could not find VietmapBubble switch markers: {i1}..{i2}")

    new_inner = (
        start_marker
        + "    invoke-static {v2, v1, v3, v5}, Lnet/prototux/aare/vauplay/VauPlaySpeedOverlayHost;->render(Lnet/prototux/aare/car/VietmapSpeed$Reading;Ljava/lang/String;FLandroidx/compose/runtime/Composer;)V\n\n"
        + "    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"
    )
    txt = txt[:i1] + new_inner + txt[i2 + len(end_marker):]

    switch_data = """    nop

    :sswitch_data_33e
    .sparse-switch
        0x5d950f9 -> :sswitch_2ec
        0x32e13892 -> :sswitch_2d0
        0x3f738da1 -> :sswitch_2b4
        0x62f8ee18 -> :sswitch_298
    .end sparse-switch"""
    txt = replace_once(txt, switch_data, "", "VietmapBubbleKt remove old sparse-switch data")
    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Hooked VietmapBubbleKt -> 8-style VauPlaySpeedOverlayHost")


def patch_main_activity_settings(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "MainActivityKt.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # 1) SpeedBubbleSettings$lambda$14 -> replace WazeModPackageRow + old 5-choice/3-choice lists
    sp_start = "    :goto_1e9\n    invoke-static {v5}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->WazeModPackageRow(Landroidx/compose/runtime/Composer;)V\n"
    sp_end = "    .line 1149\n    invoke-static/range {p0 .. p5}, Lnet/prototux/aare/ui/MainActivityKt;->Choices(Ljava/lang/String;Ljava/util/List;Ljava/lang/String;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V\n"
    s1 = txt.find(sp_start)
    s2 = txt.find(sp_end, s1 if s1 != -1 else 0)
    if s1 == -1 or s2 == -1:
        raise RuntimeError(f"Could not find SpeedBubbleSettings hooks: {s1}..{s2}")

    sp_replacement = """    :goto_1e9
    move-object/from16 v1, p0

    move-object/from16 v2, p5

    move-object/from16 v3, p6

    invoke-static {v1, v2, v3, v5}, Lnet/prototux/aare/vauplay/VauPlaySpeedSettingsHost;->render(Lnet/prototux/aare/Settings;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V

    const/high16 v8, 0x41000000    # 8.0f

    const/4 v13, 0x6

    const/4 v0, 0x0
"""
    txt = txt[:s1] + sp_replacement + txt[s2 + len(sp_end):]

    # 2) AssistantCard$lambda$5 -> replace old AssistantRow list with LuxCar Assistant UI
    as_start = "    :cond_30\n    const/4 v3, 0x0\n\n    if-eqz v0, :cond_68\n"
    as_end = "    .line 1499\n    invoke-interface {v8}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V\n"
    a1 = txt.find(as_start)
    a2 = txt.find(as_end, a1 if a1 != -1 else 0)
    if a1 == -1 or a2 == -1:
        raise RuntimeError(f"Could not find AssistantCard hooks: {a1}..{a2}")

    as_replacement = """    :cond_30
    move-object/from16 v0, p0

    move-object/from16 v1, p1

    move-object/from16 v2, p2

    move-object/from16 v3, p4

    move-object/from16 v4, p5

    invoke-static {v0, v1, v2, v3, v4}, Lnet/prototux/aare/vauplay/VauPlayAssistantSettingsHost;->render(Ljava/lang/String;Lnet/prototux/aare/Settings;Ljava/util/List;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V

    const/4 v6, 0x6

    const/4 v10, 0x0

    move-object/from16 v8, p5
"""
    txt = txt[:a1] + as_replacement + txt[a2 + len(as_end):]

    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Hooked MainActivityKt SpeedBubbleSettings & AssistantCard -> LuxCar Views")


def strip_waze_mod_labels_in_smali(smali4_dir):
    # DashboardPrimitivesKt.smali
    dp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardPrimitivesKt.smali")
    txt = open(dp, "r", encoding="utf-8").read()
    txt = txt.replace('const-string v2, "Waze Mod (Chisadin)"', 'const-string v2, "Waze"')
    txt = txt.replace('const-string v2, "Waze Mod"', 'const-string v2, "Waze"')
    open(dp, "w", encoding="utf-8").write(txt)

    # VauPlayModsUi.smali
    ui = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayModsUi.smali")
    if os.path.exists(ui):
        ut = open(ui, "r", encoding="utf-8").read()
        ut = ut.replace(
            "Waze Mod cho thi\\u1ebft b\\u1ecb (com.chisadin.linhtinh \\u00b7 com.waze)",
            "Waze / Vietmap Live (com.chisadin.linhtinh \\u00b7 vn.vietmap.live)",
        )
        open(ui, "w", encoding="utf-8").write(ut)
    print("    * Cleaned 'Waze Mod' UI labels in smali")


def patch_resources(dec_dir):
    # 1) Copy chat_assistant_bot.webp from res_extras
    src_bot = os.path.join(RES_EXTRAS, "drawable-nodpi", "chat_assistant_bot.webp")
    if not os.path.exists(src_bot):
        raise RuntimeError(f"Missing {src_bot}")
    dst_dir = os.path.join(dec_dir, "res", "drawable-nodpi")
    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src_bot, os.path.join(dst_dir, "chat_assistant_bot.webp"))

    # 2) Patch values-vi/strings.xml
    vi_path = os.path.join(dec_dir, "res", "values-vi", "strings.xml")
    vi = open(vi_path, "r", encoding="utf-8").read()
    vi_replacements = [
        (
            '<string name="assistant_settings_title">Trợ lý giọng nói</string>',
            '<string name="assistant_settings_title">Ra lệnh bằng giọng nói</string>',
        ),
        (
            '<string name="vietmap_title">Cảnh báo tốc độ Waze Mod</string>',
            '<string name="vietmap_title">Cảnh báo tốc độ</string>',
        ),
        (
            '<string name="vietmap_allow_title">Cho phép đọc widget Waze Mod</string>',
            '<string name="vietmap_allow_title">Cho phép đọc widget tốc độ</string>',
        ),
        (
            '<string name="vietmap_install_title">Cài Waze Mod cho thiết bị</string>',
            '<string name="vietmap_install_title">Cài app cảnh báo tốc độ cho thiết bị</string>',
        ),
        (
            '<string name="vietmap_install_subtitle">Hỗ trợ gói com.chisadin.linhtinh và com.waze. Chạm để tải / cài Waze Mod cho thiết bị hoặc mở ứng dụng.</string>',
            '<string name="vietmap_install_subtitle">Hỗ trợ Waze và Vietmap Live. Chạm để chọn hoặc mở ứng dụng nguồn tốc độ.</string>',
        ),
        (
            '<string name="vietmap_no_widget">Waze Mod tự đồng bộ tốc độ qua thông báo &amp; GPS khi chạy</string>',
            '<string name="vietmap_no_widget">Nguồn tốc độ tự đồng bộ qua thông báo &amp; GPS khi chạy</string>',
        ),
        (
            '<string name="vietmap_ready_subtitle">Bong bóng tốc độ hoạt động cùng Waze Mod (com.chisadin.linhtinh / com.waze)</string>',
            '<string name="vietmap_ready_subtitle">Biển báo tốc độ đang hoạt động cùng Waze / Vietmap Live</string>',
        ),
        (
            '<string name="vietmap_toggle_subtitle">Vận tốc hiện tại và biển giới hạn tốc độ từ Waze Mod (com.chisadin.linhtinh / com.waze) nổi trên màn hình xe; chuyển đỏ khi quá tốc độ</string>',
            '<string name="vietmap_toggle_subtitle">Vận tốc hiện tại và biển giới hạn tốc độ từ Waze hoặc Vietmap Live nổi trên màn hình xe; chuyển đỏ khi quá tốc độ</string>',
        ),
        (
            '<string name="ds_nav_big_desc">Google Maps hoặc Waze Mod tự chuyển sang ô to nhất.</string>',
            '<string name="ds_nav_big_desc">Google Maps hoặc Waze tự chuyển sang ô to nhất.</string>',
        ),
        (
            'cảnh báo tốc độ Waze Mod (com.chisadin.linhtinh &amp; com.waze)',
            'cảnh báo tốc độ Waze &amp; Vietmap Live',
        ),
        (
            'Waze Mod &amp; Log Cục Bộ',
            'Biển báo 8 kiểu &amp; Trợ lý VAUPLAY',
        ),
    ]
    for old, new in vi_replacements:
        vi = replace_once(vi, old, new, f"values-vi: {old[:48]}")
    if re.search(r"waze\s*mod", vi, re.IGNORECASE):
        raise RuntimeError("Leftover Waze Mod in values-vi/strings.xml")
    open(vi_path, "w", encoding="utf-8").write(vi)

    # 3) Patch values/strings.xml (default/en)
    en_path = os.path.join(dec_dir, "res", "values", "strings.xml")
    en = open(en_path, "r", encoding="utf-8").read()
    en_replacements = [
        (
            '<string name="vietmap_title">Waze Mod speed alerts</string>',
            '<string name="vietmap_title">Speed alerts</string>',
        ),
        (
            '<string name="vietmap_allow_title">Allow reading Waze Mod widget</string>',
            '<string name="vietmap_allow_title">Allow reading speed widget</string>',
        ),
        (
            '<string name="vietmap_install_title">Install Waze Mod for device</string>',
            '<string name="vietmap_install_title">Install speed alert app</string>',
        ),
        (
            '<string name="vietmap_install_subtitle">Supports com.chisadin.linhtinh &amp; com.waze. Tap to install or open Waze Mod on this device.</string>',
            '<string name="vietmap_install_subtitle">Supports Waze &amp; Vietmap Live. Tap to select or open your speed app.</string>',
        ),
        (
            '<string name="vietmap_no_widget">Waze Mod uses live notification &amp; GPS speed reading automatically</string>',
            '<string name="vietmap_no_widget">Speed source uses live notification &amp; GPS reading automatically</string>',
        ),
        (
            '<string name="vietmap_ready_subtitle">Speed bubble is active with Waze Mod (com.chisadin.linhtinh / com.waze)</string>',
            '<string name="vietmap_ready_subtitle">Speed overlay is active with Waze / Vietmap Live</string>',
        ),
        (
            '<string name="vietmap_toggle_subtitle">Your live speed and Waze Mod speed limits (com.chisadin.linhtinh / com.waze) floating on the car screen; turns red when speeding</string>',
            '<string name="vietmap_toggle_subtitle">Your live speed and speed limit sign from Waze or Vietmap Live floating on the car screen; turns red when speeding</string>',
        ),
        (
            '<string name="ds_nav_big_desc">Google Maps or Waze Mod moves to the largest tile.</string>',
            '<string name="ds_nav_big_desc">Google Maps or Waze moves to the largest tile.</string>',
        ),
        (
            'Waze Mod speed alerts (com.chisadin.linhtinh &amp; com.waze)',
            'Waze &amp; Vietmap Live speed alerts',
        ),
    ]
    for old, new in en_replacements:
        en = replace_once(en, old, new, f"values/strings: {old[:48]}")
    if re.search(r"waze\s*mod", en, re.IGNORECASE):
        raise RuntimeError("Leftover Waze Mod in values/strings.xml")
    open(en_path, "w", encoding="utf-8").write(en)
    print("    * Copied chat_assistant_bot.webp & updated strings.xml (0 Waze Mod UI strings remaining)")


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

    print("[*] Extracting & disassembling classes4.dex from v1.4.4...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    compile_helpers(smali4_dir)
    patch_vietmap_bubble(smali4_dir)
    patch_main_activity_settings(smali4_dir)
    strip_waze_mod_labels_in_smali(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating resources & apktool.yml version -> {NEW_VER_NAME} ({NEW_VER_CODE})...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")
    patch_resources(dec_dir)

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)

    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print("[*] Repackaging (including resources.arsc + res/ + classes4.dex), aligning & signing v1.5.0...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
    with zipfile.ZipFile(SRC_APK, "r") as zin, \
         zipfile.ZipFile(res_apk, "r") as zres, \
         zipfile.ZipFile(unaligned_apk, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:

        written = set()
        # 1) Copy AndroidManifest.xml, resources.arsc, and all res/... entries from res_apk
        for rinfo in zres.infolist():
            fn = rinfo.filename
            if fn == "AndroidManifest.xml" or fn == "resources.arsc" or fn.startswith("res/"):
                data = zres.read(fn)
                zi = zipfile.ZipInfo(fn)
                if fn == "resources.arsc" or fn.endswith((".so", ".mp3")) or rinfo.compress_type == zipfile.ZIP_STORED:
                    zi.compress_type = zipfile.ZIP_STORED
                else:
                    zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data)
                written.add(fn)

        # 2) Copy remaining files from SRC_APK (classes*.dex, lib/, assets/, etc.), swapping classes4.dex
        for info in zin.infolist():
            fn = info.filename
            if fn.startswith("META-INF/") or fn in written:
                continue
            if fn == "classes4.dex":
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
            written.add(fn)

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
