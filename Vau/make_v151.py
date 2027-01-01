import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.5.0_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.5.1_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v151_run")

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

OLD_VER_NAME = "1.5.0"
NEW_VER_NAME = "1.5.1"
OLD_VER_CODE = 10500
NEW_VER_CODE = 10501
OLD_VER_CODE_HEX = "0x2904"
NEW_VER_CODE_HEX = "0x2905"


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
    pkg_ui_car = os.path.join(pkg_aare, "ui", "car")
    for p in (pkg_aare, pkg_vp, pkg_car, pkg_host, pkg_ui_car):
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

    with open(os.path.join(pkg_ui_car, "CarUiState.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.ui.car;\n"
            "public final class CarUiState {\n"
            "    public final String getDashboardNavPkg() { return \"\"; }\n"
            "    public final String getDashboardNavLabel() { return \"\"; }\n"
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
        os.path.join(pkg_ui_car, "CarUiState.java"),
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
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDualDialSpeedBadgeView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDualNavSwipeView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayNavArrowView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDevAutoManager.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *java_files],
        "javac helpers",
    )

    mods_jar = os.path.join(WORK_DIR, "mods_cls.jar")
    with zipfile.ZipFile(mods_jar, "w", compression=zipfile.ZIP_STORED) as zf:
        for r, _, fs in os.walk(mods_cls):
            for f in fs:
                if f.endswith(".class"):
                    full = os.path.join(r, f)
                    rel = os.path.relpath(full, mods_cls).replace("\\", "/")
                    zf.write(full, rel)
    run_step(
        [D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, mods_jar],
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
        "VauPlayDualDialSpeedBadgeView",
        "VauPlayDualDialSpeedBadgeHost",
        "VauPlayDualNavSwipeView",
        "VauPlayDualNavSwipeHost",
        "VauPlayNavArrow",
        "VauPlayDevAutoManager",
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
    print(f"    * Recompiled & injected {copied} smali files + DualDial hosts + DevAutoManager")


def write_compose_hosts(vp_dir):
    # 1. Speed limit badge embedded INSIDE DualSpeedDial km/h circle
    badge_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(ILandroidx/compose/runtime/Composer;)V
    .registers 8

    const v0, 0x56415571

    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->updaterFor(I)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p1

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayDualDialSpeedBadgeHost.smali"), "w", encoding="utf-8").write(badge_host)

    # 2. Horizontal swipe overlay inside DualNavDial circle
    nav_swipe_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeHost;
.super Ljava/lang/Object;


# direct methods
.method public static final renderOverlay(Lnet/prototux/aare/ui/car/CarUiState;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x56415572

    invoke-interface {p3, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->dialFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p3}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayDualNavSwipeHost.smali"), "w", encoding="utf-8").write(nav_swipe_host)

    # 3. Turn-by-turn Maneuver Arrow View inside DualNavDial
    nav_arrow_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayNavArrowHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/runtime/Composer;)V
    .registers 8

    const v0, 0x56415573

    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayNavArrowView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/high16 v2, 0x42000000    # 32.0f

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v2

    invoke-static {v1, v2}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayNavArrowView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p1

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayNavArrowHost.smali"), "w", encoding="utf-8").write(nav_arrow_host)


def patch_dash_map_dual_dial(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # 1) DualSpeedDial-aoAMqTM: Remove P,R,N,D,S Row and embed speed limit sign inside km/h circle
    prnds_start = """    .line 511
    sget-object v13, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;"""
    prnds_end = """    .line 1196
    invoke-static {v12}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"""

    i1 = txt.find(prnds_start)
    i2 = txt.find(prnds_end, i1 if i1 != -1 else 0)
    if i1 == -1 or i2 == -1 or i2 <= i1:
        raise RuntimeError(f"Could not find PRNDS row markers: {i1}..{i2}")

    # Preserve registers v50, v3, v0, v26..v27 needed after L11860; copy p0 (speed) into v1!
    prnds_replacement = """    const/high16 v50, 0x40800000    # 4.0f

    const v3, 0x3255a44b

    const-string v0, "CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo"

    move-wide/from16 v26, v4

    move/from16 v1, p0

    invoke-static {v1, v12}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeHost;->render(ILandroidx/compose/runtime/Composer;)V"""
    txt = txt[:i1] + prnds_replacement + txt[i2 + len(prnds_end):]

    # 2) DualNavDial-942rkJo: Add horizontal swipe overlay inside circular Box
    nav_anchor = """    .line 579
    invoke-static/range {v29 .. v29}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1325
    invoke-static/range {v29 .. v29}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1470
    invoke-interface/range {v29 .. v29}, Landroidx/compose/runtime/Composer;->endNode()V"""

    nav_replacement = """    .line 579
    invoke-static/range {v29 .. v29}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    move-object/from16 v7, p0

    move-object/from16 v8, p3

    move-object/from16 v9, p4

    move-object/from16 v10, v29

    invoke-static/range {v7 .. v10}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeHost;->renderOverlay(Lnet/prototux/aare/ui/car/CarUiState;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V

    .line 1325
    invoke-static/range {v29 .. v29}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1470
    invoke-interface/range {v29 .. v29}, Landroidx/compose/runtime/Composer;->endNode()V"""

    txt = replace_once(txt, nav_anchor, nav_replacement, "DualNavDial horizontal swipe overlay")

    # 3) Remove redundant top-right (60) SpeedLimitCircle next to GPS (speed limit is inside km/h dial)
    corner_speed_old = """    if-eqz p13, :cond_73a

    const v2, 0x62c8b95c

    .line 215"""
    corner_speed_new = """    goto :cond_73a

    const v2, 0x62c8b95c

    .line 215"""
    txt = replace_once(txt, corner_speed_old, corner_speed_new, "Remove top-right duplicate speed circle")

    # 4) Keep DualNavDial text ("Chỉ đường từ ..." & "Mở ...") defaulting to Google Maps / Waze even when YT is on main canvas
    txt = replace_once(
        txt,
        """    .line 568
    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardNavLabel()Ljava/lang/String;""",
        """    .line 568
    invoke-static {v1}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->resolveNavOnlyLabel(Lnet/prototux/aare/ui/car/CarUiState;)Ljava/lang/String;""",
        "DualNavDial 'Chỉ đường từ ...' label",
    )
    txt = replace_once(
        txt,
        """    .line 604
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v1, 0x42080000    # 34.0f""",
        """    .line 604
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v1, 0x42380000    # 46.0f""",
        "Enlarge DualNavDial turn arrow circle",
    )

    # 5) Replace static upward Navigation icon with VauPlayNavArrowHost (left/right/U-turn/bitmap arrow)
    old_arrow_icon = """    .line 610
    invoke-static {v12, v0, v1}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v0}, Landroidx/compose/material/icons/rounded/NavigationKt;->getNavigation(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v7

    move-wide v0, v9

    move-object v4, v11

    invoke-static/range {v35 .. v36}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v10

    sget-object v8, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v8, Landroidx/compose/ui/Modifier;

    const/high16 v9, 0x41a00000    # 20.0f

    .line 1417
    invoke-static {v9}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v9

    .line 610
    invoke-static {v8, v9}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v9

    const/16 v13, 0xdb0

    move-object v8, v14

    const/4 v14, 0x0

    move-object/from16 v16, v8

    const/4 v8, 0x0

    move-wide/from16 v41, v0

    move-object v0, v4

    move-object/from16 v4, v16

    move-wide/from16 v16, v41

    invoke-static/range {v7 .. v14}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V

    invoke-static {v12}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"""
    new_arrow_icon = """    .line 610
    invoke-static {v12, v0, v1}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    move-wide/from16 v16, v9

    move-object v0, v11

    move-object v4, v14

    move-object/from16 v7, p0

    move-object v8, v12

    invoke-static {v7, v8}, Lnet/prototux/aare/vauplay/VauPlayNavArrowHost;->render(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/runtime/Composer;)V

    invoke-static {v12}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"""
    txt = replace_once(txt, old_arrow_icon, new_arrow_icon, "DualNavDial directional turn arrow")

    # 6) Remove "Mở Maps" pill button and "Chạm bản đồ" text inside DualNavDial
    btn_start = """    move-object/from16 v12, v29

    .line 631
    sget-object v7, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    btn_end = """    invoke-static/range {v7 .. v32}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V

    .line 603"""
    b1 = txt.find(btn_start)
    b2 = txt.find(btn_end, b1 if b1 != -1 else 0)
    if b1 == -1 or b2 == -1 or b2 <= b1:
        raise RuntimeError(f"Could not find DualNavDial buttons block: {b1}..{b2}")
    txt = txt[:b1] + """    move-object/from16 v12, v29

    .line 603""" + txt[b2 + len(btn_end):]

    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Updated DashMapDualDialKt: directional turn arrows, removed 'Mở Maps'/'Chạm bản đồ', swipe + no corner badge")


def patch_youtube_fullscreen_canvas_and_guidance_and_default_hud(smali4_dir):
    # A) CarRuntime$actions$1: allow YouTube on main MAP_HUD canvas + force nav-only pkg in openNavFullScreen
    act_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$actions$1.smali")
    atxt = open(act_fp, "r", encoding="utf-8").read()
    old_yt_intercept = """    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne v0, v1, :cond_1d

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isYoutubePkg(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_1d

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->setMapHudYoutubePkg(Ljava/lang/String;)V

    return-void"""
    new_yt_direct = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->closeMapHudYoutube()V

    if-nez p1, :cond_1d"""
    atxt = replace_once(atxt, old_yt_intercept, new_yt_direct, "Route YouTube to main MAP_HUD canvas")

    old_open_nav = """.method public openNavFullScreen()V
    .registers 5

    .line 855
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardNavPkg()Ljava/lang/String;

    move-result-object v0"""
    new_open_nav = """.method public openNavFullScreen()V
    .registers 5

    .line 855
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardNavPkg()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->resolveNavOnlyPkg(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0"""
    atxt = replace_once(atxt, old_open_nav, new_open_nav, "openNavFullScreen uses Maps/Waze")
    open(act_fp, "w", encoding="utf-8").write(atxt)

    # C) CarRuntime.smali: do NOT override dashboardNavPkg back to Google Maps when YouTube is chosen on MAP_HUD!
    rt_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    rtxt = open(rt_fp, "r", encoding="utf-8").read()
    old_yt_block = """    :goto_6a
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isYoutubePkg(Ljava/lang/String;)Z

    move-result v1

    if-eqz v1, :cond_72

    const-string v0, "com.google.android.apps.maps"

    :cond_72"""
    new_yt_block = """    :goto_6a
    :cond_72"""
    rtxt = replace_once(rtxt, old_yt_block, new_yt_block, "Allow YouTube on main MAP_HUD canvas in CarRuntime")
    old_slot0 = """    const/4 v6, 0x0

    move-object v3, p0

    move-object v4, p1

    move-object v8, p2

    .line 1019
    invoke-static/range {v3 .. v10}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V"""
    new_slot0 = """    invoke-virtual {v5}, Ljava/lang/String;->hashCode()I

    move-result v3

    const v4, 0x56430000

    xor-int/2addr v3, v4

    invoke-interface {p2, v3}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {v5}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->slotForPackage(Ljava/lang/String;)I

    move-result v6

    move-object v3, p0

    move-object v4, p1

    move-object v8, p2

    .line 1019
    invoke-static/range {v3 .. v10}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V"""
    rtxt = replace_once(rtxt, old_slot0, new_slot0, "Per-package VirtualDisplay slot so Maps stays alive on swipe")
    open(rt_fp, "w", encoding="utf-8").write(rtxt)

    # D) CarRuntime$start$7$1.smali: deliver PhoneGuidance from standalone Maps/Waze whenever Trip == null
    g_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$start$7$1.smali")
    gtxt = open(g_fp, "r", encoding="utf-8").read()
    old_emit = """    const/4 p2, 0x0

    if-eqz p1, :cond_42

    .line 466
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$start$7$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getApps()Landroidx/compose/runtime/snapshots/SnapshotStateList;

    move-result-object v0

    check-cast v0, Ljava/lang/Iterable;

    .line 1111
    instance-of v1, v0, Ljava/util/Collection;

    if-eqz v1, :cond_1c

    move-object v1, v0

    check-cast v1, Ljava/util/Collection;

    invoke-interface {v1}, Ljava/util/Collection;->isEmpty()Z

    move-result v1

    if-nez v1, :cond_43

    .line 1112
    :cond_1c
    invoke-interface {v0}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_20
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_43

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Lnet/prototux/aare/ui/car/CarAppEntry;

    .line 466
    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getKind()Lnet/prototux/aare/ui/car/CarAppKind;

    move-result-object v2

    sget-object v3, Lnet/prototux/aare/ui/car/CarAppKind;->NAVIGATION:Lnet/prototux/aare/ui/car/CarAppKind;

    if-ne v2, v3, :cond_20

    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {p1}, Lnet/prototux/aare/notify/PhoneGuidance;->getPackageName()Ljava/lang/String;

    move-result-object v2

    invoke-static {v1, v2}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_20

    :cond_42
    move-object p1, p2

    .line 467
    :cond_43"""
    new_emit = """    const/4 p2, 0x0

    if-eqz p1, :cond_43

    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$start$7$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getTrip()Landroidx/car/app/navigation/model/Trip;

    move-result-object v0

    if-eqz v0, :cond_43

    move-object p1, p2

    :cond_43"""
    gtxt = replace_once(gtxt, old_emit, new_emit, "Keep PhoneGuidance when Trip is null")
    open(g_fp, "w", encoding="utf-8").write(gtxt)

    # E) PhoneGuidance$Companion.isGuidance: also accept Waze Mod / Maps / Vietmap active nav notifications
    pg_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "notify", "PhoneGuidance$Companion.smali")
    ptxt = open(pg_fp, "r", encoding="utf-8").read()
    old_isg = """.method public final isGuidance(Landroid/service/notification/StatusBarNotification;)Z
    .registers 3

    const-string p0, "sbn"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    .line 71
    invoke-virtual {p1}, Landroid/service/notification/StatusBarNotification;->getNotification()Landroid/app/Notification;

    move-result-object p0

    .line 72
    iget-object p1, p0, Landroid/app/Notification;->category:Ljava/lang/String;

    const-string v0, "navigation"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_1b

    iget p0, p0, Landroid/app/Notification;->flags:I

    and-int/lit8 p0, p0, 0x2

    if-eqz p0, :cond_1b

    const/4 p0, 0x1

    return p0

    :cond_1b
    const/4 p0, 0x0

    return p0
.end method"""
    new_isg = """.method public final isGuidance(Landroid/service/notification/StatusBarNotification;)Z
    .registers 4

    const-string p0, "sbn"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    move-object v1, p1

    .line 71
    invoke-virtual {p1}, Landroid/service/notification/StatusBarNotification;->getNotification()Landroid/app/Notification;

    move-result-object p0

    .line 72
    iget-object p1, p0, Landroid/app/Notification;->category:Ljava/lang/String;

    const-string v0, "navigation"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_1b

    iget p0, p0, Landroid/app/Notification;->flags:I

    and-int/lit8 p0, p0, 0x2

    if-eqz p0, :cond_1b

    const/4 p0, 0x1

    return p0

    :cond_1b
    invoke-static {v1}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->isExtraNavGuidance(Landroid/service/notification/StatusBarNotification;)Z

    move-result p0

    return p0
.end method"""
    ptxt = replace_once(ptxt, old_isg, new_isg, "PhoneGuidance.isGuidance Waze/Maps fallback")
    open(pg_fp, "w", encoding="utf-8").write(ptxt)

    # E2) CarNotificationListener$Companion.rebind: auto-kick binding via AdbBridge if OS leaves listener unbound
    nl_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "notify", "CarNotificationListener$Companion.smali")
    ntxt = open(nl_fp, "r", encoding="utf-8").read()
    ntxt = replace_once(
        ntxt,
        """    invoke-static {p0}, Landroid/service/notification/NotificationListenerService;->requestRebind(Landroid/content/ComponentName;)V""",
        """    invoke-static {p0}, Landroid/service/notification/NotificationListenerService;->requestRebind(Landroid/content/ComponentName;)V

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->kickNotificationRebindIfNeeded(Landroid/content/Context;)V""",
        "CarNotificationListener$Companion.rebind auto-kick",
    )
    open(nl_fp, "w", encoding="utf-8").write(ntxt)

    # F) Default dashboard launcher = MAP_HUD ("map_hud") everywhere
    set_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "Settings.smali")
    stxt = open(set_fp, "r", encoding="utf-8").read()
    stxt = replace_once(
        stxt,
        """    const-string v1, "dashboard_style"

    const-string/jumbo v2, "vip_garage_3\"""",
        """    const-string v1, "dashboard_style"

    const-string/jumbo v2, "map_hud\"""",
        "Settings.getDashboardStyle default -> map_hud",
    )
    open(set_fp, "w", encoding="utf-8").write(stxt)

    ui_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarUiState.smali")
    utxt = open(ui_fp, "r", encoding="utf-8").read()
    utxt = replace_once(
        utxt,
        """    .line 141
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;""",
        """    .line 141
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;""",
        "CarUiState default dashboardStyle -> MAP_HUD",
    )
    open(ui_fp, "w", encoding="utf-8").write(utxt)

    ds_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardStyle$Companion.smali")
    dtxt = open(ds_fp, "r", encoding="utf-8").read()
    dtxt = replace_once(
        dtxt,
        """    :cond_b
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0""",
        """    :cond_b
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0""",
        "DashboardStyle.byId fallback -> MAP_HUD",
    )
    open(ds_fp, "w", encoding="utf-8").write(dtxt)
    print("    * Patched YouTube full-canvas, PhoneGuidance live turn-by-turn, & default MAP_HUD launcher")


