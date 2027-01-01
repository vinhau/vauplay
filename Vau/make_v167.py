import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.5.1_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.6.7_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v167_run")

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

OLD_VER_NAME = "1.5.1"
NEW_VER_NAME = "1.6.7"
OLD_VER_CODE = 10501
NEW_VER_CODE = 10607
OLD_VER_CODE_HEX = "0x2905"
NEW_VER_CODE_HEX = "0x296f"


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
    pkg_launch = os.path.join(pkg_aare, "launch")
    pkg_ui_car = os.path.join(pkg_aare, "ui", "car")
    for p in (pkg_aare, pkg_vp, pkg_car, pkg_host, pkg_launch, pkg_ui_car):
        os.makedirs(p, exist_ok=True)

    with open(os.path.join(pkg_aare, "Settings.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare;\n"
            "import android.content.Context;\n"
            "public final class Settings {\n"
            "    public Settings(Context context) {}\n"
            "    public final String getDashboardStyle() { return \"map_hud\"; }\n"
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
            "    public final boolean getNight() { return true; }\n"
            "    public final Object getScreen() { return null; }\n"
            "    public final Object getPhoneGuidance() { return null; }\n"
            "    public final Object getTrip() { return null; }\n"
            "}\n"
        )

    with open(os.path.join(pkg_launch, "AppLauncher.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.launch;\n"
            "import android.view.Surface;\n"
            "public final class AppLauncher {\n"
            "    public final void key(long eventTime, int action, int keyCode, int slot) {}\n"
            "    public final void resize(Surface surface, int w, int h, int dpi, int slot) {}\n"
            "    public final boolean startView(int slot, String uri, String pkg) { return false; }\n"
            "}\n"
        )

    with open(os.path.join(pkg_vp, "VauPlayMods.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import android.content.Context;\n"
            "public final class VauPlayMods {\n"
            "    public static String getSpeedAppPackage(Context ctx) { return \"com.chisadin.linhtinh\"; }\n"
            "    public static void setSpeedAppPackage(Context ctx, String pkg) {}\n"
            "    public static String resolvePreferredWazePackage(Context ctx) { return \"com.waze\"; }\n"
            "}\n"
        )

    with open(os.path.join(pkg_vp, "VauPlaySafety.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import android.app.Dialog;\n"
            "import android.content.Context;\n"
            "public final class VauPlaySafety {\n"
            "    public static boolean launchAppSafely(Context ctx, String pkg, int displayId) { return false; }\n"
            "    public static void fixDialogKeyboard(Dialog d) {}\n"
            "}\n"
        )

    stub_files = [
        os.path.join(JAVA_STUBS, "kotlin", "Pair.java"),
        os.path.join(JAVA_STUBS, "kotlin", "Unit.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function1.java"),
        os.path.join(JAVA_STUBS, "androidx", "compose", "runtime", "MutableState.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(pkg_aare, "Settings.java"),
        os.path.join(pkg_car, "VietmapSpeed.java"),
        os.path.join(pkg_host, "AssistantApp.java"),
        os.path.join(pkg_ui_car, "CarUiState.java"),
        os.path.join(pkg_launch, "AppLauncher.java"),
        os.path.join(pkg_vp, "VauPlayMods.java"),
        os.path.join(pkg_vp, "VauPlaySafety.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    # Also ensure SnapshotMutationPolicy & SnapshotStateKt match classes2.dex signatures cleanly
    snap_stub_dir = os.path.join(stubs_src, "androidx", "compose", "runtime")
    os.makedirs(snap_stub_dir, exist_ok=True)
    pol_stub = os.path.join(snap_stub_dir, "SnapshotMutationPolicy.java")
    with open(pol_stub, "w", encoding="utf-8") as f:
        f.write(
            "package androidx.compose.runtime;\n"
            "public interface SnapshotMutationPolicy<T> {}\n"
        )
    snap_stub = os.path.join(snap_stub_dir, "SnapshotStateKt.java")
    with open(snap_stub, "w", encoding="utf-8") as f:
        f.write(
            "package androidx.compose.runtime;\n"
            "public final class SnapshotStateKt {\n"
            "    public static <T> MutableState<T> mutableStateOf$default(T value, SnapshotMutationPolicy<T> policy, int mask, Object marker) {\n"
            "        return null;\n"
            "    }\n"
            "}\n"
        )
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR + os.pathsep + stubs_cls, "-d", stubs_cls, pol_stub, snap_stub],
        "javac SnapshotStateKt stub",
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
        # New Step 1/2 classes:
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayNavDataStore.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayNavGaugeView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDestSearchPillView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDestSearchOverlay.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVirtualKeyboardView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayGlobalKeyboard.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayDialAnimState.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayRightDockPicker.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayRightDockView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayBackController.java"),
        # v1.5.3 core updated classes:
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAudioGain.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DockPillView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVolumeBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DividerView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapZoomView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayMapHudYtBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomNavBar.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomHomeView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomHomeBridge.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayGreetingHeaderView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAutoBugReporter.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayLeftDialAlertView.java"),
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
        "VauPlayNavDataStore",
        "VauPlayNavGauge",
        "VauPlayDestSearch",
        "VauPlayVirtualKeyboardView",
        "VauPlayGlobalKeyboard",
        "VauPlayDialAnimState",
        "VauPlayRightDock",
        "VauPlayBackController",
        "VauPlayDualDialsLayoutHelper",
        "VauPlayAudioGain",
        "VauPlayVip3State",
        "VauPlayVip3DockPillView",
        "VauPlayVolumeBarView",
        "VauPlayVip3DividerView",
        "VauPlayVip3MapBarView",
        "VauPlayVip3MapZoomView",
        "VauPlayMapHudYtBarView",
        "VauPlayShowroom",
        "VauPlayGreetingHeader",
        "VauPlayAutoBugReporter",
        "VauPlayLeftDialAlert",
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
    print(f"    * Recompiled & injected {copied} smali files + Step 1/2 Compose hosts")


def write_compose_hosts(vp_dir):
    # Preserve existing hosts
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

    # New Host 1: Right Navigation Gauge Host
    nav_gauge_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayNavGaugeHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/car/CarUiState;ZLandroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x56415581

    invoke-interface {p3, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayNavGaugeView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    move-object v1, p2

    invoke-static {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayNavGaugeView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;Z)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p3}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayNavGaugeHost.smali"), "w", encoding="utf-8").write(nav_gauge_host)

    # New Host 2: Destination Search Pill Host
    search_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayDestSearchHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415582

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDestSearchPillView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    move-object v1, p1

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayDestSearchPillView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayDestSearchHost.smali"), "w", encoding="utf-8").write(search_host)

    # New Host 3: Right 3-Square Dock Host
    right_dock_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayRightDockHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415583

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayRightDockView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    move-object v1, p1

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayRightDockView;->updaterFor(Lnet/prototux/aare/ui/car/CarUiState;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayRightDockHost.smali"), "w", encoding="utf-8").write(right_dock_host)

    # Left Speedometer Dial Alert Overlay Host (shows ALL Waze Mod alerts bottom-center inside left dial)
    left_alert_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V
    .registers 8

    const v0, 0x56415597

    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    move-object v1, p0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p1

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayLeftDialAlertHost.smali"), "w", encoding="utf-8").write(left_alert_host)


    # Showroom Home Host (full-bleed)
    showroom_home_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomHomeHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/State;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415591

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->homeFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    if-eqz p1, :cond_null_st

    invoke-interface {p1}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object v4

    :cond_null_st
    invoke-static {p0, v4}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->homeUpdater(Lkotlin/jvm/functions/Function0;Ljava/lang/Object;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomHomeHost.smali"), "w", encoding="utf-8").write(showroom_home_host)

    # Showroom Floating Glass Bottom Nav Bar Host
    showroom_nav_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415592

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->navFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->navUpdater(Ljava/lang/Object;Lkotlin/jvm/functions/Function1;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomNavBarHost.smali"), "w", encoding="utf-8").write(showroom_nav_host)


    # Unified Compose Overlay Layout Helper inside DashMapDualDial's BoxWithConstraintsScope
    dials_helper = """.class public final Lnet/prototux/aare/vauplay/VauPlayDualDialsLayoutHelper;
.super Ljava/lang/Object;


# direct methods
.method public static final renderOverlays(Landroidx/compose/foundation/layout/BoxWithConstraintsScope;Lnet/prototux/aare/ui/car/CarUiState;ZLjava/lang/String;IIZZFLandroidx/compose/runtime/Composer;)V
    .registers 32
    # p0 = BoxWithConstraintsScope
    # p1 = CarUiState
    # p2 = dialsVisible (Z)
    # p3 = gear (String)
    # p4 = speed (I)
    # p5 = maxSpeed (I)
    # p6 = overLimit (Z)
    # p7 = night (Z)
    # p8 = fullDialDp (F)
    # p9 = Composer

    move-object/from16 v12, p9

    const v0, 0x56415580

    invoke-interface {v12, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    # animFrac = VauPlayDialAnimState.syncAndGetFraction(p1) -> v0
    invoke-static/range {p1 .. p1}, Lnet/prototux/aare/vauplay/VauPlayDialAnimState;->syncAndGetFraction(Lnet/prototux/aare/ui/car/CarUiState;)F

    move-result v0

    # curDialDp = dialSizeDp(p8, animFrac) -> v1
    move/from16 v1, p8

    invoke-static {v1, v0}, Lnet/prototux/aare/vauplay/VauPlayDialAnimState;->dialSizeDp(FF)F

    move-result v1

    # boxHeightDp = BoxWithConstraintsScope.getMaxHeight-D9Ej5fM() -> v2
    invoke-interface/range {p0 .. p0}, Landroidx/compose/foundation/layout/BoxWithConstraintsScope;->getMaxHeight-D9Ej5fM()F

    move-result v2

    # topOffsetDp = topOffsetDp(boxHeightDp, p8, animFrac) -> v2
    move/from16 v3, p8

    invoke-static {v2, v3, v0}, Lnet/prototux/aare/vauplay/VauPlayDialAnimState;->topOffsetDp(FFF)F

    move-result v2

    # leftMarginDp -> v3, rightMarginDp -> v4
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayDialAnimState;->leftMarginDp(F)F

    move-result v3

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayDialAnimState;->rightMarginDp(F)F

    move-result v4

    if-eqz p2, :cond_skip_dials

    const v5, 0x56415585

    invoke-interface {v12, v5}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    # 1) LEFT SPEED DIAL wrapped in Box(align(TopStart).padding(start=v3, top=v2))
    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/Alignment$Companion;->getTopStart()Landroidx/compose/ui/Alignment;

    move-result-object v6

    move-object/from16 v7, p0

    invoke-interface {v7, v5, v6}, Landroidx/compose/foundation/layout/BoxWithConstraintsScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v13

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v14

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v15

    const/16 v16, 0x0

    const/16 v17, 0x0

    invoke-static/range {v13 .. v17}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v5

    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/Alignment$Companion;->getCenter()Landroidx/compose/ui/Alignment;

    move-result-object v6

    const/4 v7, 0x0

    invoke-static {v6, v7}, Landroidx/compose/foundation/layout/BoxKt;->maybeCachedBoxMeasurePolicy(Landroidx/compose/ui/Alignment;Z)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v6

    invoke-static {v12, v7}, Landroidx/compose/runtime/ComposablesKt;->getCurrentCompositeKeyHashCode(Landroidx/compose/runtime/Composer;I)J

    move-result-wide v8

    invoke-static {v8, v9}, Ljava/lang/Long;->hashCode(J)I

    move-result v7

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->getCurrentCompositionLocalMap()Landroidx/compose/runtime/CompositionLocalMap;

    move-result-object v8

    invoke-static {v12, v5}, Landroidx/compose/ui/ComposedModifierKt;->materializeModifier(Landroidx/compose/runtime/Composer;Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v5

    sget-object v9, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v9}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getConstructor()Lkotlin/jvm/functions/Function0;

    move-result-object v9

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->getApplier()Landroidx/compose/runtime/Applier;

    move-result-object v10

    instance-of v10, v10, Landroidx/compose/runtime/Applier;

    if-nez v10, :cond_box_ok

    invoke-static {}, Landroidx/compose/runtime/ComposablesKt;->invalidApplier()V

    :cond_box_ok
    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->startReusableNode()V

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->getInserting()Z

    move-result v10

    if-eqz v10, :cond_use_box

    invoke-interface {v12, v9}, Landroidx/compose/runtime/Composer;->createNode(Lkotlin/jvm/functions/Function0;)V

    goto :goto_box_upd

    :cond_use_box
    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->useNode()V

    :goto_box_upd
    invoke-static {v12}, Landroidx/compose/runtime/Updater;->constructor-impl(Landroidx/compose/runtime/Composer;)Landroidx/compose/runtime/Composer;

    move-result-object v9

    sget-object v10, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v10}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetMeasurePolicy()Lkotlin/jvm/functions/Function2;

    move-result-object v10

    invoke-static {v9, v6, v10}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v6, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetResolvedCompositionLocals()Lkotlin/jvm/functions/Function2;

    move-result-object v6

    invoke-static {v9, v8, v6}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v6, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetCompositeKeyHash()Lkotlin/jvm/functions/Function2;

    move-result-object v6

    invoke-static {v7}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v7

    invoke-static {v9, v7, v6}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v6, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getApplyOnDeactivatedNodeAssertion()Lkotlin/jvm/functions/Function1;

    move-result-object v6

    invoke-static {v9, v6}, Landroidx/compose/runtime/Updater;->reconcile-impl(Landroidx/compose/runtime/Composer;Lkotlin/jvm/functions/Function1;)V

    sget-object v6, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetModifier()Lkotlin/jvm/functions/Function2;

    move-result-object v6

    invoke-static {v9, v5, v6}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v10

    move/from16 v5, p4

    move-object/from16 v6, p3

    move/from16 v7, p5

    move/from16 v8, p6

    move/from16 v9, p7

    move-object v11, v12

    const/4 v12, 0x0

    invoke-static/range {v5 .. v12}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DualSpeedDial-aoAMqTM(ILjava/lang/String;IZZFLandroidx/compose/runtime/Composer;I)V

    move-object/from16 v12, p9

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->endNode()V

    # 1b) LEFT DIAL ALERT PILL overlay (bottom-center INSIDE the Left Speedometer Dial)
    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/Alignment$Companion;->getTopStart()Landroidx/compose/ui/Alignment;

    move-result-object v6

    move-object/from16 v7, p0

    invoke-interface {v7, v5, v6}, Landroidx/compose/foundation/layout/BoxWithConstraintsScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v13

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v14

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v15

    const/16 v16, 0x0

    const/16 v17, 0x0

    invoke-static/range {v13 .. v17}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    invoke-static {v5, v6}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {v5, v12}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertHost;->render(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V

    # 2) RIGHT NAVIGATION GAUGE at align(TopEnd).padding(top=v2, end=v4).size(curDialDp)
    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/Alignment$Companion;->getTopEnd()Landroidx/compose/ui/Alignment;

    move-result-object v6

    move-object/from16 v7, p0

    invoke-interface {v7, v5, v6}, Landroidx/compose/foundation/layout/BoxWithConstraintsScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v13

    const/4 v14, 0x0

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v15

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v16

    const/16 v17, 0x0

    invoke-static/range {v13 .. v17}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    invoke-static {v5, v6}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v5

    move-object/from16 v6, p1

    move/from16 v7, p7

    invoke-static {v6, v7, v5, v12}, Lnet/prototux/aare/vauplay/VauPlayNavGaugeHost;->render(Lnet/prototux/aare/ui/car/CarUiState;ZLandroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    goto :cond_after_dials

    :cond_skip_dials
    const v5, 0x56415586

    invoke-interface {v12, v5}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    :cond_after_dials
    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayDualDialsLayoutHelper.smali"), "w", encoding="utf-8").write(dials_helper)


def patch_dash_map_dual_dial_v152(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # 1) Expose DualSpeedDial-aoAMqTM so VauPlayDualDialsLayoutHelper can call it directly
    txt = replace_once(
        txt,
        ".method private static final DualSpeedDial-aoAMqTM(ILjava/lang/String;IZZFLandroidx/compose/runtime/Composer;I)V",
        ".method public static final DualSpeedDial-aoAMqTM(ILjava/lang/String;IZZFLandroidx/compose/runtime/Composer;I)V",
        "Make DualSpeedDial-aoAMqTM public",
    )

    # 2) Scale "KM/H", inner spacers, and "Dừng/Lái · max" inside DualSpeedDial smoothly with sDialScale
    old_kmh = """    const/16 v49, 0xa

    .line 509
    invoke-static/range {v49 .. v49}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J"""
    new_kmh = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->getDialScale()F

    move-result v49

    const/high16 v12, 0x41200000    # 10.0f

    mul-float v12, v12, v49

    .line 509
    invoke-static {v12}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(F)J"""
    txt = replace_once(txt, old_kmh, new_kmh, "Scale KM/H font in DualSpeedDial")

    old_spacer1 = """    const/high16 v14, 0x40400000    # 3.0f

    .line 1194
    invoke-static {v14}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    new_spacer1 = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->getDialScale()F

    move-result v14

    const/high16 v15, 0x40400000    # 3.0f

    mul-float/2addr v14, v15

    .line 1194
    invoke-static {v14}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    txt = replace_once(txt, old_spacer1, new_spacer1, "Scale top spacer in DualSpeedDial")

    old_spacer2 = """    invoke-static/range {v50 .. v50}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v2

    .line 525"""
    new_spacer2 = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->getDialScale()F

    move-result v2

    mul-float v2, v2, v50

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v2

    .line 525"""
    txt = replace_once(txt, old_spacer2, new_spacer2, "Scale bottom spacer in DualSpeedDial")

    old_max_sp = """    const-wide/high16 v1, 0x4021000000000000L    # 8.5

    .line 538
    invoke-static {v1, v2}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(D)J"""
    new_max_sp = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayDualDialSpeedBadgeView;->getDialScale()F

    move-result v1

    const/high16 v2, 0x41080000    # 8.5f

    mul-float/2addr v1, v2

    .line 538
    invoke-static {v1}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(F)J"""
    txt = replace_once(txt, old_max_sp, new_max_sp, "Scale max speed chip font in DualSpeedDial")

    # 3) Replace static Row(DualSpeedDial, DualNavDial) in DashMapDualDial$lambda$6$0$0 with VauPlayDualDialsLayoutHelper
    block_start = """    .line 220
    invoke-static/range {p14 .. p14}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DashMapDualDial$lambda$4(Landroidx/compose/runtime/MutableState;)Z

    move-result v2

    if-eqz v2, :cond_8f9"""
    block_end = """    :cond_8f9
    const v0, -0x53730d5b

    .line 246
    invoke-interface {v11, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    :goto_902"""
    i1 = txt.find(block_start)
    i2 = txt.find(block_end, i1 if i1 != -1 else 0)
    if i1 == -1 or i2 == -1 or i2 <= i1:
        raise RuntimeError(f"Could not find DualDial Row block: {i1}..{i2}")

    new_dials_call = """    .line 220
    invoke-static/range {p14 .. p14}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DashMapDualDial$lambda$4(Landroidx/compose/runtime/MutableState;)Z

    move-result v14

    move-object/from16 v12, p19

    move-object/from16 v13, p2

    invoke-virtual/range {p17 .. p17}, Lnet/prototux/aare/car/TripTracker$Stats;->getGear()Ljava/lang/String;

    move-result-object v15

    move/from16 v16, p16

    invoke-virtual/range {p17 .. p17}, Lnet/prototux/aare/car/TripTracker$Stats;->getAvgSpeedKmh()I

    move-result v0

    move/from16 v1, p16

    invoke-static {v1, v0}, Ljava/lang/Math;->max(II)I

    move-result v17

    move/from16 v18, p18

    move/from16 v19, p1

    move/from16 v20, v32

    move-object/from16 v21, v11

    invoke-static/range {v12 .. v21}, Lnet/prototux/aare/vauplay/VauPlayDualDialsLayoutHelper;->renderOverlays(Landroidx/compose/foundation/layout/BoxWithConstraintsScope;Lnet/prototux/aare/ui/car/CarUiState;ZLjava/lang/String;IIZZFLandroidx/compose/runtime/Composer;)V

    :goto_902"""
    txt = txt[:i1] + new_dials_call + txt[i2 + len(block_end):]

    # 4) Route dock Back button through VauPlayBackController
    cnt_back = txt.count("Lnet/prototux/aare/vauplay/VauPlayVip3State;->backAction()Lkotlin/jvm/functions/Function0;")
    if cnt_back < 1:
        raise RuntimeError("No VauPlayVip3State->backAction() calls found in DashMapDualDialKt")
    txt = txt.replace(
        "Lnet/prototux/aare/vauplay/VauPlayVip3State;->backAction()Lkotlin/jvm/functions/Function0;",
        "Lnet/prototux/aare/vauplay/VauPlayBackController;->dockBackAction()Lkotlin/jvm/functions/Function0;",
    )

    # 5) Sync QuickControlPopover MutableState with VauPlayBackController so Back closes it
    old_pop = """    .line 381
    invoke-static {v3}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DashMapDualDial$lambda$1(Landroidx/compose/runtime/MutableState;)Z"""
    new_pop = """    .line 381
    invoke-static {v3}, Lnet/prototux/aare/vauplay/VauPlayBackController;->syncQuickPopoverState(Landroidx/compose/runtime/MutableState;)V

    invoke-static {v3}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DashMapDualDial$lambda$1(Landroidx/compose/runtime/MutableState;)Z"""
    txt = replace_once(txt, old_pop, new_pop, "Sync QuickControlPopover MutableState with Back controller")

    # 6) v1.5.5 Dock alignment & elongation: Home moved into bottom-right [Home | + | +] capsule;
    #    all 3 bars unified to 52dp height / 16dp corner radius / tighter padding & wider Music pill.
    old_outer_pad = """    const/high16 v3, 0x41400000    # 12.0f

    .line 766
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    const/high16 v5, 0x41000000    # 8.0f

    invoke-static {v5}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    .line 254
    invoke-static {v0, v4, v6}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;

    move-result-object v0

    .line 255
    sget-object v4, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    const/high16 v6, 0x41200000    # 10.0f"""
    new_outer_pad = """    const/high16 v3, 0x40c00000    # 6.0f

    .line 766
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    const/high16 v5, 0x40c00000    # 6.0f

    invoke-static {v5}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    .line 254
    invoke-static {v0, v4, v6}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;

    move-result-object v0

    .line 255
    sget-object v4, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    const/high16 v6, 0x40a00000    # 5.0f"""
    txt = replace_once(txt, old_outer_pad, new_outer_pad, "Tighten outer dock row padding & gap")

    old_music_bar = """    const v19, 0x3f666666    # 0.9f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    move-object/from16 v5, v17

    const/high16 v37, 0x42700000    # 60.0f

    .line 802
    invoke-static/range {v37 .. v37}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 270
    invoke-static {v0, v4}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v4, 0x41a00000    # 20.0f"""
    new_music_bar = """    const v19, 0x3f800000    # 1.0f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    move-object/from16 v5, v17

    const/high16 v37, 0x42700000    # 60.0f

    .line 802
    invoke-static/range {v37 .. v37}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 270
    invoke-static {v0, v4}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v4, 0x41900000    # 18.0f"""
    txt = replace_once(txt, old_music_bar, new_music_bar, "Widen Music pill & unify 52dp/16dp bar metrics")

    old_center_pad = """    .line 1052
    const/high16 v3, 0x41200000    # 10.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    const/4 v8, 0x0

    const/4 v12, 0x2

    const/4 v14, 0x0

    .line 368
    invoke-static {v2, v3, v14, v12, v8}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4$default(Landroidx/compose/ui/Modifier;FFILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 369
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 1053
    const/high16 v6, 0x40e00000    # 7.0f"""
    new_center_pad = """    .line 1052
    const/high16 v3, 0x40a00000    # 5.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    const/4 v8, 0x0

    const/4 v12, 0x2

    const/4 v14, 0x0

    .line 368
    invoke-static {v2, v3, v14, v12, v8}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4$default(Landroidx/compose/ui/Modifier;FFILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    .line 369
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 1053
    const/high16 v6, 0x40800000    # 4.0f"""
    txt = replace_once(txt, old_center_pad, new_center_pad, "Tighten center dock inner padding & icon gap")

    # 7) Wrap PodActionTile-RIQooxk click handler to reset 5s dock auto-hide timer
    old_pod_click = """    move-object/from16 v19, v6

    invoke-static/range {v14 .. v21}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;"""
    new_pod_click = """    invoke-static {v6}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->wrapDockClick(Lkotlin/jvm/functions/Function0;)Lkotlin/jvm/functions/Function0;

    move-result-object v19

    invoke-static/range {v14 .. v21}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;"""
    txt = replace_once(txt, old_pod_click, new_pod_click, "Wrap PodActionTile click for 5s auto-hide")

    # 8) v1.5.6: Enlarge PodActionTile (46dp / 13dp radius / 26dp icon), move ArrowBack into [Home|+|+|Back]
    old_pod_size = """    const/high16 v4, 0x42200000    # 40.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 680
    invoke-static {v0, v4}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v4, 0x41400000    # 12.0f"""
    new_pod_size = """    const/high16 v4, 0x42380000    # 46.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    .line 680
    invoke-static {v0, v4}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v4, 0x41500000    # 13.0f"""
    txt = replace_once(txt, old_pod_size, new_pod_size, "Enlarge PodActionTile to 46dp / 13dp radius")

    txt = replace_once(
        txt,
        """    const/high16 v2, 0x41c00000    # 24.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v2, 0x41d00000    # 26.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "Enlarge PodActionTile icon to 26dp",
    )

    # v1.6.7: Remove purple Mic tile from Right Action Dock (leaves 6 icons -> 306dp)
    old_mic_tile = """    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/MicKt;->getMic(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x38a855f7

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xffc084fcL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    new-instance v13, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda26;

    invoke-direct {v13, v1}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda26;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

"""
    txt = replace_once(txt, old_mic_tile, "", "Remove Mic tile from Right Action Dock")

    # Remove ArrowBack tile from Action Dock (moved into center [Home | + | + | Back] capsule)
    old_arrow_back_tile = """    .line 376
    sget-object v0, Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;

    invoke-static {v0}, Landroidx/compose/material/icons/automirrored/rounded/ArrowBackKt;->getArrowBack(Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v31, 0xff334155L

    invoke-static/range {v31 .. v32}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v31, 0xffffffffL

    invoke-static/range {v31 .. v32}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayBackController;->dockBackAction()Lkotlin/jvm/functions/Function0;

    move-result-object v13

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

"""
    txt = replace_once(txt, old_arrow_back_tile, "", "Remove ArrowBack tile from Action Dock")

    # Insert [Home | + | + | Back] capsule (216dp x 60dp) in CENTER (after Music Pill, before Action Dock)
    old_before_action_dock = """    const/16 v62, 0x1

    .line 363
    sget-object v6, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    new_before_action_dock = """    const/16 v62, 0x1

    sget-object v6, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v6, Landroidx/compose/ui/Modifier;

    const/high16 v8, 0x43800000    # 256.0f

    invoke-static {v8}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v8

    invoke-static {v6, v8}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v6

    const/high16 v8, 0x42700000    # 60.0f

    invoke-static {v8}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v8

    invoke-static {v6, v8}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v6

    move-object/from16 v8, p0

    invoke-static {v8, v6, v15}, Lnet/prototux/aare/vauplay/VauPlayRightDockHost;->render(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V

    .line 363
    sget-object v6, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    txt = replace_once(txt, old_before_action_dock, new_before_action_dock, "Insert [Home|+|+|Back] in CENTER between Music & Action Dock")

    # Remove old trailing Spacer so Action Dock sits cleanly flush-right!
    old_trailing_spacer = """    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    const v6, 0x3f0ccccd    # 0.55f

    const/4 v7, 0x0

    const/4 v8, 0x2

    const/4 v9, 0x0

    move-object/from16 v4, v47

    invoke-static/range {v4 .. v9}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/4 v5, 0x0

    invoke-static {v4, v15, v5}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V"""
    txt = replace_once(txt, old_trailing_spacer, "", "Remove old trailing Spacer so Action Dock aligns right")

    open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Patched DashMapDualDialKt v1.5.6: BigRobot68dp + GlobalKB + 60dpDocks + [Music]|[Home|+|+|Back]|[7-ActionDock] + FixedSearchBack + Back x{cnt_back}")


def patch_dock_autohide_v153(smali4_dir):
    # A) CarShellKt: dock handle uses getDockHandleHeightDp() (0dp when visible -> hidden-dock tap bar when hidden)
    cs_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarShellKt.smali")
    cs_txt = open(cs_fp, "r", encoding="utf-8").read()
    old_dock_w = """    const/high16 v17, 0x43820000    # 260.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    new_dock_w = """    const/high16 v17, 0x440c0000    # 560.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    cs_txt = replace_once(cs_txt, old_dock_w, new_dock_w, "CarShellKt widen invisible bottom reveal zone")

    old_dock_h = """    const/high16 v17, 0x41e00000    # 28.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;"""
    new_dock_h = """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDockHandleHeightDp()F

    move-result v17

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isDockVisible()Z

    move-result v17

    if-nez v17, :cond_vp_dock_blocker_skip

    sget-object v17, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    sget-object v18, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;

    check-cast v18, Landroidx/compose/ui/input/pointer/PointerInputEventHandler;

    invoke-static/range {v16 .. v18}, Landroidx/compose/ui/input/pointer/SuspendingPointerInputFilterKt;->pointerInput(Landroidx/compose/ui/Modifier;Ljava/lang/Object;Landroidx/compose/ui/input/pointer/PointerInputEventHandler;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    :cond_vp_dock_blocker_skip"""
    old_dock_tail = """    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;"""
    old_dock_block = old_dock_h + "\n\n    " + """move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;"""
    new_dock_block = new_dock_h + "\n\n    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;"
    cs_txt = replace_once(cs_txt, old_dock_block, new_dock_block, "CarShellKt dock reveal bar height & touch blocker")
    open(cs_fp, "w", encoding="utf-8").write(cs_txt)

    # B) PremiumDashboardsKt: wrap CompactBarBtn click to reset 5s dock auto-hide timer
    pd_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "PremiumDashboardsKt.smali")
    pd_txt = open(pd_fp, "r", encoding="utf-8").read()
    old_compact_clk = """    move-object/from16 v18, v5

    invoke-static/range {v13 .. v20}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;"""
    new_compact_clk = """    invoke-static {v5}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->wrapDockClick(Lkotlin/jvm/functions/Function0;)Lkotlin/jvm/functions/Function0;

    move-result-object v18

    invoke-static/range {v13 .. v20}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;"""
    pd_txt = replace_once(pd_txt, old_compact_clk, new_compact_clk, "Wrap CompactBarBtn click for 5s auto-hide")
    open(pd_fp, "w", encoding="utf-8").write(pd_txt)
    print("    * Patched dock 5s auto-hide & hidden-dock tap-to-show across CarShellKt & PremiumDashboardsKt")


def patch_back_navigation(smali4_dir):
    # A) CarPreviewActivity$onCreate$4: NEVER finish() on Dashboard -> route to VauPlayBackController
    cb_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "CarPreviewActivity$onCreate$4.smali")
    cb_txt = open(cb_fp, "r", encoding="utf-8").read()
    old_handle = """.method public handleOnBackPressed()V
    .registers 5

    .line 52
    iget-object v0, p0, Lnet/prototux/aare/ui/CarPreviewActivity$onCreate$4;->this$0:Lnet/prototux/aare/ui/CarPreviewActivity;

    # getter for: Lnet/prototux/aare/ui/CarPreviewActivity;->runtime:Lnet/prototux/aare/host/CarRuntime;
    invoke-static {v0}, Lnet/prototux/aare/ui/CarPreviewActivity;->access$getRuntime$p(Lnet/prototux/aare/ui/CarPreviewActivity;)Lnet/prototux/aare/host/CarRuntime;

    move-result-object v0

    const/4 v1, 0x0

    const-string v2, "runtime"

    if-nez v0, :cond_f

    invoke-static {v2}, Lkotlin/jvm/internal/Intrinsics;->throwUninitializedPropertyAccessException(Ljava/lang/String;)V

    move-object v0, v1

    :cond_f
    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getScreen()Lnet/prototux/aare/ui/car/CarScreen;

    move-result-object v0

    sget-object v3, Lnet/prototux/aare/ui/car/CarScreen$Dashboard;->INSTANCE:Lnet/prototux/aare/ui/car/CarScreen$Dashboard;

    invoke-static {v0, v3}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v0

    iget-object p0, p0, Lnet/prototux/aare/ui/CarPreviewActivity$onCreate$4;->this$0:Lnet/prototux/aare/ui/CarPreviewActivity;

    if-eqz v0, :cond_25

    invoke-virtual {p0}, Lnet/prototux/aare/ui/CarPreviewActivity;->finish()V

    return-void

    :cond_25
    # getter for: Lnet/prototux/aare/ui/CarPreviewActivity;->runtime:Lnet/prototux/aare/host/CarRuntime;
    invoke-static {p0}, Lnet/prototux/aare/ui/CarPreviewActivity;->access$getRuntime$p(Lnet/prototux/aare/ui/CarPreviewActivity;)Lnet/prototux/aare/host/CarRuntime;

    move-result-object p0

    if-nez p0, :cond_2f

    invoke-static {v2}, Lkotlin/jvm/internal/Intrinsics;->throwUninitializedPropertyAccessException(Ljava/lang/String;)V

    goto :goto_30

    :cond_2f
    move-object v1, p0

    :goto_30
    invoke-virtual {v1}, Lnet/prototux/aare/host/CarRuntime;->back()V

    return-void
.end method"""
    new_handle = """.method public handleOnBackPressed()V
    .registers 4

    iget-object v0, p0, Lnet/prototux/aare/ui/CarPreviewActivity$onCreate$4;->this$0:Lnet/prototux/aare/ui/CarPreviewActivity;

    # getter for: Lnet/prototux/aare/ui/CarPreviewActivity;->runtime:Lnet/prototux/aare/host/CarRuntime;
    invoke-static {v0}, Lnet/prototux/aare/ui/CarPreviewActivity;->access$getRuntime$p(Lnet/prototux/aare/ui/CarPreviewActivity;)Lnet/prototux/aare/host/CarRuntime;

    move-result-object v1

    invoke-static {v0, v1}, Lnet/prototux/aare/vauplay/VauPlayBackController;->handleSystemBack(Landroid/app/Activity;Ljava/lang/Object;)V

    return-void
.end method"""
    cb_txt = replace_once(cb_txt, old_handle, new_handle, "CarPreviewActivity$onCreate$4 safe Back")
    open(cb_fp, "w", encoding="utf-8").write(cb_txt)

    # B) CarRuntime.back(): close custom VauPlay overlays first + delegate Dashboard Back safely
    rt_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    rtxt = open(rt_fp, "r", encoding="utf-8").read()
    old_rt_back_head = """.method public final back()V
    .registers 4

    .line 954
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;"""
    new_rt_back_head = """.method public final back()V
    .registers 4

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayBackController;->closeAnyOpenOverlay()Z

    move-result v0

    if-eqz v0, :cond_after_vau_ov

    return-void

    :cond_after_vau_ov
    .line 954
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;"""
    rtxt = replace_once(rtxt, old_rt_back_head, new_rt_back_head, "CarRuntime.back closeAnyOpenOverlay")

    old_rt_dash = """    .line 964
    :cond_73
    sget-object p0, Lnet/prototux/aare/ui/car/CarScreen$Dashboard;->INSTANCE:Lnet/prototux/aare/ui/car/CarScreen$Dashboard;

    invoke-static {v0, p0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_7c

    return-void"""
    new_rt_dash = """    .line 964
    :cond_73
    sget-object v1, Lnet/prototux/aare/ui/car/CarScreen$Dashboard;->INSTANCE:Lnet/prototux/aare/ui/car/CarScreen$Dashboard;

    invoke-static {v0, v1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_7c

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayBackController;->handleDashboardRuntimeBack(Ljava/lang/Object;)Z

    return-void"""
    rtxt = replace_once(rtxt, old_rt_dash, new_rt_dash, "CarRuntime.back Dashboard safe sub-screen back")
    open(rt_fp, "w", encoding="utf-8").write(rtxt)

    # C) AppLauncher.start(): record VirtualDisplay slot -> displayId for accurate root activity check & search launch
    al_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "launch", "AppLauncher.smali")
    atxt = open(al_fp, "r", encoding="utf-8").read()
    old_start_put = """    move-result v0

    if-ltz v0, :cond_b5

    .line 198
    iget-object p0, p0, Lnet/prototux/aare/launch/AppLauncher;->shown:Ljava/util/concurrent/ConcurrentHashMap;"""
    new_start_put = """    move-result v0

    if-ltz v0, :cond_b5

    move-object/from16 v2, p0

    move/from16 v1, p7

    invoke-static {v2, v1, v0}, Lnet/prototux/aare/vauplay/VauPlayBackController;->recordEmbeddedTarget(Lnet/prototux/aare/launch/AppLauncher;II)V

    .line 198
    iget-object p0, p0, Lnet/prototux/aare/launch/AppLauncher;->shown:Ljava/util/concurrent/ConcurrentHashMap;"""
    atxt = replace_once(atxt, old_start_put, new_start_put, "AppLauncher.start recordSlotDisplayId")
    open(al_fp, "w", encoding="utf-8").write(atxt)

    print("    * Patched Back navigation across CarPreviewActivity, CarRuntime, DashMapDualDial, and AppLauncher")


def patch_nav_notifications(smali4_dir):
    nl_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "notify", "CarNotificationListener.smali")
    txt = open(nl_fp, "r", encoding="utf-8").read()

    old_posted = "    invoke-static {v2}, Lnet/prototux/aare/vauplay/VauPlayMods;->onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V"
    new_posted = old_posted + "\n\n    invoke-static {v2}, Lnet/prototux/aare/vauplay/VauPlayNavDataStore;->onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V"
    txt = replace_once(txt, old_posted, new_posted, "CarNotificationListener.onNotificationPosted -> NavDataStore")

    old_removed = """.method public onNotificationRemoved(Landroid/service/notification/StatusBarNotification;)V
    .registers 6

    const-string v0, "sbn"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V"""
    new_removed = old_removed + "\n\n    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayNavDataStore;->onNotificationRemoved(Landroid/service/notification/StatusBarNotification;)V"
    txt = replace_once(txt, old_removed, new_removed, "CarNotificationListener.onNotificationRemoved -> NavDataStore")

    live_helper = """

.method public static getLiveNotifications()[Landroid/service/notification/StatusBarNotification;
    .registers 2

    sget-object v0, Lnet/prototux/aare/notify/CarNotificationListener;->instance:Lnet/prototux/aare/notify/CarNotificationListener;

    const/4 v1, 0x0

    if-nez v0, :cond_6

    return-object v1

    :cond_6
    :try_start_6
    invoke-virtual {v0}, Lnet/prototux/aare/notify/CarNotificationListener;->getActiveNotifications()[Landroid/service/notification/StatusBarNotification;

    move-result-object v0
    :try_end_a
    .catchall {:try_start_6 .. :try_end_a} :catchall_b

    return-object v0

    :catchall_b
    return-object v1
.end method
"""
    txt = txt + live_helper

    open(nl_fp, "w", encoding="utf-8").write(txt)
    print("    * Hooked live navigation notification ETA/cancel actions into VauPlayNavDataStore")


def patch_dashboard_primitives_v152(smali4_dir):
    dp_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardPrimitivesKt.smali")
    txt = open(dp_fp, "r", encoding="utf-8").read()

    old_head = """.method public static final resolveDashboardNavApp(Landroid/content/Context;Ljava/lang/String;Ljava/util/List;)Lkotlin/Pair;
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/content/Context;",
            "Ljava/lang/String;",
            "Ljava/util/List<",
            "Lnet/prototux/aare/ui/car/CarAppEntry;",
            ">;)",
            "Lkotlin/Pair<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    const-string v0, "context"

    invoke-static {p0, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string v0, "preferredPkg"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string v0, "carApps"

    invoke-static {p2, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    .line 240
    invoke-static {p0, p2}, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->listInstalledNavApps(Landroid/content/Context;Ljava/util/List;)Ljava/util/List;"""
    new_head = """.method public static final resolveDashboardNavApp(Landroid/content/Context;Ljava/lang/String;Ljava/util/List;)Lkotlin/Pair;
    .registers 6
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/content/Context;",
            "Ljava/lang/String;",
            "Ljava/util/List<",
            "Lnet/prototux/aare/ui/car/CarAppEntry;",
            ">;)",
            "Lkotlin/Pair<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    const-string v0, "context"

    invoke-static {p0, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string v0, "preferredPkg"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string v0, "carApps"

    invoke-static {p2, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    move-object v2, p0

    .line 240
    invoke-static {p0, p2}, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->listInstalledNavApps(Landroid/content/Context;Ljava/util/List;)Ljava/util/List;"""
    txt = replace_once(txt, old_head, new_head, "resolveDashboardNavApp save Context")

    old_tail = """    .line 244
    :cond_41
    invoke-static {p0}, Lkotlin/collections/CollectionsKt;->firstOrNull(Ljava/util/List;)Ljava/lang/Object;"""
    new_tail = """    .line 244
    :cond_41
    invoke-static {v2, p1}, Lnet/prototux/aare/vauplay/VauPlayRightDockView;->resolveCustomDashboardLabelIfInstalled(Landroid/content/Context;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_custom_miss

    invoke-static {p1, v0}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v0

    return-object v0

    :cond_custom_miss
    invoke-static {p0}, Lkotlin/collections/CollectionsKt;->firstOrNull(Ljava/util/List;)Ljava/lang/Object;"""
    txt = replace_once(txt, old_tail, new_tail, "resolveDashboardNavApp accept custom installed apps")

    open(dp_fp, "w", encoding="utf-8").write(txt)
    print("    * Patched DashboardPrimitivesKt.resolveDashboardNavApp to support Right-Dock custom apps")


def patch_car_audio_out_v154(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "audio", "CarAudioOut.smali")
    txt = open(fp, "r", encoding="utf-8").read()
    old_block = """    if-nez v6, :cond_91

    iget-object v6, v1, Lnet/prototux/aare/audio/CarAudioOut;->channel:Lnet/prototux/aare/aap/channels/AudioChannel;

    const/16 v7, 0xa

    invoke-static {v11, v7, v8, v6}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->apply([BIILjava/lang/Object;)V"""
    new_block = """    if-nez v6, :cond_91

    iget-object v6, v1, Lnet/prototux/aare/audio/CarAudioOut;->channel:Lnet/prototux/aare/aap/channels/AudioChannel;

    invoke-static {v6}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->isGuidanceMuted(Ljava/lang/Object;)Z

    move-result v6

    if-nez v6, :cond_91

    iget-object v6, v1, Lnet/prototux/aare/audio/CarAudioOut;->channel:Lnet/prototux/aare/aap/channels/AudioChannel;

    const/16 v7, 0xa

    invoke-static {v11, v7, v8, v6}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->apply([BIILjava/lang/Object;)V"""
    txt = replace_once(txt, old_block, new_block, "Skip muted guidance AudioFocus & PCM in CarAudioOut")
    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Patched CarAudioOut.smali to skip guidance AudioFocus & PCM when speaker is muted")


def sync_version(smali4_dir):
    for rel in ["ui/phone/AppVersion.smali", "ui/phone/ScreensKt.smali", "vauplay/VauPlayDevAutoManager.smali"]:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        if os.path.exists(fp):
            txt = open(fp, "r", encoding="utf-8").read()
            txt = txt.replace(OLD_VER_NAME, NEW_VER_NAME).replace(OLD_VER_CODE_HEX, NEW_VER_CODE_HEX)
            open(fp, "w", encoding="utf-8").write(txt)
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")




def patch_showroom_phone_ui(smali4_dir):
    # 1) Upgrade PhoneDark palette in CarThemeKt.smali & force luxury dark showroom theme globally
    theme_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "theme", "CarThemeKt.smali")
    tt = open(theme_p, "r", encoding="utf-8").read()
    color_swaps = [
        ("0xff2f6bffL", "0xff38bdf8L"),   # PhoneBlue -> electric cyan-blue
        ("0xff8eb1ffL", "0xff4cc3ffL"),   # primary
        ("0xff00225fL", "0xff062742L"),   # onPrimary
        ("0xff1e46b8L", "0xff0f4c81L"),   # primaryContainer
        ("0xffdce6ffL", "0xffe0f2feL"),   # onPrimaryContainer
        ("0xff26407fL", "0xff153454L"),   # secondaryContainer
        ("0xff0b0f19L", "0xff060b14L"),   # background/surface obsidian navy
        ("0xffe3e7f2L", "0xfff1f5f9L"),   # onSurface crisp white-slate
        ("0xff242b3bL", "0xff132238L"),   # surfaceVariant
        ("0xffa9b2c6L", "0xff9fb4ccL"),   # onSurfaceVariant
        ("0xff070a12L", "0xff050911L"),   # surfaceContainerLowest
        ("0xff111725L", "0xff0b1626L"),   # surfaceContainerLow
        ("0xff151c2cL", "0xff0e1b2eL"),   # surfaceContainer (cards)
        ("0xff1c2436L", "0xff14253dL"),   # surfaceContainerHigh
        ("0xff242d42L", "0xff1c3250L"),   # surfaceContainerHighest
        ("0xff6d778cL", "0xff486588L"),   # outline
        ("0xff2c3446L", "0xff1f3654L"),   # outlineVariant
    ]
    swapped = 0
    for old_c, new_c in color_swaps:
        if old_c in tt:
            tt = tt.replace(old_c, new_c)
            swapped += 1
    tt = replace_once(
        tt,
        "if-eqz p0, :cond_53\n\n    .line 141\n    sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;",
        "sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;\n\n    goto :goto_55\n\n    if-eqz p0, :cond_53\n\n    .line 141\n    sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;",
        "PhoneTheme force PhoneDark",
    )
    open(theme_p, "w", encoding="utf-8").write(tt)
    print(f"    * Patched CarThemeKt.PhoneDark ({swapped} obsidian-blue tokens, forced PhoneDark globally)")

    # 2) Redirect PhoneHomeKt.PhoneBottomBar -> VauPlayShowroomNavBarHost (floating glass pill bar)
    ph_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "PhoneHomeKt.smali")
    ph = open(ph_p, "r", encoding="utf-8").read()
    m_pb = re.search(
        r"(\.method public static final PhoneBottomBar\(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I\)V.*?\.end method)",
        ph,
        re.S,
    )
    if not m_pb:
        raise RuntimeError("PhoneBottomBar not found in PhoneHomeKt.smali")
    new_pb = """.method public static final PhoneBottomBar(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
    .registers 6

    const v0, 0x56415593

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;

    move-result-object v0

    invoke-static {p0, p1, v0}, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarHost;->render(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;)V

    invoke-interface {v0}, Landroidx/compose/runtime/Composer;->endRestartGroup()Landroidx/compose/runtime/ScopeUpdateScope;

    move-result-object v0

    if-eqz v0, :cond_end_pb

    new-instance v1, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;

    invoke-direct {v1, p0, p1, p3}, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;-><init>(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;I)V

    invoke-interface {v0, v1}, Landroidx/compose/runtime/ScopeUpdateScope;->updateScope(Lkotlin/jvm/functions/Function2;)V

    :cond_end_pb
    return-void
.end method"""
    ph = ph[:m_pb.start()] + new_pb + ph[m_pb.end():]
    open(ph_p, "w", encoding="utf-8").write(ph)

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    upd_smali = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function2;

.field private final tab:Lnet/prototux/aare/ui/PhoneTab;
.field private final onTab:Lkotlin/jvm/functions/Function1;
.field private final changed:I

.method public constructor <init>(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;I)V
    .registers 4
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->tab:Lnet/prototux/aare/ui/PhoneTab;
    iput-object p2, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->onTab:Lkotlin/jvm/functions/Function1;
    iput p3, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->changed:I
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 6
    check-cast p1, Landroidx/compose/runtime/Composer;
    check-cast p2, Ljava/lang/Integer;
    iget-object v0, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->tab:Lnet/prototux/aare/ui/PhoneTab;
    iget-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->onTab:Lkotlin/jvm/functions/Function1;
    iget v2, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->changed:I
    or-int/lit8 v2, v2, 0x1
    invoke-static {v0, v1, p1, v2}, Lnet/prototux/aare/ui/PhoneHomeKt;->PhoneBottomBar(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomNavBarUpdate.smali"), "w", encoding="utf-8").write(upd_smali)
    print("    * Patched PhoneHomeKt.PhoneBottomBar -> VauPlayShowroomNavBarHost (floating glass pill dock)")

    # 3) Keep 100% original Compose Home UI & features — only refine HeroCard gradients to luxury obsidian-blue
    ph2 = open(ph_p, "r", encoding="utf-8").read()
    hero_swaps = [
        ("0xff1d4ed8L", "0xff1a649eL"),   # waiting hero top: harsh royal blue -> luxury metallic ocean blue
        ("0xff4c1d95L", "0xff0b2240L"),   # waiting hero bottom: purple -> deep obsidian navy
        ("0xff0e7c57L", "0xff0b6e56L"),   # connected hero top: refined emerald
        ("0xff083d2dL", "0xff062620L"),   # connected hero bottom: deep obsidian emerald
        ("0xff14213dL", "0xff0e1b2eL"),   # card tint alignment
    ]
    hcnt = 0
    for old_c, new_c in hero_swaps:
        if old_c in ph2:
            ph2 = ph2.replace(old_c, new_c)
            hcnt += 1
    open(ph_p, "w", encoding="utf-8").write(ph2)
    print(f"    * Restored original Compose Home UI; upgraded {hcnt} HeroCard luxury gradient tokens")

    # 4) Replace PhoneHomeKt.HomeHeader -> VauPlayGreetingHeaderHost (Sun/Moon icon + Chào buổi sáng/chiều/tối)
    ph3 = open(ph_p, "r", encoding="utf-8").read()
    m_hh = re.search(
        r"(\.method public static final HomeHeader\(Landroidx/compose/runtime/Composer;I\)V.*?\.end method)",
        ph3,
        re.S,
    )
    if not m_hh:
        raise RuntimeError("HomeHeader not found in PhoneHomeKt.smali")
    new_hh = """.method public static final HomeHeader(Landroidx/compose/runtime/Composer;I)V
    .registers 4

    const v0, 0x56415595

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;

    move-result-object v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderHost;->render(Landroidx/compose/runtime/Composer;)V

    invoke-interface {v0}, Landroidx/compose/runtime/Composer;->endRestartGroup()Landroidx/compose/runtime/ScopeUpdateScope;

    move-result-object v0

    if-eqz v0, :cond_end_hh

    new-instance v1, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;

    invoke-direct {v1, p1}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;-><init>(I)V

    invoke-interface {v0, v1}, Landroidx/compose/runtime/ScopeUpdateScope;->updateScope(Lkotlin/jvm/functions/Function2;)V

    :cond_end_hh
    return-void
.end method"""
    ph3 = ph3[:m_hh.start()] + new_hh + ph3[m_hh.end():]
    open(ph_p, "w", encoding="utf-8").write(ph3)

    hh_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderHost;
.super Ljava/lang/Object;

.method public static final render(Landroidx/compose/runtime/Composer;)V
    .registers 7

    const v0, 0x56415596

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p0

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayGreetingHeaderHost.smali"), "w", encoding="utf-8").write(hh_host)

    hh_upd = """.class public final Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function2;

.field private final changed:I

.method public constructor <init>(I)V
    .registers 2
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput p1, p0, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;->changed:I
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 4
    check-cast p1, Landroidx/compose/runtime/Composer;
    check-cast p2, Ljava/lang/Integer;
    iget v0, p0, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;->changed:I
    or-int/lit8 v0, v0, 0x1
    invoke-static {p1, v0}, Lnet/prototux/aare/ui/PhoneHomeKt;->HomeHeader(Landroidx/compose/runtime/Composer;I)V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method
"""
    open(os.path.join(vp_dir, "VauPlayGreetingHeaderUpdate.smali"), "w", encoding="utf-8").write(hh_upd)
    print("    * Patched PhoneHomeKt.HomeHeader -> VauPlayGreetingHeaderHost (Sun/Moon greeting)")

    # 5) Hook VauPlayAutoBugReporter.install(this) in AareApp.onCreate()
    app_p = os.path.join(smali4_dir, "net", "prototux", "aare", "AareApp.smali")
    app_t = open(app_p, "r", encoding="utf-8").read()
    hook_anchor = "invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayGlobalKeyboard;->install(Landroid/app/Application;)V"
    hook_repl = hook_anchor + "\n\n    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayAutoBugReporter;->install(Landroid/content/Context;)V"
    app_t = replace_once(app_t, hook_anchor, hook_repl, "AareApp bug reporter install hook")
    open(app_p, "w", encoding="utf-8").write(app_t)
    print("    * Hooked VauPlayAutoBugReporter.install(Context) into AareApp.onCreate()")

    # 6) Fix AccountScreensKt$SendLogDialog$1$1$1$1 VerifyError (dangling move-result-object v1 after const-string)
    #    and wire it to VauPlayAutoBugReporter.sendManualReport(ctx, note) -> GitHub bug/<Device>_<Date>.log!
    sl_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "AccountScreensKt$SendLogDialog$1$1$1$1.smali")
    if os.path.exists(sl_p):
        sl_t = open(sl_p, "r", encoding="utf-8").read()
        old_sl = """    const-string v1, "DA_GO_GUI_LOG"

    move-result-object v1"""
        new_sl = """    invoke-static {v3, v4}, Lnet/prototux/aare/vauplay/VauPlayAutoBugReporter;->sendManualReport(Landroid/content/Context;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v1"""
        sl_t = replace_once(sl_t, old_sl, new_sl, "Fix SendLogDialog VerifyError -> VauPlayAutoBugReporter.sendManualReport")
        open(sl_p, "w", encoding="utf-8").write(sl_t)
        print("    * Fixed SendLogDialog VerifyError & wired to VauPlayAutoBugReporter.sendManualReport")

    # 7) Tighten Home LazyColumn vertical spacing slightly (16dp -> 10dp) so Greeting header sits snugly above Chưa kết nối
    ma_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "MainActivityKt.smali")
    ma_t = open(ma_p, "r", encoding="utf-8").read()
    old_sp = """    const/high16 v4, 0x41800000    # 16.0f

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v7

    .line 306
    invoke-static {v3, v7}, Landroidx/compose/foundation/layout/PaddingKt;->PaddingValues-YgX7TsA(FF)Landroidx/compose/foundation/layout/PaddingValues;

    move-result-object v11

    .line 307
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 4824
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    new_sp = """    const/high16 v4, 0x41200000    # 10.0f

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v7

    .line 306
    invoke-static {v3, v7}, Landroidx/compose/foundation/layout/PaddingKt;->PaddingValues-YgX7TsA(FF)Landroidx/compose/foundation/layout/PaddingValues;

    move-result-object v11

    .line 307
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 4824
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    ma_t = replace_once(ma_t, old_sp, new_sp, "Tighten Home header-to-HeroCard spacing (16dp -> 10dp)")
    open(ma_p, "w", encoding="utf-8").write(ma_t)
    print("    * Tightened Home spacing (16dp -> 10dp) so header sits snugly above HeroCard")

    # 8) Remove external "Xuất file log" (setup_log_save) TextButton from LogCard; keep only "Xuất file log nội bộ"
    old_save_btn = """    sget-object v1, Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;->INSTANCE:Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;

    invoke-virtual {v1}, Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;->getLambda$1013082093$app()Lkotlin/jvm/functions/Function3;

    move-result-object v9

    const/high16 v11, 0x30000000

    const/16 v12, 0x1fe

    const/4 v1, 0x0

    const/4 v2, 0x0

    move-object/from16 v33, v3

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    move-object/from16 v14, v33

    move/from16 v15, v36

    move-object/from16 v13, v38

    invoke-static/range {v0 .. v12}, Landroidx/compose/material3/ButtonKt;->TextButton(Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;ZLandroidx/compose/ui/graphics/Shape;Landroidx/compose/material3/ButtonColors;Landroidx/compose/material3/ButtonElevation;Landroidx/compose/foundation/BorderStroke;Landroidx/compose/foundation/layout/PaddingValues;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V"""
    new_save_btn = """    move-object/from16 v33, v3

    move-object/from16 v14, v33

    move/from16 v15, v36

    move-object/from16 v13, v38"""
    ma_t = open(ma_p, "r", encoding="utf-8").read()
    ma_t = replace_once(ma_t, old_save_btn, new_save_btn, "Remove external setup_log_save TextButton in LogCard")
    open(ma_p, "w", encoding="utf-8").write(ma_t)
    print("    * Removed external Xuất file log button; kept only Xuất file log nội bộ")


def main():
    t0 = time.time()
    assert os.path.exists(SRC_APK), f"Missing {SRC_APK}"
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print(f"[*] Extracting & disassembling classes4.dex from {OLD_VER_NAME}...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    compile_helpers(smali4_dir)
    patch_dash_map_dual_dial_v152(smali4_dir)
    patch_back_navigation(smali4_dir)
    aare_app_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "AareApp.smali")
    aa_txt = open(aare_app_fp, "r", encoding="utf-8").read()
    aa_txt = replace_once(
        aa_txt,
        "    sput-object p0, Lnet/prototux/aare/AareApp;->instance:Lnet/prototux/aare/AareApp;",
        "    sput-object p0, Lnet/prototux/aare/AareApp;->instance:Lnet/prototux/aare/AareApp;\n\n    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayGlobalKeyboard;->install(Landroid/app/Application;)V",
        "Install VauPlayGlobalKeyboard in AareApp.onCreate()",
    )
    open(aare_app_fp, "w", encoding="utf-8").write(aa_txt)
    print("    * Hooked VauPlayGlobalKeyboard.install(Application) into AareApp.onCreate()")
    patch_nav_notifications(smali4_dir)
    patch_dashboard_primitives_v152(smali4_dir)
    patch_car_audio_out_v154(smali4_dir)
    patch_dock_autohide_v153(smali4_dir)
    # v1.5.7: Remove "Vau" dashboard (leave ONLY Map HUD) & force Settings.getDashboardStyle() -> "map_hud"
    ds_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "DashboardStoreScreenKt.smali")
    ds_txt = open(ds_fp, "r", encoding="utf-8").read()
    old_cat = r"""    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;

    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;

    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v1}, Landroidx/compose/material/icons/rounded/StarKt;->getStar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v5

    const-wide v1, 0xfff5c451L

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v6

    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage_3:I

    const/4 v9, 0x1

    const/4 v10, 0x0

    const-string/jumbo v11, "\u2605 Vau"

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x0

    aput-object v3, v0, v1

    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;

    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v1}, Landroidx/compose/material/icons/rounded/MapKt;->getMap(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v5

    const-wide v1, 0xff0a84ffL

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v6

    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_map_hud:I

    const/4 v9, 0x1

    const/4 v10, 0x0

    const/4 v11, 0x0

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x1

    aput-object v3, v0, v1"""
    new_cat = r"""    const/4 v0, 0x1

    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;

    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;

    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v1}, Landroidx/compose/material/icons/rounded/MapKt;->getMap(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v5

    const-wide v1, 0xff0a84ffL

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v6

    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_map_hud:I

    const/4 v9, 0x1

    const/4 v10, 0x0

    const-string/jumbo v11, "Giao di\u1ec7n"

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x0

    aput-object v3, v0, v1"""
    ds_txt = replace_once(ds_txt, old_cat, new_cat, "Remove VIP_GARAGE_3 from DASHBOARD_CATALOG, keep ONLY MAP_HUD")
    ds_txt = ds_txt.replace(r"B\u1ea3ng l\u00e1i ", r"Giao di\u1ec7n ")
    ds_txt = ds_txt.replace(r"b\u1ea3ng l\u00e1i", r"giao di\u1ec7n")
    open(ds_fp, "w", encoding="utf-8").write(ds_txt)
    print("    * Removed Vau dashboard; kept only Map HUD & renamed Bảng lái -> Giao diện")

    ph_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "PhoneHomeKt.smali")
    ph_txt = open(ph_fp, "r", encoding="utf-8").read()
    ph_txt = ph_txt.replace(r"b\u1ea3ng l\u00e1i", r"giao di\u1ec7n")
    open(ph_fp, "w", encoding="utf-8").write(ph_txt)

    st_fp = os.path.join(smali4_dir, "net", "prototux", "aare", "Settings.smali")
    st_txt = open(st_fp, "r", encoding="utf-8").read()
    old_gds = """    :cond_e
    return-object v0"""
    new_gds = """    :cond_e
    return-object v2"""
    st_txt = replace_once(st_txt, old_gds, new_gds, "Force Settings.getDashboardStyle() to map_hud")
    open(st_fp, "w", encoding="utf-8").write(st_txt)
    print("    * Forced Settings.getDashboardStyle() -> map_hud")

    sync_version(smali4_dir)

    patch_showroom_phone_ui(smali4_dir)
    print("[*] Splitting net/prototux/aare/vauplay -> classes6.dex (avoid 65K method limit in classes4.dex)...")
    smali6_dir = os.path.join(WORK_DIR, "smali6")
    if os.path.exists(smali6_dir):
        shutil.rmtree(smali6_dir)
    vp_src = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    vp_dst = os.path.join(smali6_dir, "net", "prototux", "aare", "vauplay")
    os.makedirs(os.path.dirname(vp_dst), exist_ok=True)
    shutil.move(vp_src, vp_dst)

    print("[*] Assembling & verifying classes4.dex + classes6.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    out_dex6 = os.path.join(WORK_DIR, "classes6.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali4")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump4 verify")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali6_dir, "-o", out_dex6], "smali6")
    run_step([DEXDUMP_EXE, "-c", out_dex6], "dexdump6 verify")

    print(f"[*] Updating apktool.yml version -> {NEW_VER_NAME} ({NEW_VER_CODE})...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)

    vi_strings = os.path.join(dec_dir, "res", "values-vi", "strings.xml")
    if os.path.exists(vi_strings):
        s_txt = open(vi_strings, "r", encoding="utf-8").read()
        s_txt = s_txt.replace('<string name="tab_dashboards">Bảng lái</string>', '<string name="tab_dashboards">Giao diện</string>')
        s_txt = s_txt.replace('<string name="dash_style_title">Giao diện bảng lái</string>', '<string name="dash_style_title">Giao diện</string>')
        s_txt = s_txt.replace('<string name="dash_style_map_hud">Bản đồ</string>', '<string name="dash_style_map_hud">Giao diện bản đồ</string>')
        open(vi_strings, "w", encoding="utf-8").write(s_txt)
        print("    * Updated values-vi/strings.xml: Bảng lái -> Giao diện")
        s_txt = s_txt.replace('<string name="log_send">Xuất file log</string>', '<string name="log_send">Xuất file log nội bộ</string>')
        open(vi_strings, "w", encoding="utf-8").write(s_txt)
        print("    * Updated values-vi/strings.xml: log_send -> Xuất file log nội bộ")



    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print(f"[*] Repackaging, aligning & signing {NEW_VER_NAME}...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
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
            else:
                data = zin.read(fn)
            zi = zipfile.ZipInfo(fn)
            if fn == "resources.arsc" or fn.endswith((".so", ".mp3")):
                zi.compress_type = zipfile.ZIP_STORED
            else:
                zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
        if "classes6.dex" not in zin.namelist():
            with open(out_dex6, "rb") as f:
                data6 = f.read()
            zi6 = zipfile.ZipInfo("classes6.dex")
            zi6.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi6, data6)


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
