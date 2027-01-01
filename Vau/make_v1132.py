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
V111_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.1_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.32_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1132_run")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.17"
OLD_VER_CODE_HEX = "0x2785"
NEW_VER_NAME = "1.1.32"
NEW_VER_CODE = 10132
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

ZOOM_LAYER_SMALI = """.class public final Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;
.super Ljava/lang/Object;
.source "VauPlayVip3ZoomLayer.kt"

# interfaces
.implements Lkotlin/jvm/functions/Function1;


# annotations
.annotation system Ldalvik/annotation/Signature;
    value = {
        "Ljava/lang/Object;",
        "Lkotlin/jvm/functions/Function1<",
        "Landroidx/compose/ui/graphics/GraphicsLayerScope;",
        "Lkotlin/Unit;",
        ">;"
    }
.end annotation


# static fields
.field public static final INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;


# direct methods
.method static constructor <clinit>()V
    .registers 1

    new-instance v0, Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;

    invoke-direct {v0}, Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;-><init>()V

    sput-object v0, Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public bridge synthetic invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 2

    check-cast p1, Landroidx/compose/ui/graphics/GraphicsLayerScope;

    invoke-virtual {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;->invoke(Landroidx/compose/ui/graphics/GraphicsLayerScope;)Lkotlin/Unit;

    move-result-object p0

    return-object p0
.end method

.method public final invoke(Landroidx/compose/ui/graphics/GraphicsLayerScope;)Lkotlin/Unit;
    .registers 4

    invoke-interface {p1}, Landroidx/compose/ui/graphics/GraphicsLayerScope;->getSize-NH-jbRc()J

    move-result-wide v0

    invoke-static {v0, v1}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->updateMapSize(J)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapScale()F

    move-result p0

    invoke-interface {p1, p0}, Landroidx/compose/ui/graphics/GraphicsLayerScope;->setScaleX(F)V

    invoke-interface {p1, p0}, Landroidx/compose/ui/graphics/GraphicsLayerScope;->setScaleY(F)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapPanX()F

    move-result p0

    invoke-interface {p1, p0}, Landroidx/compose/ui/graphics/GraphicsLayerScope;->setTranslationX(F)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getMapPanY()F

    move-result p0

    invoke-interface {p1, p0}, Landroidx/compose/ui/graphics/GraphicsLayerScope;->setTranslationY(F)V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method
"""

PINCH_HANDLER_SMALI = """.class public final Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;
.super Ljava/lang/Object;
.source "VauPlayVip3PinchHandler.kt"

# interfaces
.implements Landroidx/compose/ui/input/pointer/PointerInputEventHandler;


# static fields
.field public static final INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;


# direct methods
.method static constructor <clinit>()V
    .registers 1

    new-instance v0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;

    invoke-direct {v0}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;-><init>()V

    sput-object v0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public final invoke(Landroidx/compose/ui/input/pointer/PointerInputScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroidx/compose/ui/input/pointer/PointerInputScope;",
            "Lkotlin/coroutines/Continuation<",
            "-",
            "Lkotlin/Unit;",
            ">;)",
            "Ljava/lang/Object;"
        }
    .end annotation

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;

    const/4 v0, 0x0

    invoke-direct {p0, v0}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;-><init>(Lkotlin/coroutines/Continuation;)V

    check-cast p0, Lkotlin/jvm/functions/Function2;

    invoke-interface {p1, p0, p2}, Landroidx/compose/ui/input/pointer/PointerInputScope;->awaitPointerEventScope(Lkotlin/jvm/functions/Function2;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p0

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object p1

    if-ne p0, p1, :cond_13

    return-object p0

    :cond_13
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method
"""

PINCH_HANDLER_1_SMALI = """.class final Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;
.super Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;
.source "VauPlayVip3PinchHandler.kt"

# interfaces
.implements Lkotlin/jvm/functions/Function2;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;->invoke(Landroidx/compose/ui/input/pointer/PointerInputScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x18
    name = null
.end annotation

.annotation system Ldalvik/annotation/Signature;
    value = {
        "Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;",
        "Lkotlin/jvm/functions/Function2<",
        "Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;",
        "Lkotlin/coroutines/Continuation<",
        "-",
        "Lkotlin/Unit;",
        ">;",
        "Ljava/lang/Object;",
        ">;"
    }
.end annotation


# instance fields
.field private synthetic L$0:Ljava/lang/Object;

.field label:I


# direct methods
.method constructor <init>(Lkotlin/coroutines/Continuation;)V
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Lkotlin/coroutines/Continuation<",
            "-",
            "Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;",
            ">;)V"
        }
    .end annotation

    const/4 v0, 0x2

    invoke-direct {p0, v0, p1}, Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;-><init>(ILkotlin/coroutines/Continuation;)V

    return-void
.end method


# virtual methods
.method public final create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/Object;",
            "Lkotlin/coroutines/Continuation<",
            "*>;)",
            "Lkotlin/coroutines/Continuation<",
            "Lkotlin/Unit;",
            ">;"
        }
    .end annotation

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;

    invoke-direct {p0, p2}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;-><init>(Lkotlin/coroutines/Continuation;)V

    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->L$0:Ljava/lang/Object;

    check-cast p0, Lkotlin/coroutines/Continuation;

    return-object p0
.end method

.method public final invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;",
            "Lkotlin/coroutines/Continuation<",
            "-",
            "Lkotlin/Unit;",
            ">;)",
            "Ljava/lang/Object;"
        }
    .end annotation

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;

    move-result-object p0

    check-cast p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;

    sget-object p1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-virtual {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    check-cast p1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    check-cast p2, Lkotlin/coroutines/Continuation;

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 11

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object v0

    iget v1, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->label:I

    const/4 v2, 0x1

    if-eqz v1, :cond_18

    if-ne v1, v2, :cond_10

    iget-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->L$0:Ljava/lang/Object;

    check-cast v1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    goto :goto_2c

    :cond_10
    new-instance p0, Ljava/lang/IllegalStateException;

    const-string p1, "call to \'resume\' before \'invoke\' with coroutine"

    invoke-direct {p0, p1}, Ljava/lang/IllegalStateException;-><init>(Ljava/lang/String;)V

    throw p0

    :cond_18
    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    iget-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->L$0:Ljava/lang/Object;

    move-object v1, p1

    check-cast v1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    :goto_1f
    sget-object p1, Landroidx/compose/ui/input/pointer/PointerEventPass;->Initial:Landroidx/compose/ui/input/pointer/PointerEventPass;

    iput-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->L$0:Ljava/lang/Object;

    iput v2, p0, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler$1;->label:I

    invoke-interface {v1, p1, p0}, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;->awaitPointerEvent(Landroidx/compose/ui/input/pointer/PointerEventPass;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p1

    if-ne p1, v0, :cond_2c

    return-object v0

    :cond_2c
    :goto_2c
    check-cast p1, Landroidx/compose/ui/input/pointer/PointerEvent;

    invoke-virtual {p1}, Landroidx/compose/ui/input/pointer/PointerEvent;->getChanges()Ljava/util/List;

    move-result-object p1

    const/4 v3, 0x0

    const/4 v4, 0x0

    invoke-interface {p1}, Ljava/util/List;->size()I

    move-result v5

    const/4 v6, 0x0

    :goto_39
    if-ge v6, v5, :cond_52

    invoke-interface {p1, v6}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v7

    check-cast v7, Landroidx/compose/ui/input/pointer/PointerInputChange;

    invoke-virtual {v7}, Landroidx/compose/ui/input/pointer/PointerInputChange;->getPressed()Z

    move-result v8

    if-eqz v8, :cond_4f

    if-nez v3, :cond_4b

    move-object v3, v7

    goto :goto_4f

    :cond_4b
    if-nez v4, :cond_4f

    move-object v4, v7

    goto :goto_52

    :cond_4f
    :goto_4f
    add-int/lit8 v6, v6, 0x1

    goto :goto_39

    :cond_52
    :goto_52
    if-eqz v3, :cond_6a

    if-eqz v4, :cond_6a

    invoke-virtual {v3}, Landroidx/compose/ui/input/pointer/PointerInputChange;->getPosition-F1C5BW0()J

    move-result-wide v5

    invoke-virtual {v4}, Landroidx/compose/ui/input/pointer/PointerInputChange;->getPosition-F1C5BW0()J

    move-result-wide v7

    invoke-static {v5, v6, v7, v8}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->handlePinch(JJ)V

    invoke-virtual {v3}, Landroidx/compose/ui/input/pointer/PointerInputChange;->consume()V

    invoke-virtual {v4}, Landroidx/compose/ui/input/pointer/PointerInputChange;->consume()V

    goto :goto_1f

    :cond_6a
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->endPinch()V

    goto :goto_1f
.end method
"""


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