def patch_map_hud_circle_header(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayMapHudDualHost.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # 1) Per-package VirtualDisplay slot + Compose group key in renderCircleInDial (prevents TextureView ghosting & keeps swiped apps alive!)
    old_circle_slot = """    const/4 v11, 0x5

    sget-object v12, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;"""
    new_circle_slot = """    invoke-static {v10}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->slotForPackage(Ljava/lang/String;)I

    move-result v11

    sget-object v12, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;"""
    txt = replace_once(txt, old_circle_slot, new_circle_slot, "Per-package slot in renderCircleInDial")

    # 2) Per-package VirtualDisplay slot in renderFullscreenBg (seamlessly keeps same slot when tapping [⤢])
    old_full_slot = """    const/4 v3, 0x5

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;"""
    new_full_slot = """    invoke-static {v2}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->slotForPackage(Ljava/lang/String;)I

    move-result v3

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;"""
    txt = replace_once(txt, old_full_slot, new_full_slot, "Per-package slot in renderFullscreenBg")

    old_full_call = """    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V"""
    new_full_call = """    invoke-virtual {v2}, Ljava/lang/String;->hashCode()I

    move-result v1

    const v5, 0x56420000

    xor-int/2addr v1, v5

    invoke-interface {p2, v1}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    move-object v1, p1

    move-object v5, p2

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V"""
    txt = replace_once(txt, old_full_call, new_full_call, "Per-package Compose key in renderFullscreenBg")

    anchor = """    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    sget-object v0, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;"""

    end_node = """    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface/range {p3 .. p3}, Landroidx/compose/runtime/Composer;->endNode()V"""

    replacement = """    invoke-virtual {v10}, Ljava/lang/String;->hashCode()I

    move-result v0

    const v1, 0x56410000

    xor-int/2addr v0, v1

    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {v13}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/4 v1, 0x0

    const/4 v2, 0x1

    const/4 v3, 0x0

    invoke-static {v0, v1, v2, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->dialFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    const/4 v3, 0x0

    move-object/from16 v2, p0

    invoke-static {v2, v3, v3}, Lnet/prototux/aare/vauplay/VauPlayDualNavSwipeView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object/from16 v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface/range {p3 .. p3}, Landroidx/compose/runtime/Composer;->endNode()V"""

    i1 = txt.find(anchor)
    i2 = txt.find(end_node, i1 if i1 != -1 else 0)
    if i1 == -1 or i2 == -1 or i2 <= i1:
        raise RuntimeError(f"Could not find VauPlayMapHudDualHost circle controls block: {i1}..{i2}")
    txt = txt[:i1] + replacement + txt[i2 + len(end_node):]
    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Added swipe app-switch bar at top of MapHud circle dial")


def patch_dev_auto_lifecycle(smali4_dir):
    # 1) ProjectionService.startSession & onDestroy
    ps = os.path.join(smali4_dir, "net", "prototux", "aare", "service", "ProjectionService.smali")
    txt = open(ps, "r", encoding="utf-8").read()

    old_start = """    sget-object v1, Lnet/prototux/aare/launch/BankMode;->INSTANCE:Lnet/prototux/aare/launch/BankMode;

    move-object v3, v0

    check-cast v3, Landroid/content/Context;

    invoke-virtual {v1, v3}, Lnet/prototux/aare/launch/BankMode;->restoreForDrive(Landroid/content/Context;)V"""

    new_start = """    sget-object v1, Lnet/prototux/aare/launch/BankMode;->INSTANCE:Lnet/prototux/aare/launch/BankMode;

    move-object v3, v0

    check-cast v3, Landroid/content/Context;

    invoke-virtual {v1, v3}, Lnet/prototux/aare/launch/BankMode;->restoreForDrive(Landroid/content/Context;)V

    invoke-static {v3}, Lnet/prototux/aare/vauplay/VauPlayDevAutoManager;->onCarConnected(Landroid/content/Context;)V"""
    txt = replace_once(txt, old_start, new_start, "ProjectionService.startSession -> onCarConnected")

    old_destroy = """    .line 148
    invoke-direct {p0}, Lnet/prototux/aare/service/ProjectionService;->restorePhoneScreen()V"""

    new_destroy = """    .line 148
    invoke-direct {p0}, Lnet/prototux/aare/service/ProjectionService;->restorePhoneScreen()V

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayDevAutoManager;->onCarDisconnected(Landroid/content/Context;)V"""
    txt = replace_once(txt, old_destroy, new_destroy, "ProjectionService.onDestroy -> onCarDisconnected")
    open(ps, "w", encoding="utf-8").write(txt)

    # 2) ProjectionService$sessionListener$1.onEnded
    sl = os.path.join(smali4_dir, "net", "prototux", "aare", "service", "ProjectionService$sessionListener$1.smali")
    stxt = open(sl, "r", encoding="utf-8").read()
    old_end = """    .line 420
    iget-object v4, v0, Lnet/prototux/aare/service/ProjectionService$sessionListener$1;->this$0:Lnet/prototux/aare/service/ProjectionService;

    # invokes: Lnet/prototux/aare/service/ProjectionService;->restorePhoneScreen()V
    invoke-static {v4}, Lnet/prototux/aare/service/ProjectionService;->access$restorePhoneScreen(Lnet/prototux/aare/service/ProjectionService;)V"""

    new_end = """    .line 420
    iget-object v4, v0, Lnet/prototux/aare/service/ProjectionService$sessionListener$1;->this$0:Lnet/prototux/aare/service/ProjectionService;

    # invokes: Lnet/prototux/aare/service/ProjectionService;->restorePhoneScreen()V
    invoke-static {v4}, Lnet/prototux/aare/service/ProjectionService;->access$restorePhoneScreen(Lnet/prototux/aare/service/ProjectionService;)V

    invoke-static {v4}, Lnet/prototux/aare/vauplay/VauPlayDevAutoManager;->onCarDisconnected(Landroid/content/Context;)V"""
    stxt = replace_once(stxt, old_end, new_end, "ProjectionService$sessionListener$1.onEnded -> onCarDisconnected")
    open(sl, "w", encoding="utf-8").write(stxt)
    print("    * Hooked ProjectionService car connect/disconnect -> VauPlayDevAutoManager (ON on enter, OFF after 2m exit)")


def patch_launch_host_stop_slot(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "launch", "LaunchHostService.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    old_block = """    check-cast v0, Lnet/prototux/aare/launch/LaunchHostService;

    invoke-virtual {p1}, Lnet/prototux/aare/launch/LaunchHostService$Slot;->getDisplay()Landroid/hardware/display/VirtualDisplay;

    move-result-object v0

    invoke-virtual {v0}, Landroid/hardware/display/VirtualDisplay;->release()V"""

    new_block = """    check-cast v0, Lnet/prototux/aare/launch/LaunchHostService;

    invoke-virtual {p1}, Lnet/prototux/aare/launch/LaunchHostService$Slot;->getPackageName()Ljava/lang/String;

    move-result-object v0

    const-string v1, "com.vauplay.auto"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_skip_stop

    invoke-virtual {p0, v0}, Lnet/prototux/aare/launch/LaunchHostService;->forceStop(Ljava/lang/String;)V

    :cond_skip_stop
    invoke-virtual {p1}, Lnet/prototux/aare/launch/LaunchHostService$Slot;->getDisplay()Landroid/hardware/display/VirtualDisplay;

    move-result-object v0

    invoke-virtual {v0}, Landroid/hardware/display/VirtualDisplay;->release()V"""

    txt = replace_once(txt, old_block, new_block, "LaunchHostService.stopSlot -> forceStop before VirtualDisplay.release")
    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Patched LaunchHostService.stopSlot to stop hosted app before releasing VirtualDisplay")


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

    print("[*] Extracting & disassembling classes4.dex from v1.5.0...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    compile_helpers(smali4_dir)
    patch_dash_map_dual_dial(smali4_dir)
    patch_map_hud_circle_header(smali4_dir)
    patch_youtube_fullscreen_canvas_and_guidance_and_default_hud(smali4_dir)
    patch_dev_auto_lifecycle(smali4_dir)
    patch_launch_host_stop_slot(smali4_dir)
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

    print("[*] Repackaging, aligning & signing v1.5.1...")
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
