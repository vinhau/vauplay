import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.4.0_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.4.1_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v141_run")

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

OLD_VER_NAME = "1.4.0"
NEW_VER_NAME = "1.4.1"
OLD_VER_CODE = 10400
NEW_VER_CODE = 10401
OLD_VER_CODE_HEX = "0x28a0"
NEW_VER_CODE_HEX = "0x28a1"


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


def replace_method_body(text, signature_prefix, new_method_smali, desc):
    idx = text.find(signature_prefix)
    if idx == -1:
        raise RuntimeError(f"Method not found for [{desc}]: {signature_prefix}")
    end_marker = ".end method"
    end_idx = text.find(end_marker, idx)
    if end_idx == -1:
        raise RuntimeError(f".end method not found for [{desc}]")
    end_idx += len(end_marker)
    return text[:idx] + new_method_smali + text[end_idx:]


def write_extra_stubs(stub_src_dir):
    vp = os.path.join(stub_src_dir, "net", "prototux", "aare", "vauplay")
    os.makedirs(vp, exist_ok=True)
    with open(os.path.join(vp, "VauPlayVip3State.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "public final class VauPlayVip3State {\n"
            "    public static String getMapHudYoutubePkg() { return null; }\n"
            "    public static void setMapHudYoutubePkg(String pkg) {}\n"
            "    public static void closeMapHudYoutube() {}\n"
            "    public static boolean isMapHudYoutubeLarge() { return false; }\n"
            "    public static void toggleMapHudYoutubeLarge() {}\n"
            "    public static void setDockVisible(boolean visible) {}\n"
            "}\n"
        )
    with open(os.path.join(vp, "VauPlayMods.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import android.content.Context;\n"
            "public final class VauPlayMods {\n"
            "    public static String getSpeedAppPackage(Context ctx) { return \"com.chisadin.linhtinh\"; }\n"
            "}\n"
        )


def compile_helpers(smali4_dir):
    stubs_src = os.path.join(WORK_DIR, "stubs_src")
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_src, stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    write_extra_stubs(stubs_src)

    stub_files = [
        os.path.join(JAVA_STUBS, "kotlin", "Unit.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function1.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "car", "VietmapSpeed.java"),
        os.path.join(stubs_src, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.java"),
        os.path.join(stubs_src, "net", "prototux", "aare", "vauplay", "VauPlayMods.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    java_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWazeSpeedBridge.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVoiceFast.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayMapHudCircleCtrlView.java"),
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
    for prefix in ("VauPlayWazeSpeedBridge", "VauPlayVoiceFast", "VauPlayMapHudCircleCtrlView"):
        for f in os.listdir(vp_dir):
            if f.startswith(prefix) and f.endswith(".smali"):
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
    print(f"    * Compiled & injected {copied} smali files (WazeSpeedBridge, VoiceFast, MapHudCircleCtrlView)")


def write_new_maphud_dual_host(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayMapHudDualHost.smali")
    smali = """.class public final Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;
.super Ljava/lang/Object;
.source "VauPlayMapHudDualHost.kt"


# direct methods
.method public static final shouldRenderFullscreenBg(Lnet/prototux/aare/ui/car/CarUiState;)Z
    .registers 3

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return v0

    :cond_4
    invoke-virtual {p0}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object v1

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq v1, p0, :cond_d

    return v0

    :cond_d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getCarRuntime()Ljava/lang/Object;

    move-result-object v1

    instance-of v1, v1, Lnet/prototux/aare/host/CarRuntime;

    if-nez v1, :cond_16

    return v0

    :cond_16
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapHudYoutubePkg()Ljava/lang/String;

    move-result-object v1

    if-nez v1, :cond_1d

    return v0

    :cond_1d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isMapHudYoutubeLarge()Z

    move-result v0

    return v0
.end method

.method public static final shouldRenderCircleInDial(Lnet/prototux/aare/ui/car/CarUiState;)Z
    .registers 3

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return v0

    :cond_4
    invoke-virtual {p0}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object v1

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq v1, p0, :cond_d

    return v0

    :cond_d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getCarRuntime()Ljava/lang/Object;

    move-result-object v1

    instance-of v1, v1, Lnet/prototux/aare/host/CarRuntime;

    if-nez v1, :cond_16

    return v0

    :cond_16
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapHudYoutubePkg()Ljava/lang/String;

    move-result-object v1

    if-nez v1, :cond_1d

    return v0

    :cond_1d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isMapHudYoutubeLarge()Z

    move-result v1

    if-nez v1, :cond_24

    const/4 v0, 0x1

    :cond_24
    return v0
.end method

.method public static final renderFullscreenBg(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V
    .registers 12

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getCarRuntime()Ljava/lang/Object;

    move-result-object v0

    instance-of v1, v0, Lnet/prototux/aare/host/CarRuntime;

    if-nez v1, :cond_9

    return-void

    :cond_9
    check-cast v0, Lnet/prototux/aare/host/CarRuntime;

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapHudYoutubePkg()Ljava/lang/String;

    move-result-object v2

    if-nez v2, :cond_12

    return-void

    :cond_12
    const v1, 0x5641555a

    invoke-interface {p2, v1}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    const/4 v3, 0x5

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;

    const/16 v6, 0x6c30

    const/4 v7, 0x0

    move-object v1, p1

    move-object v5, p2

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method

.method public static final renderCircleInDial(Lnet/prototux/aare/ui/car/CarUiState;ZFLandroidx/compose/runtime/Composer;I)V
    .registers 21

    move-object/from16 v4, p3

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getCarRuntime()Ljava/lang/Object;

    move-result-object v0

    instance-of v1, v0, Lnet/prototux/aare/host/CarRuntime;

    if-nez v1, :cond_b

    return-void

    :cond_b
    move-object v8, v0

    check-cast v8, Lnet/prototux/aare/host/CarRuntime;

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapHudYoutubePkg()Ljava/lang/String;

    move-result-object v10

    if-nez v10, :cond_15

    return-void

    :cond_15
    const v0, 0x5641555b

    invoke-interface {v4, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    # Circle container matching DualNavDial exact size
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    move/from16 v1, p2

    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    invoke-static {}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->getCircleShape()Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v1

    check-cast v1, Landroidx/compose/ui/graphics/Shape;

    invoke-static {v0, v1}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const-wide v2, 0xff080d18L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v2

    const/4 v5, 0x0

    const/4 v6, 0x2

    const/4 v7, 0x0

    move-object v1, v0

    move-object v0, v1

    move-wide v1, v2

    move-object v3, v5

    move v4, v6

    move-object v5, v7

    invoke-static/range {v0 .. v5}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    # Glowing circular ring (cyan in night, blue in day)
    if-eqz p1, :cond_51

    const-wide v1, 0xff38bdf8L

    goto :goto_56

    :cond_51
    const-wide v1, 0xff0a84ffL

    :goto_56
    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v2

    const/high16 v1, 0x40200000    # 2.5f

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v1

    invoke-static {}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->getCircleShape()Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v4

    check-cast v4, Landroidx/compose/ui/graphics/Shape;

    invoke-static {v0, v1, v2, v3, v4}, Landroidx/compose/foundation/BorderKt;->border-xT4_qwU(Landroidx/compose/ui/Modifier;FJLandroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    move-object/from16 v4, p3

    sget-object v1, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/Alignment$Companion;->getCenter()Landroidx/compose/ui/Alignment;

    move-result-object v1

    const/4 v2, 0x0

    invoke-static {v1, v2}, Landroidx/compose/foundation/layout/BoxKt;->maybeCachedBoxMeasurePolicy(Landroidx/compose/ui/Alignment;Z)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v1

    invoke-static {v4, v2}, Landroidx/compose/runtime/ComposablesKt;->getCurrentCompositeKeyHashCode(Landroidx/compose/runtime/Composer;I)J

    move-result-wide v2

    invoke-static {v2, v3}, Ljava/lang/Long;->hashCode(J)I

    move-result v2

    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->getCurrentCompositionLocalMap()Landroidx/compose/runtime/CompositionLocalMap;

    move-result-object v3

    invoke-static {v4, v0}, Landroidx/compose/ui/ComposedModifierKt;->materializeModifier(Landroidx/compose/runtime/Composer;Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    sget-object v5, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v5}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getConstructor()Lkotlin/jvm/functions/Function0;

    move-result-object v5

    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->getApplier()Landroidx/compose/runtime/Applier;

    move-result-object v6

    instance-of v6, v6, Landroidx/compose/runtime/Applier;

    if-nez v6, :cond_98

    invoke-static {}, Landroidx/compose/runtime/ComposablesKt;->invalidApplier()V

    :cond_98
    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->startReusableNode()V

    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->getInserting()Z

    move-result v6

    if-eqz v6, :cond_a5

    invoke-interface {v4, v5}, Landroidx/compose/runtime/Composer;->createNode(Lkotlin/jvm/functions/Function0;)V

    goto :goto_a8

    :cond_a5
    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->useNode()V

    :goto_a8
    invoke-static {v4}, Landroidx/compose/runtime/Updater;->constructor-impl(Landroidx/compose/runtime/Composer;)Landroidx/compose/runtime/Composer;

    move-result-object v5

    sget-object v6, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetMeasurePolicy()Lkotlin/jvm/functions/Function2;

    move-result-object v6

    invoke-static {v5, v1, v6}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetResolvedCompositionLocals()Lkotlin/jvm/functions/Function2;

    move-result-object v1

    invoke-static {v5, v3, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    sget-object v2, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetCompositeKeyHash()Lkotlin/jvm/functions/Function2;

    move-result-object v2

    invoke-static {v5, v1, v2}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getApplyOnDeactivatedNodeAssertion()Lkotlin/jvm/functions/Function1;

    move-result-object v1

    invoke-static {v5, v1}, Landroidx/compose/runtime/Updater;->reconcile-impl(Landroidx/compose/runtime/Composer;Lkotlin/jvm/functions/Function1;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetModifier()Lkotlin/jvm/functions/Function2;

    move-result-object v1

    invoke-static {v5, v0, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    # Live YouTube stream cropped inside circle (slot 5)
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/4 v1, 0x0

    const/4 v2, 0x1

    const/4 v3, 0x0

    invoke-static {v0, v1, v2, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v9

    const/4 v11, 0x5

    sget-object v12, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost$YtFallback;

    const/16 v14, 0x6c30

    const/4 v15, 0x0

    move-object v13, v4

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt;->EmbeddedGoogleMap(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Ljava/lang/String;ILkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    # Compact floating glass pill ([⤢] | [✕]) docked at BottomCenter inside the circle
    sget-object v0, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    sget-object v2, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;

    move-result-object v2

    invoke-interface {v0, v1, v2}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/4 v1, 0x0

    const/high16 v2, 0x41200000    # 10.0f

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v2

    invoke-static {v0, v1, v1, v1, v2}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v1, 0x42a00000    # 80.0f

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v1

    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v1, 0x41e00000    # 28.0f

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v1

    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMapHudCircleCtrlView;->circleFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMapHudCircleCtrlView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x1b0

    const/4 v5, 0x0

    move-object/from16 v3, p3

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface/range {p3 .. p3}, Landroidx/compose/runtime/Composer;->endNode()V

    invoke-interface/range {p3 .. p3}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method

.method public static final renderOverlay(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/runtime/Composer;I)V
    .registers 13

    # Only render compact [⤡ Thu nhỏ | ✕] pill when YouTube is FULLSCREEN behind dials.
    # In Circle-in-Dial mode, VauPlayMapHudDualHost.renderCircleInDial runs inside the right dial slot!
    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;->shouldRenderFullscreenBg(Lnet/prototux/aare/ui/car/CarUiState;)Z

    move-result v0

    if-nez v0, :cond_7

    return-void

    :cond_7
    const v0, 0x5641555c

    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/4 v1, 0x0

    const/4 v2, 0x1

    const/4 v3, 0x0

    invoke-static {v0, v1, v2, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/Alignment$Companion;->getTopEnd()Landroidx/compose/ui/Alignment;

    move-result-object v1

    const/4 v2, 0x0

    invoke-static {v1, v2}, Landroidx/compose/foundation/layout/BoxKt;->maybeCachedBoxMeasurePolicy(Landroidx/compose/ui/Alignment;Z)Landroidx/compose/ui/layout/MeasurePolicy;

    move-result-object v1

    invoke-static {p1, v2}, Landroidx/compose/runtime/ComposablesKt;->getCurrentCompositeKeyHashCode(Landroidx/compose/runtime/Composer;I)J

    move-result-wide v2

    invoke-static {v2, v3}, Ljava/lang/Long;->hashCode(J)I

    move-result v2

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->getCurrentCompositionLocalMap()Landroidx/compose/runtime/CompositionLocalMap;

    move-result-object v3

    invoke-static {p1, v0}, Landroidx/compose/ui/ComposedModifierKt;->materializeModifier(Landroidx/compose/runtime/Composer;Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v0

    sget-object v4, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v4}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getConstructor()Lkotlin/jvm/functions/Function0;

    move-result-object v4

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->getApplier()Landroidx/compose/runtime/Applier;

    move-result-object v5

    instance-of v5, v5, Landroidx/compose/runtime/Applier;

    if-nez v5, :cond_46

    invoke-static {}, Landroidx/compose/runtime/ComposablesKt;->invalidApplier()V

    :cond_46
    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->startReusableNode()V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->getInserting()Z

    move-result v5

    if-eqz v5, :cond_53

    invoke-interface {p1, v4}, Landroidx/compose/runtime/Composer;->createNode(Lkotlin/jvm/functions/Function0;)V

    goto :goto_56

    :cond_53
    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->useNode()V

    :goto_56
    invoke-static {p1}, Landroidx/compose/runtime/Updater;->constructor-impl(Landroidx/compose/runtime/Composer;)Landroidx/compose/runtime/Composer;

    move-result-object v4

    sget-object v5, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v5}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetMeasurePolicy()Lkotlin/jvm/functions/Function2;

    move-result-object v5

    invoke-static {v4, v1, v5}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetResolvedCompositionLocals()Lkotlin/jvm/functions/Function2;

    move-result-object v1

    invoke-static {v4, v3, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    sget-object v2, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetCompositeKeyHash()Lkotlin/jvm/functions/Function2;

    move-result-object v2

    invoke-static {v4, v1, v2}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getApplyOnDeactivatedNodeAssertion()Lkotlin/jvm/functions/Function1;

    move-result-object v1

    invoke-static {v4, v1}, Landroidx/compose/runtime/Updater;->reconcile-impl(Landroidx/compose/runtime/Composer;Lkotlin/jvm/functions/Function1;)V

    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;

    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetModifier()Lkotlin/jvm/functions/Function2;

    move-result-object v1

    invoke-static {v4, v0, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/4 v1, 0x0

    const/high16 v2, 0x42680000    # 58.0f

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v2

    const/high16 v3, 0x41600000    # 14.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    invoke-static {v0, v1, v2, v3, v1}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v1, 0x42e80000    # 116.0f

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v1

    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v1, 0x42000000    # 32.0f

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v1

    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMapHudCircleCtrlView;->fullscreenFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v4

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMapHudCircleCtrlView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v6

    const/16 v8, 0x1b0

    const/4 v9, 0x0

    move-object v7, p1

    invoke-static/range {v4 .. v9}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endNode()V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    with open(fp, "w", encoding="utf-8") as f:
        f.write(smali)
    print("    * Rewrote VauPlayMapHudDualHost (Circle-in-Dial + Fullscreen-Behind-Dials)")


def patch_dash_map_dual_dial(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # 1) Fullscreen YouTube BEHIND top clock, both circular dials, and bottom dock
    old_bg = """    invoke-static {v13}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v13

    move-object/from16 v14, p0

    invoke-interface {v14, v6, v11, v13}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;"""

    new_bg = """    move-object/from16 v14, p2

    invoke-static {v14}, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;->shouldRenderFullscreenBg(Lnet/prototux/aare/ui/car/CarUiState;)Z

    move-result v14

    if-eqz v14, :cond_vau_nav_map_bg

    const v14, 0x56415561

    invoke-interface {v11, v14}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    move-object/from16 v14, p2

    const/4 v13, 0x0

    invoke-static {v14, v6, v11, v13}, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;->renderFullscreenBg(Lnet/prototux/aare/ui/car/CarUiState;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    goto :cond_vau_after_bg

    :cond_vau_nav_map_bg
    const v14, 0x56415562

    invoke-interface {v11, v14}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {v13}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v13

    move-object/from16 v14, p0

    invoke-interface {v14, v6, v11, v13}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    :cond_vau_after_bg"""

    txt = replace_once(txt, old_bg, new_bg, "MAP_HUD fullscreen YouTube behind dials")

    # 2) Circle-in-Dial YouTube right inside the DualNavDial slot
    old_right = """    const/16 v2, 0x6000

    move/from16 p4, p1

    move-object/from16 p3, p2

    move-object/from16 p7, v0

    move-object/from16 p6, v1

    move/from16 p9, v2

    move/from16 p5, v10

    move-object/from16 p8, v11

    .line 238
    invoke-static/range {p3 .. p9}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DualNavDial-942rkJo(Lnet/prototux/aare/ui/car/CarUiState;ZFLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V"""

    new_right = """    move-object/from16 p3, p2

    invoke-static/range {p3 .. p3}, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;->shouldRenderCircleInDial(Lnet/prototux/aare/ui/car/CarUiState;)Z

    move-result v2

    if-eqz v2, :cond_vau_dual_nav_dial

    const v2, 0x56415563

    invoke-interface {v11, v2}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    move/from16 p4, p1

    move-object/from16 p3, p2

    move/from16 p5, v10

    move-object/from16 p6, v11

    const/16 p7, 0x0

    invoke-static/range {p3 .. p7}, Lnet/prototux/aare/vauplay/VauPlayMapHudDualHost;->renderCircleInDial(Lnet/prototux/aare/ui/car/CarUiState;ZFLandroidx/compose/runtime/Composer;I)V

    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    goto :cond_vau_after_right_dial

    :cond_vau_dual_nav_dial
    const v2, 0x56415564

    invoke-interface {v11, v2}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    const/16 v2, 0x6000

    move/from16 p4, p1

    move-object/from16 p3, p2

    move-object/from16 p7, v0

    move-object/from16 p6, v1

    move/from16 p9, v2

    move/from16 p5, v10

    move-object/from16 p8, v11

    .line 238
    invoke-static/range {p3 .. p9}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DualNavDial-942rkJo(Lnet/prototux/aare/ui/car/CarUiState;ZFLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    :cond_vau_after_right_dial"""

    txt = replace_once(txt, old_right, new_right, "MAP_HUD YouTube Circle-in-Dial slot")

    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Patched DashMapDualDialKt (Fullscreen-Behind-Dials + Circle-in-Dial)")


def patch_car_voice(smali4_dir):
    # 1) CarVoice.smali: applyFastExtras(intent) + faster error finish timeout
    cv_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(cv_path, "r", encoding="utf-8").read()
    cv = replace_once(
        cv,
        """    invoke-direct {p0, v0}, Lnet/prototux/aare/host/CarVoice;->openCarMic(Landroid/content/Intent;)V

    .line 82
    :cond_bd""",
        """    invoke-direct {p0, v0}, Lnet/prototux/aare/host/CarVoice;->openCarMic(Landroid/content/Intent;)V

    .line 82
    :cond_bd
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayVoiceFast;->applyFastExtras(Landroid/content/Intent;)V""",
        "CarVoice applyFastExtras",
    )
    cv = replace_once(
        cv,
        """    const-wide/16 v1, 0xbb8

    invoke-direct {p0, v0, v1, v2}, Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        """    const-wide/16 v1, 0x7d0

    invoke-direct {p0, v0, v1, v2}, Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        "CarVoice startListening error finish 3s -> 2s",
    )
    open(cv_path, "w", encoding="utf-8").write(cv)

    # 2) CarVoice$listener$1.smali: instant command hook + shorter finish delays
    l1_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice$listener$1.smali")
    l1 = open(l1_path, "r", encoding="utf-8").read()
    l1 = replace_once(
        l1,
        """    const-wide/16 v0, 0xbb8

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        """    const-wide/16 v0, 0x7d0

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        "CarVoice listener onError finish 3s -> 2s",
    )
    l1 = replace_once(
        l1,
        """    const-wide/16 v0, 0x9c4

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        """    const-wide/16 v0, 0x578

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        "CarVoice listener not-heard finish 2.5s -> 1.4s",
    )
    l1 = replace_once(
        l1,
        """    .line 236
    :cond_6f
    # invokes: Lnet/prototux/aare/host/CarVoice;->voiceApps()Ljava/util/List;""",
        """    .line 236
    :cond_6f
    # invokes: Lnet/prototux/aare/host/CarVoice;->getContext()Landroid/content/Context;
    invoke-static {v2}, Lnet/prototux/aare/host/CarVoice;->access$getContext(Lnet/prototux/aare/host/CarVoice;)Landroid/content/Context;

    move-result-object v3

    invoke-static {v3, v1}, Lnet/prototux/aare/vauplay/VauPlayVoiceFast;->tryInstantActionList(Landroid/content/Context;Ljava/util/List;)Ljava/lang/String;

    move-result-object v3

    if-eqz v3, :cond_vau_voice_normal

    const-wide/16 v4, 0x4b0

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V
    invoke-static {v2, v3, v4, v5}, Lnet/prototux/aare/host/CarVoice;->access$finish(Lnet/prototux/aare/host/CarVoice;Ljava/lang/String;J)V

    return-void

    :cond_vau_voice_normal
    # invokes: Lnet/prototux/aare/host/CarVoice;->voiceApps()Ljava/util/List;""",
        "CarVoice listener instant command dispatch",
    )
    open(l1_path, "w", encoding="utf-8").write(l1)

    # 3) CarVoice$listener$1$onResults$3.smali: 4s -> 1.5s finish duration
    r3_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice$listener$1$onResults$3.smali")
    r3 = open(r3_path, "r", encoding="utf-8").read()
    r3 = replace_once(
        r3,
        """    const-wide/16 v1, 0xfa0

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        """    const-wide/16 v1, 0x5dc

    # invokes: Lnet/prototux/aare/host/CarVoice;->finish(Ljava/lang/String;J)V""",
        "CarVoice onResults$3 finish 4s -> 1.5s",
    )
    open(r3_path, "w", encoding="utf-8").write(r3)
    print("    * Patched CarVoice for fast endpointing (700/500/300ms) & instant Vietnamese commands")


def patch_waze_bridge(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayMods.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # Delegate startWazeModSpeed / stopWazeModSpeed / wazeModStatus to VauPlayWazeSpeedBridge
    txt = replace_method_body(
        txt,
        ".method public static startWazeModSpeed(Landroid/content/Context;)V",
        """.method public static startWazeModSpeed(Landroid/content/Context;)V
    .registers 1

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayWazeSpeedBridge;->start(Landroid/content/Context;)V

    return-void
.end method""",
        "VauPlayMods.startWazeModSpeed -> VauPlayWazeSpeedBridge.start",
    )

    txt = replace_method_body(
        txt,
        ".method public static stopWazeModSpeed()V",
        """.method public static stopWazeModSpeed()V
    .registers 0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayWazeSpeedBridge;->stop()V

    return-void
.end method""",
        "VauPlayMods.stopWazeModSpeed -> VauPlayWazeSpeedBridge.stop",
    )

    txt = replace_method_body(
        txt,
        ".method public static wazeModStatus(Landroid/content/Context;)Lnet/prototux/aare/car/VietmapSpeed$Status;",
        """.method public static wazeModStatus(Landroid/content/Context;)Lnet/prototux/aare/car/VietmapSpeed$Status;
    .registers 1

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayWazeSpeedBridge;->getStatus(Landroid/content/Context;)Lnet/prototux/aare/car/VietmapSpeed$Status;

    move-result-object p0

    return-object p0
.end method""",
        "VauPlayMods.wazeModStatus -> VauPlayWazeSpeedBridge.getStatus",
    )

    # Ensure onNotificationPosted ALWAYS feeds VauPlayWazeSpeedBridge even before wazeActive flag
    txt = replace_once(
        txt,
        """.method public static onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V
    .registers 6

    .line 937
    const-string v0, " "

    if-eqz p0, :cond_ef""",
        """.method public static onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V
    .registers 6

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayWazeSpeedBridge;->onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V

    .line 937
    const-string v0, " "

    if-eqz p0, :cond_ef""",
        "VauPlayMods.onNotificationPosted -> VauPlayWazeSpeedBridge",
    )

    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Delegated Waze Mod speed/limit engine to VauPlayWazeSpeedBridge")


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

    print("[*] Extracting & disassembling classes4.dex from v1.4.0 (preserving VauPlayFloatingPip)...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    compile_helpers(smali4_dir)
    write_new_maphud_dual_host(smali4_dir)
    patch_dash_map_dual_dial(smali4_dir)
    patch_car_voice(smali4_dir)
    patch_waze_bridge(smali4_dir)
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

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.4.1_VIP.apk...")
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