def compile_helpers(smali4_dir: str) -> None:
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
        os.path.join(STUBS_SRC, "kotlin", "Pair.java"),
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function1.java"),
        os.path.join(STUBS_SRC, "net", "prototux", "aare", "launch", "AppLauncher.java"),
    ]
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files], "javac stubs")

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAudioGain.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DividerView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DockPillView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapZoomView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVolumeBarView.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac VIP3 helpers")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 helpers")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali helpers")

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith(("VauPlayVip3", "VauPlayYtPip", "VauPlayVolume", "VauPlayWireless", "VauPlayAudioGain")) and f.endswith(".smali"):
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

    # Emit Compose pinch-zoom & graphicsLayer smali bridges
    for fname, body in (
        ("VauPlayVip3ZoomLayer.smali", ZOOM_LAYER_SMALI),
        ("VauPlayVip3PinchHandler.smali", PINCH_HANDLER_SMALI),
        ("VauPlayVip3PinchHandler$1.smali", PINCH_HANDLER_1_SMALI),
    ):
        open(os.path.join(vp_dir, fname), "w", encoding="utf-8").write(body)
        copied += 1

    print(f"    * Injected {copied} VIP3 + 2-finger pinch-zoom smali files (YT PiP removed)")


def restore_v111_aa(smali4_dir: str) -> None:
    v111_dex_dir = os.path.join(WORK_DIR, "dex_v111")
    v111_smali4 = os.path.join(WORK_DIR, "smali4_v111")
    os.makedirs(v111_dex_dir, exist_ok=True)
    os.makedirs(v111_smali4, exist_ok=True)
    with zipfile.ZipFile(V111_APK, "r") as z:
        z.extract("classes4.dex", v111_dex_dir)
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(v111_dex_dir, "classes4.dex"), "-o", v111_smali4], "baksmali v1.1.1")

    aa_files = [
        os.path.join("net", "prototux", "aare", "transport", "wireless", "HeadUnitNetwork.smali"),
        os.path.join("net", "prototux", "aare", "transport", "wireless", "WirelessConnector.smali"),
        os.path.join("net", "prototux", "aare", "aap", "wireless", "WirelessBootstrap.smali"),
    ]
    for rel in aa_files:
        src = os.path.join(v111_smali4, rel)
        dst = os.path.join(smali4_dir, rel)
        assert os.path.exists(src), f"Missing in v1.1.1: {src}"
        shutil.copy2(src, dst)
    print("    * Restored v1.1.1 Android Auto wireless classes (HeadUnitNetwork, WirelessConnector, WirelessBootstrap)")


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

    print("[*] Restoring Android Auto wireless connection stack from VauPlayAuto_v1.1.1_VIP.apk...")
    restore_v111_aa(smali4_dir)

    print("[*] Compiling & injecting VIP 3 helpers (NO YT PiP + 2-finger pinch zoom)...")
    compile_helpers(smali4_dir)

    # Verify CarPreviewActivity stays LANDSCAPE (6)
    cp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "CarPreviewActivity.smali")
    cp_txt = open(cp_path, "r", encoding="utf-8").read()
    assert "const/4 p1, 0x6\n\n    .line 31\n    invoke-virtual {p0, p1}, Lnet/prototux/aare/ui/CarPreviewActivity;->setRequestedOrientation(I)V" in cp_txt
    print("    * Verified CarPreviewActivity.smali: LANDSCAPE (SENSOR_LANDSCAPE=6)")

    # Keep split-screen fix: always register "split-screen" in CarRuntime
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
    print("    * Patched CarRuntime.smali: split-screen always registered")

    # Patch DashVipGarage3Kt.smali
    p3 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    t3 = open(p3, "r", encoding="utf-8").read()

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

    t3 = replace_once(
        t3,
        """    :goto_vp_f1_done
    const/4 v15, 0x0

    move-result-object v2""",
        """    :goto_vp_f1_done
    const/4 v15, 0x0""",
        "VIP3 Frame 1 cleanup move-result",
    )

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

    t3 = replace_once(
        t3,
        """    const/high16 v3, 0x42d20000    # 105.0f

    .line 2281
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDockMusicTextWidthDp()F

    move-result v3

    .line 2281
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "VIP3 adaptive dock music width",
    )

    # Transparent frameless Frame 2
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

    # Collapse Frame 2 header Row height to 0dp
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

    # Bind native "Äá»•i app" lambda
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

    # Transparent inner map Box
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

    # Apply clipToBounds + 2-finger pinch pointerInput + graphicsLayer on Frame 2 map content ($p2)
    # AND overlay [â‡„ Äá»•i app] [â¤¢/â¤¡] (NO YT PiP!)
    t3 = replace_once(
        t3,
        """    invoke-static {v2, v15, v10, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    shr-int/lit8 v3, v44, 0x3

    and-int/lit8 v3, v3, 0x70

    const/16 v50, 0x6

    or-int/lit8 v3, v3, 0x6

    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        """    invoke-static {v2, v15, v10, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v10, 0x0

    invoke-static {v10}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v10

    const/4 v15, 0x0

    invoke-static {v2, v4, v10, v15, v15}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v2

    invoke-static/range {v78 .. v78}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    invoke-static {v4}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v4

    check-cast v4, Landroidx/compose/ui/graphics/Shape;

    invoke-static {v2, v4}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    invoke-static {v2}, Landroidx/compose/ui/draw/ClipKt;->clipToBounds(Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    sget-object v4, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    sget-object v10, Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3PinchHandler;

    check-cast v10, Landroidx/compose/ui/input/pointer/PointerInputEventHandler;

    invoke-static {v2, v4, v10}, Landroidx/compose/ui/input/pointer/SuspendingPointerInputFilterKt;->pointerInput(Landroidx/compose/ui/Modifier;Ljava/lang/Object;Landroidx/compose/ui/input/pointer/PointerInputEventHandler;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVip3ZoomLayer;

    check-cast v4, Lkotlin/jvm/functions/Function1;

    invoke-static {v2, v4}, Landroidx/compose/ui/graphics/GraphicsLayerModifierKt;->graphicsLayer(Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    const/4 v4, 0x0

    invoke-static {v4}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    # Unified top-center "..." menu (Zoom -/+/reset + [⤢ Phóng to] + [⇄ Đổi app])
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->mapZoomFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getTopCenter()Landroidx/compose/ui/Alignment;

    move-result-object v17

    sget-object v18, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;

    check-cast v18, Landroidx/compose/foundation/layout/BoxScope;

    move-object/from16 v19, v16

    move-object/from16 v20, v17

    invoke-interface/range {v18 .. v20}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x43740000    # 244.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x43020000    # 130.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->mapZoomUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        "VIP3 Frame 2 pinch-to-zoom + floating map bar (no YT PiP)",
    )

    # REMOVE dockPill from Column completely so Frame 1 (Car) & Frame 2 (Map) expand FULL height!
    t3 = replace_once(
        t3,
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v17, 0x0

    const/16 v18, 0x1

    const/16 v19, 0x0

    invoke-static/range {v16 .. v19}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x41a00000    # 20.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v5

    const/16 v19, 0x1b6

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V""",
        """    # dockPill moved to floating BottomCenter overlay inside root Box (0dp stolen from Map/Car!)""",
        "VIP3 remove dockPill height from Column",
    )

    # Overlay ONLY floating swipe-only dock handle (260dp x 28dp, dynamic bottom padding: 58dp shown / 0dp hidden)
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
    # Global dockPill is mounted in CarShellKt & SplitScreenKt!

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1060
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 3067
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V""",
        "VIP3 floating swipe-only dock handle (NO YT PiP)",
    )

    open(p3, "w", encoding="utf-8").write(t3)
    t3 = replace_once(
        t3,
        """    move-result-object v2

    .line 2111
    invoke-static/range {v78 .. v78}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    .line 515
    invoke-static {v3}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;

    move-result-object v3

    check-cast v3, Landroidx/compose/ui/graphics/Shape;

    invoke-static {v2, v3}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;

    move-result-object v15

    const-wide/16 v2, 0x0

    .line 516
    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v2

    move-wide/from16 v16, v2

    const/16 v19, 0x2

    const/16 v20, 0x0

    const/16 v18, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2""",
        """    move-result-object v2

    # Outer Frame 2 Box stays unclipped so "..." pill floats outside above map card""",
        "outer frame2 unclip",
    )
    t3 = replace_once(
        t3,
        """    .line 526
    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    const/high16 v3, 0x42580000    # 54.0f""",
        """    .line 526
    invoke-static {v2, v15, v4, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v2

    const/high16 v3, 0x42680000    # 58.0f""",
        "VIP3 dock height 54->58dp",
    )
    t3 = replace_once(
        t3,
        """    :cond_8d
    const/high16 v0, 0x42100000    # 36.0f

    .line 3071
    invoke-static {v0}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    :cond_8d
    const/high16 v0, 0x42200000    # 40.0f

    .line 3071
    invoke-static {v0}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "Vip3DockBtn size 36->40dp",
    )
    t3 = replace_once(
        t3,
        """    const/high16 v4, 0x41a00000    # 20.0f

    .line 3105
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v4, 0x41b00000    # 22.0f

    .line 3105
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "Vip3DockBtn icon 20->22dp",
    )
    open(p3, "w", encoding="utf-8").write(t3)
    print("    * Patched DashVipGarage3Kt.smali: outer dots bar + zoom + 58dp dock + NO YT PiP")


    # Hide DesktopStatusBar (date / wifi / battery bar) in split-screen so tiles fill full frame
    ss_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "SplitScreenKt.smali")
    ss = open(ss_path, "r", encoding="utf-8").read()
    ss = replace_once(
        ss,
        """    .line 401
    invoke-static {v14, v6, v7}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    if-eqz v17, :cond_bd3""",
        """    .line 401
    invoke-static {v14, v6, v7}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    goto :cond_bd3""",
        "SplitScreenKt hide DesktopStatusBar for full-frame split screen",
    )
    open(ss_path, "w", encoding="utf-8").write(ss)
    print("    * Patched SplitScreenKt.smali: hid DesktopStatusBar (date/wifi/battery) for full-frame split screen")


    # 1) CarShellKt: mount global swipe-only dock pill in CarShell root Box (covers ALL dashboards/launcher/apps)
    cs_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarShellKt.smali")
    cs = open(cs_path, "r", encoding="utf-8").read()
    cs = replace_once(
        cs,
        """    invoke-static {v0, v1, v2, v8, v11}, Lnet/prototux/aare/ui/car/CallCardKt;->CallOverlay(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    .line 121""",
        """    invoke-static {v0, v1, v2, v8, v11}, Lnet/prototux/aare/ui/car/CallCardKt;->CallOverlay(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;

    move-result-object v17

    move-object/from16 v18, v14

    move-object/from16 v19, v16

    move-object/from16 v20, v17

    invoke-interface/range {v18 .. v20}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/16 v17, 0x0

    const/16 v18, 0x0

    const/16 v19, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDockHandleBottomPaddingDp()F

    move-result v20

    invoke-static/range {v20 .. v20}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v20

    invoke-static/range {v16 .. v20}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x43820000    # 260.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/high16 v17, 0x41e00000    # 28.0f

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v8

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    # Floating volume & gain bar above dock when speaker icon is tapped
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeBarFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;

    move-result-object v17

    move-object/from16 v18, v14

    move-object/from16 v19, v16

    move-object/from16 v20, v17

    invoke-interface/range {v18 .. v20}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    const/16 v17, 0x0

    const/16 v18, 0x0

    const/16 v19, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getVolumeBarBottomPaddingDp()F

    move-result v20

    invoke-static/range {v20 .. v20}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v20

    invoke-static/range {v16 .. v20}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getVolumeBarWidthDp()F

    move-result v17

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getVolumeBarHeightDp()F

    move-result v17

    invoke-static/range {v17 .. v17}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v17

    invoke-static/range {v16 .. v17}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v16

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isVolumePanelVisible()Z

    move-result v17

    if-eqz v17, :cond_vp_vol_noswallow

    invoke-static/range {v16 .. v16}, Lnet/prototux/aare/ui/car/CarFocusKt;->swallowTaps(Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    :cond_vp_vol_noswallow
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeBarUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v8

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    .line 121""",
        "CarShellKt mount global swipe-only dock pill",
    )
    open(cs_path, "w", encoding="utf-8").write(cs)
    print("    * Patched CarShellKt.smali: global swipe-only dock pill mounted in CarShell")

    # 2) PremiumDashboardsKt: hide CompactCarBottomBar when !isDockVisible()
    pd_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "PremiumDashboardsKt.smali")
    pd = open(pd_path, "r", encoding="utf-8").read()
    pd = replace_once(
        pd,
        """    .line 164
    :cond_64
    invoke-virtual {v9}, Lnet/prototux/aare/ui/car/CarUiState;->getNight()Z""",
        """    .line 164
    :cond_64
    const v0, 0x55aa1124

    invoke-interface {v11, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isDockVisible()Z

    move-result v0

    if-eqz v0, :cond_vp_cb_hide

    invoke-virtual {v9}, Lnet/prototux/aare/ui/car/CarUiState;->getNight()Z""",
        "CompactCarBottomBar startReplaceGroup dock hide",
    )
    pd = replace_once(
        pd,
        """    invoke-static {v12, v0, v11, v1}, Landroidx/compose/runtime/CompositionLocalKt;->CompositionLocalProvider(Landroidx/compose/runtime/ProvidedValue;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z""",
        """    invoke-static {v12, v0, v11, v1}, Landroidx/compose/runtime/CompositionLocalKt;->CompositionLocalProvider(Landroidx/compose/runtime/ProvidedValue;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V

    :cond_vp_cb_hide
    invoke-interface {v11}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z""",
        "CompactCarBottomBar endReplaceGroup dock hide",
    )
    open(pd_path, "w", encoding="utf-8").write(pd)
    # Enlarge Launcher dock (CompactCarBottomBar): bar padding 7->9dp, btns & QuickSplitStrip 42->48dp, icon 22->25dp
    pd = replace_once(
        pd,
        """    const/high16 v4, 0x41800000    # 16.0f

    .line 504
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    const/high16 v8, 0x40e00000    # 7.0f

    invoke-static {v8}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v4, 0x41800000    # 16.0f

    .line 504
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v4

    const/high16 v8, 0x41100000    # 9.0f

    invoke-static {v8}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "CompactCarBottomBar padding 7->9dp",
    )
    pd = replace_once(
        pd,
        """    .line 186
    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v4, Landroidx/compose/ui/Modifier;

    const/high16 v6, 0x42280000    # 42.0f

    .line 567
    invoke-static {v6}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    .line 187
    invoke-static {v4, v6}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/high16 v6, 0x41600000    # 14.0f""",
        """    .line 186
    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v4, Landroidx/compose/ui/Modifier;

    const/high16 v6, 0x42400000    # 48.0f

    .line 567
    invoke-static {v6}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    .line 187
    invoke-static {v4, v6}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/high16 v6, 0x41700000    # 15.0f""",
        "CompactCarBottomBar QuickSplit height 42->48dp",
    )
    pd = replace_once(
        pd,
        """    const/high16 v11, 0x41a00000    # 20.0f

    .line 606
    invoke-static {v11}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v11, 0x41b80000    # 23.0f

    .line 606
    invoke-static {v11}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "CompactCarBottomBar Home icon 20->23dp",
    )
    pd = replace_once(
        pd,
        """    :cond_88
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v3, 0x42280000    # 42.0f

    .line 364
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    .line 227
    invoke-static {v0, v3}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v3, 0x41600000    # 14.0f""",
        """    :cond_88
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v3, 0x42400000    # 48.0f

    .line 364
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3

    .line 227
    invoke-static {v0, v3}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v0

    const/high16 v3, 0x41700000    # 15.0f""",
        "CompactBarBtn size 42->48dp",
    )
    pd = replace_once(
        pd,
        """    const/high16 v3, 0x41b00000    # 22.0f

    .line 398
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v3, 0x41c80000    # 25.0f

    .line 398
    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "CompactBarBtn icon 22->25dp",
    )
    pd = replace_once(
        pd,
        """    const/4 v3, 0x0

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0xc30

    const/4 v7, 0x4

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v0

    const-wide v1, 0xfff59e0bL

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v1

    const/4 v3, 0x0

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0xc30

    const/4 v7, 0x4

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V""",
        """    const/4 v3, 0x1

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0x1b0

    const/4 v7, 0x0

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v0

    const-wide v1, 0xfff59e0bL

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v1

    const/4 v3, 0x1

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0x1b0

    const/4 v7, 0x0

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V""",
        "CompactCarBottomBar greeting icons match 48dp",
    )
    open(pd_path, "w", encoding="utf-8").write(pd)
    print("    * Patched PremiumDashboardsKt.smali: bigger 48dp Launcher dock + isDockVisible()")

    # 3) VIP 1 removed completely (only VIP 3 retained)

    # 4) SplitScreenKt: hide DesktopDock when !isDockVisible() + mount swipe-only dock pill in SplitScreen root Box
    ss_path2 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "SplitScreenKt.smali")
    ss2 = open(ss_path2, "r", encoding="utf-8").read()
    ss2 = replace_once(
        ss2,
        """    invoke-virtual {p0}, Lnet/prototux/aare/ui/car/DockLook;->getEnabled()Z

    move-result p0

    if-eqz p0, :cond_7d""",
        """    invoke-virtual {p0}, Lnet/prototux/aare/ui/car/DockLook;->getEnabled()Z

    move-result p0

    if-eqz p0, :cond_7d

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isDockVisible()Z

    move-result p0

    if-eqz p0, :cond_7d""",
        "SplitScreenKt DesktopDock respects isDockVisible()",
    )
    ss2 = replace_once(
        ss2,
        """    invoke-static {v2, v3, v1, v4}, Lnet/prototux/aare/ui/car/SplitScreenKt;->Greeting(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    .line 333""",
        """    invoke-static {v2, v3, v1, v4}, Lnet/prototux/aare/ui/car/SplitScreenKt;->Greeting(Lnet/prototux/aare/host/CarRuntime;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v3

    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v4, Landroidx/compose/ui/Modifier;

    sget-object v5, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v5}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;

    move-result-object v5

    invoke-interface {v6, v4, v5}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/4 v5, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->getDockHandleBottomPaddingDp()F

    move-result v9

    invoke-static {v9}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v9

    invoke-static {v4, v5, v7, v8, v9}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/high16 v5, 0x43820000    # 260.0f

    invoke-static {v5}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v5

    invoke-static {v4, v5}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/high16 v5, 0x41e00000    # 28.0f

    invoke-static {v5}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v5

    invoke-static {v4, v5}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v4

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v5

    const/16 v7, 0x186

    const/4 v8, 0x0

    move-object v6, v1

    invoke-static/range {v3 .. v8}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    .line 333""",
        "SplitScreenKt mount swipe-only dock pill",
    )
    open(ss_path2, "w", encoding="utf-8").write(ss2)
    print("    * Patched SplitScreenKt.smali: DesktopDock respects isDockVisible() + swipe-only pill")

    # 5) Hide FloatingSpeedBadge ("P 0 km/h") in split-screen / desktop mode (CarShellKt.smali)
    cs_path2 = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarShellKt.smali")
    cs2 = open(cs_path2, "r", encoding="utf-8").read()
    cs2 = replace_once(
        cs2,
        """    .line 132
    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getAlwaysShowSpeed()Z

    move-result v2

    if-eqz v2, :cond_24d""",
        """    .line 132
    goto :cond_24d""",
        "CarShellKt hide FloatingSpeedBadge (P 0 km/h) in split-screen",
    )
    open(cs_path2, "w", encoding="utf-8").write(cs2)
    print("    * Patched CarShellKt.smali: hid P 0 km/h FloatingSpeedBadge in split-screen")

    # 6) Hook CarRuntime.setScreenBack -> VauPlayVip3State.setScreenBack
    cr_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    cr = open(cr_path, "r", encoding="utf-8").read()
    cr = replace_once(
        cr,
        """    .line 950
    iput-object p1, p0, Lnet/prototux/aare/host/CarRuntime;->screenBack:Lkotlin/jvm/functions/Function0;

    return-void""",
        """    .line 950
    iput-object p1, p0, Lnet/prototux/aare/host/CarRuntime;->screenBack:Lkotlin/jvm/functions/Function0;

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->setScreenBack(Lkotlin/jvm/functions/Function0;)V

    return-void""",
        "CarRuntime hook setScreenBack for VIP 3 dock Back button",
    )
    cr = replace_once(
        cr,
        """    if-nez v5, :cond_130

    .line 333
    sget-object v2, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    .line 330
    :cond_130
    invoke-virtual {v6, v2}, Lnet/prototux/aare/ui/car/CarUiState;->setDashboardStyle(Lnet/prototux/aare/ui/car/DashboardStyle;)V""",
        """    invoke-virtual {v6, v2}, Lnet/prototux/aare/ui/car/CarUiState;->setDashboardStyle(Lnet/prototux/aare/ui/car/DashboardStyle;)V""",
        "CarRuntime allow VIP_GARAGE_3 and MAP_HUD",
    )
    open(cr_path, "w", encoding="utf-8").write(cr)
    print("    * Patched CarRuntime.smali: setScreenBack + VIP 3 only (NO YT PiP)")

    # 7) VIP 3 dock: remove Navigation icon from left side & put Back + Speaker on RIGHT side (before Palette)
    dv3_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashVipGarage3Kt.smali")
    dv3 = open(dv3_path, "r", encoding="utf-8").read()
    dv3 = replace_once(
        dv3,
        """    .line 541
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/NavigationKt;->getNavigation(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xff0ea5e9L

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const v2, -0x2d9ab325

    invoke-static {v5, v2, v1}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    const/16 v2, 0x20

    if-eq v11, v2, :cond_2578

    and-int/lit8 v2, v44, 0x40

    if-eqz v2, :cond_2575

    invoke-interface {v5, v12}, Landroidx/compose/runtime/Composer;->changedInstance(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_2578

    :cond_2575
    const/16 v18, 0x0

    goto :goto_257a

    :cond_2578
    const/16 v18, 0x1

    .line 2195
    :goto_257a
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v2

    if-nez v18, :cond_2588

    .line 2196
    sget-object v18, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual/range {v18 .. v18}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v10

    if-ne v2, v10, :cond_2590

    .line 541
    :cond_2588
    new-instance v2, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;

    invoke-direct {v2, v12}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V

    .line 2198
    invoke-interface {v5, v2}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    .line 541
    :cond_2590
    move-object/from16 v19, v2

    check-cast v19, Lkotlin/jvm/functions/Function0;

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    const/16 v21, 0x30

    const/16 v22, 0x4

    const/16 v18, 0x0

    move-object/from16 v20, v5

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V""",
        """    # Removed map Navigation icon from dock""",
        "DashVipGarage3Kt remove Navigation icon from dock",
    )
    dv3 = replace_once(
        dv3,
        """    .line 598
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/PaletteKt;->getPalette(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;""",
        """    sget-object v15, Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;

    invoke-static {v15}, Landroidx/compose/material/icons/automirrored/rounded/ArrowBackKt;->getArrowBack(Landroidx/compose/material/icons/Icons$AutoMirrored$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xff64748bL

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->backAction()Lkotlin/jvm/functions/Function0;

    move-result-object v19

    move-object/from16 v20, v5

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    sget-object v15, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v15}, Landroidx/compose/material/icons/rounded/VolumeUpKt;->getVolumeUp(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xff0ea5e9L

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeToggleAction()Lkotlin/jvm/functions/Function0;

    move-result-object v19

    move-object/from16 v20, v5

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 598
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/PaletteKt;->getPalette(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;""",
        "DashVipGarage3Kt place Back + Speaker on right side before Palette",
    )
    open(dv3_path, "w", encoding="utf-8").write(dv3)
    print("    * Patched DashVipGarage3Kt.smali: removed Nav icon, moved Back + Speaker to right side")

    # 8) Hook StandaloneAppScreenKt (EmbeddedGoogleMap + AppSurface) for Frame 2 Back + Zoom DPI
    sa_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "StandaloneAppScreenKt.smali")
    sa = open(sa_path, "r", encoding="utf-8").read()
    sa = replace_once(
        sa,
        """    move v0, v4

    invoke-virtual/range {p0 .. p0}, Lnet/prototux/aare/host/CarRuntime;->getDensityDpi()I

    move-result v4""",
        """    move v0, v4

    invoke-virtual/range {p0 .. p0}, Lnet/prototux/aare/host/CarRuntime;->getDensityDpi()I

    move-result v4

    move-object/from16 v1, p3

    invoke-static {v1, v3, v4}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->setEmbeddedTarget(Lnet/prototux/aare/launch/AppLauncher;II)V

    invoke-static {v4}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->computeFrame2Dpi(I)I

    move-result v4""",
        "StandaloneAppScreenKt EmbeddedGoogleMap target + zoom DPI",
    )
    open(sa_path, "w", encoding="utf-8").write(sa)

    sa_cb_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "StandaloneAppScreenKt$AppSurface$2$1$1$1.smali")
    sa_cb = open(sa_cb_path, "r", encoding="utf-8").read()
    sa_cb = replace_once(
        sa_cb,
        """    iget-object v10, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$AppSurface$2$1$1$1;->$this_apply:Landroid/view/TextureView;

    iget-object v11, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$AppSurface$2$1$1$1;->$onStarted:Lkotlin/jvm/functions/Function1;""",
        """    iget-object v10, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$AppSurface$2$1$1$1;->$this_apply:Landroid/view/TextureView;

    invoke-static {v3, v9, v10}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->onAppSurfaceAvailable(Lnet/prototux/aare/launch/AppLauncher;ILandroid/view/TextureView;)V

    iget-object v11, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$AppSurface$2$1$1$1;->$onStarted:Lkotlin/jvm/functions/Function1;""",
        "AppSurface$2$1$1$1 register TextureView for Frame 2 DPI resize",
    )
    open(sa_cb_path, "w", encoding="utf-8").write(sa_cb)

    sa_disp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "StandaloneAppScreenKt$EmbeddedGoogleMap$lambda$3$0$$inlined$onDispose$1.smali")
    sa_disp = open(sa_disp_path, "r", encoding="utf-8").read()
    sa_disp = replace_once(
        sa_disp,
        """    iget-object v2, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$lambda$3$0$$inlined$onDispose$1;->$launcher$inlined:Lnet/prototux/aare/launch/AppLauncher;

    iget p0, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$lambda$3$0$$inlined$onDispose$1;->$slot$inlined:I

    invoke-direct {v1, v2, p0}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$1$1$1$1;-><init>(Lnet/prototux/aare/launch/AppLauncher;I)V""",
        """    iget-object v2, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$lambda$3$0$$inlined$onDispose$1;->$launcher$inlined:Lnet/prototux/aare/launch/AppLauncher;

    iget p0, p0, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$lambda$3$0$$inlined$onDispose$1;->$slot$inlined:I

    invoke-static {v2, p0}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->clearEmbeddedTarget(Lnet/prototux/aare/launch/AppLauncher;I)V

    invoke-direct {v1, v2, p0}, Lnet/prototux/aare/ui/car/StandaloneAppScreenKt$EmbeddedGoogleMap$1$1$1$1;-><init>(Lnet/prototux/aare/launch/AppLauncher;I)V""",
        "EmbeddedGoogleMap onDispose clearEmbeddedTarget",
    )
    open(sa_disp_path, "w", encoding="utf-8").write(sa_disp)
    print("    * Patched StandaloneAppScreenKt: Frame 2 Back + live DPI zoom")

    # 9) Force VIP 3 only in CarRuntime$actions$1.setDashboardStyle (YouTube opens normally, NO PiP)
    cra_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$actions$1.smali")
    cra = open(cra_path, "r", encoding="utf-8").read()
    cra = replace_once(
        cra,
        """    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    .line 806""",
        """    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq p1, v0, :cond_keep_dash_style

    sget-object p1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    :cond_keep_dash_style
    .line 806""",
        "CarRuntime$actions$1 allow VIP_GARAGE_3 and MAP_HUD",
    )
    open(cra_path, "w", encoding="utf-8").write(cra)

    # 10) Remove VIP 1 across Settings, Account, CarUiState, DashboardStyle, DashboardStoreScreenKt, CarShellKt, PremiumDashboardsKt, CarRuntime$start$6
    st_path = os.path.join(smali4_dir, "net", "prototux", "aare", "Settings.smali")
    st = open(st_path, "r", encoding="utf-8").read()
    st = replace_once(
        st,
        """    const-string v1, "dashboard_style"

    const-string/jumbo v2, "vip_garage"

    invoke-interface {v0, v1, v2}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    if-nez v0, :cond_e

    return-object v2

    :cond_e
    return-object v0""",
        """    const-string v1, "dashboard_style"

    const-string/jumbo v2, "vip_garage_3"

    invoke-interface {v0, v1, v2}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    if-nez v0, :cond_e

    return-object v2

    :cond_e
    return-object v0""",
        "Settings.getDashboardStyle default vip_garage_3",
    )
    st = replace_once(
        st,
        """    .line 628
    iget-object p0, p0, Lnet/prototux/aare/Settings;->prefs:Landroid/content/SharedPreferences;

    const-string v0, "two_finger_volume"

    const/4 v1, 0x1

    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z

    move-result p0

    return p0""",
        """    const/4 p0, 0x0

    return p0""",
        "Settings.getTwoFingerVolume always false",
    )
    open(st_path, "w", encoding="utf-8").write(st)

    acc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "account", "Account.smali")
    acc = open(acc_path, "r", encoding="utf-8").read()
    acc = replace_once(
        acc,
        """    const-string/jumbo v0, "vip_garage"

    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z

    const-string/jumbo v0, "vip_garage_3"
""",
        """    const-string/jumbo v0, "vip_garage_3"

    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z

    const-string v0, "map_hud"
""",
        "Account keep vip_garage_3 and map_hud",
    )
    open(acc_path, "w", encoding="utf-8").write(acc)

    cui_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarUiState.smali")
    cui = open(cui_path, "r", encoding="utf-8").read()
    cui = replace_once(
        cui,
        """    .line 141
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;""",
        """    .line 141
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;""",
        "CarUiState default VIP_GARAGE_3",
    )
    open(cui_path, "w", encoding="utf-8").write(cui)

    dsc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardStyle$Companion.smali")
    dsc = open(dsc_path, "r", encoding="utf-8").read()
    dsc = replace_once(
        dsc,
        """    const-string/jumbo v0, "vip_garage_3"

    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_c

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0

    :cond_c
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0""",
        """    const-string v0, "map_hud"

    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_c

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0

    :cond_c
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0""",
        "DashboardStyle$Companion.byId map_hud or VIP_GARAGE_3",
    )
    open(dsc_path, "w", encoding="utf-8").write(dsc)

    ds_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardStyle.smali")
    ds = open(ds_path, "r", encoding="utf-8").read()
    ds = replace_once(
        ds,
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x0

    aput-object v1, v0, v2

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x1

    aput-object v1, v0, v2""",
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x0

    aput-object v1, v0, v2

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x1

    aput-object v1, v0, v2""",
        "DashboardStyle carStyles VIP_GARAGE_3 and MAP_HUD",
    )
    open(ds_path, "w", encoding="utf-8").write(ds)

    dss_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "DashboardStoreScreenKt.smali")
    dss = open(dss_path, "r", encoding="utf-8").read()
    dss = replace_once(
        dss,
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;

    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;

    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v1}, Landroidx/compose/material/icons/rounded/StarKt;->getStar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v5

    const-wide v1, 0xfff5c451L

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v6

    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage:I

    const/4 v9, 0x1

    const/4 v10, 0x0

    const-string/jumbo v11, "\\u2605 VIP 1"

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x0

    aput-object v3, v0, v1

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

    const-string/jumbo v11, "\\u2605 VIP 3"

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x1

    aput-object v3, v0, v1""",
        """    const/4 v0, 0x2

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

    const-string/jumbo v11, "\\u2605 VIP 3"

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

    aput-object v3, v0, v1""",
        "DashboardStoreScreenKt DASHBOARD_CATALOG VIP 3 + MAP_HUD",
    )
    dss = replace_once(
        dss,
        """    .line 778
    sget v2, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage:I""",
        """    .line 778
    sget v2, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage_3:I""",
        "DashboardStoreScreenKt preview fallback VIP 3",
    )
    open(dss_path, "w", encoding="utf-8").write(dss)

    cs3_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarShellKt.smali")
    cs3 = open(cs3_path, "r", encoding="utf-8").read()
    cs3 = replace_once(
        cs3,
        """    .line 176
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->CLASSIC:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne p0, v0, :cond_9c

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    goto :goto_a0

    :cond_9c
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    :goto_a0""",
        """    .line 176
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq p0, v0, :cond_cs_keep_1

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    :cond_cs_keep_1""",
        "CarShellKt branch 1 allow MAP_HUD or VIP_GARAGE_3",
    )
    cs3 = replace_once(
        cs3,
        """    .line 186
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->CLASSIC:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne p0, v0, :cond_14a

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    goto :goto_14e

    :cond_14a
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    :goto_14e""",
        """    .line 186
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object p0

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq p0, v0, :cond_cs_keep_2

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    :cond_cs_keep_2""",
        "CarShellKt branch 2 allow MAP_HUD or VIP_GARAGE_3",
    )
    open(cs3_path, "w", encoding="utf-8").write(cs3)

    pd3 = open(pd_path, "r", encoding="utf-8").read()
    pd3 = replace_once(
        pd3,
        """    .line 121
    :goto_14a
    sget-object v7, Lnet/prototux/aare/ui/car/DashboardStyle;->CLASSIC:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne v1, v7, :cond_151

    sget-object v7, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    goto :goto_152

    :cond_151
    move-object v7, v1

    :goto_152""",
        """    .line 121
    :goto_14a
    sget-object v7, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-eq v1, v7, :cond_pd_keep_map

    sget-object v7, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    :cond_pd_keep_map""",
        "PremiumDashboardsKt allow MAP_HUD or VIP_GARAGE_3",
    )
    pd3 = replace_once(
        pd3,
        """    :pswitch_149
    const p0, 0x38dd66a6""",
        """    :pswitch_149
    goto :pswitch_120

    const p0, 0x38dd66a6""",
        "PremiumDashboardsKt redirect VIP_GARAGE_2 -> DashVipGarage3",
    )
    pd3 = replace_once(
        pd3,
        """    :pswitch_16e
    const p0, 0x38dd5725""",
        """    :pswitch_16e
    goto :pswitch_120

    const p0, 0x38dd5725""",
        "PremiumDashboardsKt redirect VIP_GARAGE -> DashVipGarage3",
    )
    open(pd_path, "w", encoding="utf-8").write(pd3)

    cr6_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$start$6.smali")
    cr6 = open(cr6_path, "r", encoding="utf-8").read()
    cr6 = cr6.replace(
        "sget-object p2, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;",
        "sget-object p2, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;",
    )
    open(cr6_path, "w", encoding="utf-8").write(cr6)

    # 11) Disable two-finger volume gesture & remove from DisplayPage UI
    ss3 = open(ss_path2, "r", encoding="utf-8").read()
    ss3 = replace_once(
        ss3,
        """    .line 442
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    new-instance v1, Lnet/prototux/aare/ui/car/SplitScreenKt$twoFingerVolume$1;""",
        """    .line 442
    if-eqz p0, :cond_ret_p0

    return-object p0

    :cond_ret_p0
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    new-instance v1, Lnet/prototux/aare/ui/car/SplitScreenKt$twoFingerVolume$1;""",
        "SplitScreenKt.twoFingerVolume no-op",
    )
    open(ss_path2, "w", encoding="utf-8").write(ss3)

    pp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "PhonePagesKt.smali")
    pp = open(pp_path, "r", encoding="utf-8").read()
    pp = replace_once(
        pp,
        """    .line 822
    sget v1, Lnet/prototux/aare/R$string;->display_two_finger:I

    invoke-static {v1, v12, v13}, Landroidx/compose/ui/res/StringResources_androidKt;->stringResource(ILandroidx/compose/runtime/Composer;I)Ljava/lang/String;

    move-result-object v1

    new-instance v2, Lnet/prototux/aare/ui/PhonePagesKt$$ExternalSyntheticLambda56;

    move-object/from16 v3, v34

    invoke-direct {v2, v0, v3}, Lnet/prototux/aare/ui/PhonePagesKt$$ExternalSyntheticLambda56;-><init>(Lnet/prototux/aare/Settings;Landroidx/compose/runtime/MutableState;)V

    const v3, 0x36e00e0b

    invoke-static {v3, v14, v2, v12, v9}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;

    move-result-object v2

    check-cast v2, Lkotlin/jvm/functions/Function2;

    invoke-static {v1, v2, v12, v6}, Lnet/prototux/aare/ui/MainActivityKt;->Section(Ljava/lang/String;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V""",
        """    # Removed display_two_finger volume gesture setting section""",
        "PhonePagesKt remove display_two_finger Section",
    )
    open(pp_path, "w", encoding="utf-8").write(pp)
    print("    * Removed VIP 1, YT PiP, and two-finger volume gesture; enforced VIP 3 only")
    # Split-Screen DesktopDockKt: make GREETING & ARRIVAL match exact DockBox-7OSHBMY size of sibling icons
    dd_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DesktopDockKt.smali")
    dd = open(dd_path, "r", encoding="utf-8").read()
    dd = replace_once(
        dd,
        """    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v0}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xff14b8a6L

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    move-object/from16 v15, v14

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {v10 .. v17}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xfff59e0bL

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {v10 .. v17}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    move-object/from16 v14, v15""",
        """    move-object v6, v14

    invoke-virtual {v7}, Lnet/prototux/aare/ui/car/DockLook;->getButton-D9Ej5fM()F

    move-result v1

    sget-object v3, Landroidx/compose/ui/graphics/Color;->Companion:Landroidx/compose/ui/graphics/Color$Companion;

    invoke-virtual {v3}, Landroidx/compose/ui/graphics/Color$Companion;->getWhite-0d7_KjU()J

    move-result-wide v12

    # --- GREETING (DockBox exact size match) ---
    const-wide v3, 0xff14b8a6L

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v3

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/Color;->box-impl(J)Landroidx/compose/ui/graphics/Color;

    move-result-object v2

    sget-object v3, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v3}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v21

    new-instance v15, Lnet/prototux/aare/ui/car/DesktopDockKt$$ExternalSyntheticLambda21;

    sget-object v16, Lnet/prototux/aare/car/Desktop$Key;->HOME:Lnet/prototux/aare/car/Desktop$Key;

    move/from16 v17, v1

    move-object/from16 v18, v2

    move-wide/from16 v19, v12

    invoke-direct/range {v15 .. v21}, Lnet/prototux/aare/ui/car/DesktopDockKt$$ExternalSyntheticLambda21;-><init>(Lnet/prototux/aare/car/Desktop$Key;FLandroidx/compose/ui/graphics/Color;JLandroidx/compose/ui/graphics/vector/ImageVector;)V

    const v3, 0x55aa1141

    const/4 v4, 0x1

    const/16 v5, 0x36

    invoke-static {v3, v4, v15, v6, v5}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;

    move-result-object v19

    check-cast v19, Lkotlin/jvm/functions/Function2;

    invoke-virtual {v7}, Lnet/prototux/aare/ui/car/DockLook;->getWithLabels()Z

    move-result v3

    if-eqz v3, :cond_vp_nolbl_g

    const-string v16, "L\u00ean xe"

    goto :goto_vp_lbl_g

    :cond_vp_nolbl_g
    const/16 v16, 0x0

    :goto_vp_lbl_g
    move v10, v1

    const/4 v11, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/4 v15, 0x0

    move-object/from16 v17, v2

    const/16 v18, 0x0

    move-object/from16 v20, v6

    const/16 v21, 0x0

    const/16 v22, 0x0

    invoke-static/range {v10 .. v22}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockBox-7OSHBMY(FZJLkotlin/jvm/functions/Function0;ZLjava/lang/String;Landroidx/compose/ui/graphics/Color;ZLkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;II)V

    # --- ARRIVAL (DockBox exact size match) ---
    const-wide v3, 0xfff59e0bL

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v3

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/Color;->box-impl(J)Landroidx/compose/ui/graphics/Color;

    move-result-object v2

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v21

    new-instance v15, Lnet/prototux/aare/ui/car/DesktopDockKt$$ExternalSyntheticLambda21;

    sget-object v16, Lnet/prototux/aare/car/Desktop$Key;->HOME:Lnet/prototux/aare/car/Desktop$Key;

    move/from16 v17, v1

    move-object/from16 v18, v2

    move-wide/from16 v19, v12

    invoke-direct/range {v15 .. v21}, Lnet/prototux/aare/ui/car/DesktopDockKt$$ExternalSyntheticLambda21;-><init>(Lnet/prototux/aare/car/Desktop$Key;FLandroidx/compose/ui/graphics/Color;JLandroidx/compose/ui/graphics/vector/ImageVector;)V

    const v3, 0x55aa1142

    const/4 v4, 0x1

    const/16 v5, 0x36

    invoke-static {v3, v4, v15, v6, v5}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;

    move-result-object v19

    check-cast v19, Lkotlin/jvm/functions/Function2;

    invoke-virtual {v7}, Lnet/prototux/aare/ui/car/DockLook;->getWithLabels()Z

    move-result v3

    if-eqz v3, :cond_vp_nolbl_a

    const-string v16, "Xu\u1ed1ng xe"

    goto :goto_vp_lbl_a

    :cond_vp_nolbl_a
    const/16 v16, 0x0

    :goto_vp_lbl_a
    move v10, v1

    const/4 v11, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/4 v15, 0x0

    move-object/from16 v17, v2

    const/16 v18, 0x0

    move-object/from16 v20, v6

    const/16 v21, 0x0

    const/16 v22, 0x0

    invoke-static/range {v10 .. v22}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockBox-7OSHBMY(FZJLkotlin/jvm/functions/Function0;ZLjava/lang/String;Landroidx/compose/ui/graphics/Color;ZLkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;II)V

    move-object v14, v6""",
        "DesktopDockKt use full DockBox-7OSHBMY size for GREETING/ARRIVAL",
    )
    open(dd_path, "w", encoding="utf-8").write(dd)
    print("    * Patched DesktopDockKt.smali: Split-screen Greeting/Arrival match regular dock icon size")


    # MAP_HUD (Bản đồ): replace duplicate Tune button on bottom-right dock with Apps (openLauncher) so user can open Launcher/YouTube directly
    dm_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dm = open(dm_path, "r", encoding="utf-8").read()
    dm = replace_once(
        dm,
        "    invoke-static {v0}, Landroidx/compose/material/icons/rounded/TuneKt;->getTune(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;",
        "    invoke-static {v0}, Landroidx/compose/material/icons/rounded/AppsKt;->getApps(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;",
        "DashMapDualDialKt Tune -> Apps icon",
    )
    dm = replace_once(
        dm,
        """    new-instance v0, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;

    invoke-direct {v0, v3}, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;-><init>(Landroidx/compose/runtime/MutableState;)V""",
        """    new-instance v0, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;

    invoke-direct {v0, v1}, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V""",
        "DashMapDualDialKt pass CarActions to Lambda20",
    )
    open(dm_path, "w", encoding="utf-8").write(dm)

    dm_l20_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt$$ExternalSyntheticLambda20.smali")
    dm_l20 = """.class public final synthetic Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;
.super Ljava/lang/Object;
.source "D8$$SyntheticClass"

# interfaces
.implements Lkotlin/jvm/functions/Function0;


# instance fields
.field public final synthetic f$0:Lnet/prototux/aare/ui/car/CarActions;


# direct methods
.method public synthetic constructor <init>(Lnet/prototux/aare/ui/car/CarActions;)V
    .registers 2

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;->f$0:Lnet/prototux/aare/ui/car/CarActions;

    return-void
.end method


# virtual methods
.method public final invoke()Ljava/lang/Object;
    .registers 1

    iget-object p0, p0, Lnet/prototux/aare/ui/car/DashMapDualDialKt$$ExternalSyntheticLambda20;->f$0:Lnet/prototux/aare/ui/car/CarActions;

    invoke-interface {p0}, Lnet/prototux/aare/ui/car/CarActions;->openLauncher()V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method
"""
    open(dm_l20_path, "w", encoding="utf-8").write(dm_l20)
    print("    * Patched DashMapDualDialKt: Apps button opens Launcher (for YouTube/apps)")

    # MAP_HUD (DashMapDualDialKt):
    # 1) Gate bottom dock Row with VauPlayVip3State.isDockVisible() so swipe-down/up hides/shows dock on MAP_HUD too
    # 2) Add Call, Mic (Assistant), Greeting (Len xe), Arrival (Xuong xe) buttons to bottom-right dock & size PodActionTile 38dp -> 32dp
    dm_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dm = open(dm_path, "r", encoding="utf-8").read()
    dm = replace_once(
        dm,
        """    .line 251
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        """    .line 251
    const v0, 0x5278e123

    invoke-interface {v15, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isDockVisible()Z

    move-result v0

    if-eqz v0, :cond_dm_hide_dock

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        "DashMapDualDialKt gate bottom dock with isDockVisible()",
    )
    dm = replace_once(
        dm,
        """    .line 768
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 107""",
        """    .line 768
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    :cond_dm_hide_dock
    invoke-interface {v15}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    move-object/from16 v3, v48

    const-string v4, "C259@12911L40:DashMapDualDial.kt#kgdz4p"

    .line 107""",
        "DashMapDualDialKt dock hide target label",
    )
    dm = replace_once(
        dm,
        """    .line 372
    invoke-static {v15, v2, v3}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;""",
        """    .line 372
    invoke-static {v15, v2, v3}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerStart(Landroidx/compose/runtime/Composer;ILjava/lang/String;)V

    # Call (Nghe goi)
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/CallKt;->getCall(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x3822c55eL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xff4ade80L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    new-instance v13, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda20;

    move-object/from16 v2, p0

    invoke-direct {v13, v2, v1}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda20;-><init>(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;)V

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

    # Mic (Tro ly giong noi)
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/MicKt;->getMic(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x38a855f7L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xffc084fcL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    new-instance v13, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;

    invoke-direct {v13, v1}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

    # Greeting (Chao len xe)
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x3814b8a6L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xff2dd4bfL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    sget-object v13, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

    # Arrival (Chao xuong xe)
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x38f59e0bL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xfffbbf24L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    sget-object v13, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;""",
        "DashMapDualDialKt add Call/Mic/Greeting/Arrival PodActionTiles",
    )
    dm = replace_once(
        dm,
        """    .line 679
    :cond_79
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v4, 0x42180000    # 38.0f""",
        """    .line 679
    :cond_79
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v4, 0x42000000    # 32.0f""",
        "DashMapDualDialKt PodActionTile size 38dp -> 32dp",
    )
    open(dm_path, "w", encoding="utf-8").write(dm)
    print("    * Patched DashMapDualDialKt: swipe dock hide + Call/Mic/Greeting/Arrival buttons")

    # Voice Assistant: add "tim nhac ...", "tim bai hat ...", "tim bai ...", "youtube morphe" / "morphe"
    vp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "voice", "VoiceCommandParser.smali")
    vp = open(vp_path, "r", encoding="utf-8").read()
    vp = replace_once(
        vp,
        """    .line 48
    new-array v1, v4, [Ljava/lang/String;""",
        """    .line 48
    const/16 v2, 0x11

    new-array v1, v2, [Ljava/lang/String;""",
        "VoiceCommandParser musicPrefixes array size 14 -> 17",
    )
    vp = replace_once(
        vp,
        """    const-string v2, "phat "

    aput-object v2, v1, v3""",
        """    const-string v2, "phat "

    aput-object v2, v1, v3

    const/16 v2, 0xe

    const-string v18, "tim nhac "

    aput-object v18, v1, v2

    const/16 v2, 0xf

    const-string v18, "tim bai hat "

    aput-object v18, v1, v2

    const/16 v2, 0x10

    const-string v18, "tim bai "

    aput-object v18, v1, v2""",
        "VoiceCommandParser add tim nhac/bai hat/bai",
    )
    vp = replace_once(
        vp,
        """    .line 92
    new-array v0, v0, [Lkotlin/Pair;""",
        """    .line 92
    const/16 v1, 0x12

    new-array v0, v1, [Lkotlin/Pair;""",
        "VoiceCommandParser aliases array size 16 -> 18",
    )
    vp = replace_once(
        vp,
        """    const-string v1, "spotify"

    const-string v2, "com.spotify.music"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    aput-object v1, v0, v18""",
        """    const-string v1, "spotify"

    const-string v2, "com.spotify.music"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    aput-object v1, v0, v18

    const-string/jumbo v1, "youtubemorphe"

    const-string v2, "app.morphe.android.youtube"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0x10

    aput-object v1, v0, v2

    const-string v1, "morphe"

    const-string v2, "app.morphe.android.youtube"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0x11

    aput-object v1, v0, v2""",
        "VoiceCommandParser add youtubemorphe/morphe aliases",
    )
    open(vp_path, "w", encoding="utf-8").write(vp)

    # CarRuntime$actions$1.isYoutubePackage: support app.morphe.android.youtube (and any morphe youtube package)
    cra_yt = open(cra_path, "r", encoding="utf-8").read()
    cra_yt = replace_once(
        cra_yt,
        """    const-string p0, "app.rvx.android.youtube"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_24""",
        """    const-string p0, "app.rvx.android.youtube"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_24

    const-string p0, "app.morphe.android.youtube"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_24

    const-string p0, "morphe"

    const/4 v0, 0x1

    invoke-static {p1, p0, v0}, Lkotlin/text/StringsKt;->contains(Ljava/lang/CharSequence;Ljava/lang/CharSequence;Z)Z

    move-result p0

    if-nez p0, :cond_24""",
        "CarRuntime$actions$1.isYoutubePackage support YouTube Morphe",
    )
    open(cra_path, "w", encoding="utf-8").write(cra_yt)

    # CarVoice.carEntry: if exact package not found and pkg contains "morphe", match any installed CarAppEntry containing "morphe" in pkg/label
    cv_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(cv_path, "r", encoding="utf-8").read()
    cv = replace_once(
        cv,
        """    .line 397
    iget-object p0, p0, Lnet/prototux/aare/host/CarVoice;->rt:Lnet/prototux/aare/host/CarRuntime;""",
        """    .line 397
    move-object/from16 v4, p0

    iget-object p0, p0, Lnet/prototux/aare/host/CarVoice;->rt:Lnet/prototux/aare/host/CarRuntime;""",
        "CarVoice.carEntry save this in v4",
    )
    cv = replace_once(
        cv,
        """    :goto_96
    check-cast p0, Lnet/prototux/aare/ui/car/CarAppEntry;

    return-object p0""",
        """    :goto_96
    check-cast p0, Lnet/prototux/aare/ui/car/CarAppEntry;

    if-nez p0, :cond_ret_ce

    const-string v0, "morphe"

    const/4 v1, 0x1

    invoke-static {p1, v0, v1}, Lkotlin/text/StringsKt;->contains(Ljava/lang/CharSequence;Ljava/lang/CharSequence;Z)Z

    move-result v0

    if-eqz v0, :cond_ret_ce

    iget-object v0, v4, Lnet/prototux/aare/host/CarVoice;->rt:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getApps()Landroidx/compose/runtime/snapshots/SnapshotStateList;

    move-result-object v0

    invoke-interface {v0}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_morphe_loop
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_ret_ce

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Lnet/prototux/aare/ui/car/CarAppEntry;

    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object v2

    const-string v3, "morphe"

    const/4 v5, 0x1

    invoke-static {v2, v3, v5}, Lkotlin/text/StringsKt;->contains(Ljava/lang/CharSequence;Ljava/lang/CharSequence;Z)Z

    move-result v2

    if-nez v2, :cond_morphe_hit

    invoke-virtual {v1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getLabel()Ljava/lang/String;

    move-result-object v2

    invoke-static {v2, v3, v5}, Lkotlin/text/StringsKt;->contains(Ljava/lang/CharSequence;Ljava/lang/CharSequence;Z)Z

    move-result v2

    if-eqz v2, :cond_morphe_loop

    :cond_morphe_hit
    move-object p0, v1

    :cond_ret_ce
    return-object p0""",
        "CarVoice.carEntry morphe fallback",
    )
    open(cv_path, "w", encoding="utf-8").write(cv)
    print("    * Patched VoiceCommandParser, CarVoice, CarRuntime$actions$1 for tim nhac & YouTube Morphe")

    # Sync version constants to 1.1.28 (0x278f)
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

    print("[*] Updating AndroidManifest.xml (version 1.1.32, clean of YT PiP permissions/queries)...")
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
    assert 'screenOrientation="portrait"' not in mf
    assert 'supportsPictureInPicture' not in mf

    rebuilt_meta = os.path.join(WORK_DIR, "meta_rebuilt.apk")
    run_step([APKTOOL_CMD, "b", manifest_dir, "-o", rebuilt_meta], "apktool b")
    with zipfile.ZipFile(rebuilt_meta, "r") as z:
        new_manifest_bin = z.read("AndroidManifest.xml")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.32_VIP.apk...")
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



