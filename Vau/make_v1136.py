import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.35_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.36_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1136_run")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.35"
OLD_VER_CODE_HEX = hex(10135)
NEW_VER_NAME = "1.1.36"
NEW_VER_CODE = 10136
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

# Consumes ALL PointerInputChanges (down, move, up, cancel) on PointerEventPass.Final
# on the volume bar AndroidView so touches on SeekBar/buttons never leak to the app underneath.
VOL_BAR_FINAL_SMALI = """.class public final Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;
.super Ljava/lang/Object;
.source "VauPlayVolumeBarFinalBlocker.kt"

# interfaces
.implements Landroidx/compose/ui/input/pointer/PointerInputEventHandler;


# static fields
.field public static final INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;


# direct methods
.method static constructor <clinit>()V
    .registers 1

    new-instance v0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;

    invoke-direct {v0}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;-><init>()V

    sput-object v0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;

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

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;

    const/4 v0, 0x0

    invoke-direct {p0, v0}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;-><init>(Lkotlin/coroutines/Continuation;)V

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

VOL_BAR_FINAL_1_SMALI = """.class final Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;
.super Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;
.source "VauPlayVolumeBarFinalBlocker.kt"

# interfaces
.implements Lkotlin/jvm/functions/Function2;


# instance fields
.field private synthetic L$0:Ljava/lang/Object;

.field label:I


# direct methods
.method constructor <init>(Lkotlin/coroutines/Continuation;)V
    .registers 3

    const/4 v0, 0x2

    invoke-direct {p0, v0, p1}, Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;-><init>(ILkotlin/coroutines/Continuation;)V

    return-void
.end method


# virtual methods
.method public final create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;
    .registers 3

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;

    invoke-direct {p0, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;-><init>(Lkotlin/coroutines/Continuation;)V

    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->L$0:Ljava/lang/Object;

    check-cast p0, Lkotlin/coroutines/Continuation;

    return-object p0
.end method

.method public final invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
    .registers 3

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;

    move-result-object p0

    check-cast p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;

    sget-object p1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-virtual {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    check-cast p1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    check-cast p2, Lkotlin/coroutines/Continuation;

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 8

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object v0

    iget v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->label:I

    const/4 v2, 0x1

    if-eqz v1, :cond_18

    if-ne v1, v2, :cond_10

    iget-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->L$0:Ljava/lang/Object;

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

    iget-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->L$0:Ljava/lang/Object;

    move-object v1, p1

    check-cast v1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    :goto_1f
    sget-object p1, Landroidx/compose/ui/input/pointer/PointerEventPass;->Final:Landroidx/compose/ui/input/pointer/PointerEventPass;

    iput-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->L$0:Ljava/lang/Object;

    iput v2, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker$1;->label:I

    invoke-interface {v1, p1, p0}, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;->awaitPointerEvent(Landroidx/compose/ui/input/pointer/PointerEventPass;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p1

    if-ne p1, v0, :cond_2c

    return-object v0

    :cond_2c
    :goto_2c
    check-cast p1, Landroidx/compose/ui/input/pointer/PointerEvent;

    invoke-virtual {p1}, Landroidx/compose/ui/input/pointer/PointerEvent;->getChanges()Ljava/util/List;

    move-result-object p1

    invoke-interface {p1}, Ljava/util/List;->size()I

    move-result v3

    const/4 v4, 0x0

    :goto_37
    if-ge v4, v3, :cond_45

    invoke-interface {p1, v4}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v5

    check-cast v5, Landroidx/compose/ui/input/pointer/PointerInputChange;

    invoke-virtual {v5}, Landroidx/compose/ui/input/pointer/PointerInputChange;->consume()V

    add-int/lit8 v4, v4, 0x1

    goto :goto_37

    :cond_45
    goto :goto_1f
.end method
"""

# Fullscreen transparent scrim placed BEHIND the volume bar and ABOVE ContentArea:
# consumes ALL pointer events on PointerEventPass.Initial and closes the panel on outside tap release.
VOL_SCRIM_SMALI = """.class public final Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;
.super Ljava/lang/Object;
.source "VauPlayVolumeScrimBlocker.kt"

# interfaces
.implements Landroidx/compose/ui/input/pointer/PointerInputEventHandler;


# static fields
.field public static final INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;


# direct methods
.method static constructor <clinit>()V
    .registers 1

    new-instance v0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;

    invoke-direct {v0}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;-><init>()V

    sput-object v0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;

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

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;

    const/4 v0, 0x0

    invoke-direct {p0, v0}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;-><init>(Lkotlin/coroutines/Continuation;)V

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

VOL_SCRIM_1_SMALI = """.class final Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;
.super Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;
.source "VauPlayVolumeScrimBlocker.kt"

# interfaces
.implements Lkotlin/jvm/functions/Function2;


# instance fields
.field private synthetic L$0:Ljava/lang/Object;

.field Z$0:Z

.field label:I


# direct methods
.method constructor <init>(Lkotlin/coroutines/Continuation;)V
    .registers 3

    const/4 v0, 0x2

    invoke-direct {p0, v0, p1}, Lkotlin/coroutines/jvm/internal/RestrictedSuspendLambda;-><init>(ILkotlin/coroutines/Continuation;)V

    return-void
.end method


# virtual methods
.method public final create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;
    .registers 3

    new-instance p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;

    invoke-direct {p0, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;-><init>(Lkotlin/coroutines/Continuation;)V

    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->L$0:Ljava/lang/Object;

    check-cast p0, Lkotlin/coroutines/Continuation;

    return-object p0
.end method

.method public final invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
    .registers 3

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;

    move-result-object p0

    check-cast p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;

    sget-object p1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-virtual {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    check-cast p1, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    check-cast p2, Lkotlin/coroutines/Continuation;

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->invoke(Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 14

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object v0

    iget v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->label:I

    const/4 v2, 0x1

    if-eqz v1, :cond_1a

    if-ne v1, v2, :cond_12

    iget-boolean v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->Z$0:Z

    iget-object v3, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->L$0:Ljava/lang/Object;

    check-cast v3, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    goto :goto_31

    :cond_12
    new-instance p0, Ljava/lang/IllegalStateException;

    const-string p1, "call to \'resume\' before \'invoke\' with coroutine"

    invoke-direct {p0, p1}, Ljava/lang/IllegalStateException;-><init>(Ljava/lang/String;)V

    throw p0

    :cond_1a
    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    iget-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->L$0:Ljava/lang/Object;

    move-object v3, p1

    check-cast v3, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;

    const/4 v1, 0x0

    :goto_23
    sget-object p1, Landroidx/compose/ui/input/pointer/PointerEventPass;->Initial:Landroidx/compose/ui/input/pointer/PointerEventPass;

    iput-object v3, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->L$0:Ljava/lang/Object;

    iput-boolean v1, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->Z$0:Z

    iput v2, p0, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker$1;->label:I

    invoke-interface {v3, p1, p0}, Landroidx/compose/ui/input/pointer/AwaitPointerEventScope;->awaitPointerEvent(Landroidx/compose/ui/input/pointer/PointerEventPass;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p1

    if-ne p1, v0, :cond_31

    return-object v0

    :cond_31
    :goto_31
    check-cast p1, Landroidx/compose/ui/input/pointer/PointerEvent;

    invoke-virtual {p1}, Landroidx/compose/ui/input/pointer/PointerEvent;->getChanges()Ljava/util/List;

    move-result-object p1

    invoke-interface {p1}, Ljava/util/List;->size()I

    move-result v4

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v9, 0x0

    :goto_3d
    if-ge v5, v4, :cond_5e

    invoke-interface {p1, v5}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v7

    check-cast v7, Landroidx/compose/ui/input/pointer/PointerInputChange;

    invoke-virtual {v7}, Landroidx/compose/ui/input/pointer/PointerInputChange;->getPressed()Z

    move-result v8

    if-eqz v8, :cond_59

    const/4 v6, 0x1

    invoke-virtual {v7}, Landroidx/compose/ui/input/pointer/PointerInputChange;->getPosition-F1C5BW0()J

    move-result-wide v10

    invoke-static {v10, v11}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isPointInVolumeBar(J)Z

    move-result v8

    if-eqz v8, :cond_58

    const/4 v9, 0x1

    goto :goto_59

    :cond_58
    invoke-virtual {v7}, Landroidx/compose/ui/input/pointer/PointerInputChange;->consume()V

    :cond_59
    :goto_59
    add-int/lit8 v5, v5, 0x1

    goto :goto_3d

    :cond_5e
    if-eqz v6, :cond_66

    if-nez v9, :cond_64

    const/4 v1, 0x1

    goto :goto_23

    :cond_64
    const/4 v1, 0x0

    goto :goto_23

    :cond_66
    if-eqz v1, :cond_6c

    const/4 v1, 0x0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->closeVolumePanel()V

    :cond_6c
    goto :goto_23
.end method
"""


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
        raise AssertionError(f"Expected 1 occurrence for {label}, found {cnt}")
    return text.replace(old, new, 1)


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
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac helpers")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 helpers")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali helpers")

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith(("VauPlayVip3", "VauPlayVolume", "VauPlayAudioGain")) and f.endswith(".smali"):
            # Preserve hand-crafted Compose bridges unless overwritten below
            if f in ("VauPlayVip3ZoomLayer.smali", "VauPlayVip3PinchHandler.smali", "VauPlayVip3PinchHandler$1.smali"):
                continue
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

    for fname, body in (
        ("VauPlayVolumeBarFinalBlocker.smali", VOL_BAR_FINAL_SMALI),
        ("VauPlayVolumeBarFinalBlocker$1.smali", VOL_BAR_FINAL_1_SMALI),
        ("VauPlayVolumeScrimBlocker.smali", VOL_SCRIM_SMALI),
        ("VauPlayVolumeScrimBlocker$1.smali", VOL_SCRIM_1_SMALI),
    ):
        open(os.path.join(vp_dir, fname), "w", encoding="utf-8").write(body)
        copied += 1

    print(f"    * Rebuilt & injected {copied} helper + touch-blocker smali files")


def main():
    t0 = time.time()
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.1.35...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    # 0) Compile updated Java helpers + touch blocker PointerInputEventHandlers
    compile_helpers(smali4_dir)

    # 1) Fix Volume Bar touch pass-through completely:
    #    - Add a fullscreen ScrimBox directly behind VauPlayVolumeBarView (0dp when hidden,
    #      fillMaxSize + VauPlayVolumeScrimBlocker Initial-pass consumeAll when visible).
    #    - Replace CarFocusKt.swallowTaps (detectTapGestures only) on the AndroidView with
    #      VauPlayVolumeBarFinalBlocker (consumes ALL down/move/up PointerInputChanges on Final).
    cs_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "CarShellKt.smali")
    cs = open(cs_path, "r", encoding="utf-8").read()
    cs = replace_once(
        cs,
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeBarFactory()Lkotlin/jvm/functions/Function1;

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

    if-eqz v17, :cond_34d

    invoke-static/range {v16 .. v16}, Lnet/prototux/aare/ui/car/CarFocusKt;->swallowTaps(Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    :cond_34d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeBarUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v8

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V""",
        """    # Fullscreen scrim behind volume bar: blocks ALL outside touches from hitting ContentArea & closes on release
    sget-object v15, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v15, Landroidx/compose/ui/Modifier;

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isVolumePanelVisible()Z

    move-result v16

    if-eqz v16, :cond_vol_scrim_hidden

    const/16 v16, 0x0

    const/16 v17, 0x1

    const/16 v18, 0x0

    invoke-static/range {v15 .. v18}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v15

    sget-object v16, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    sget-object v17, Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeScrimBlocker;

    check-cast v17, Landroidx/compose/ui/input/pointer/PointerInputEventHandler;

    invoke-static/range {v15 .. v17}, Landroidx/compose/ui/input/pointer/SuspendingPointerInputFilterKt;->pointerInput(Landroidx/compose/ui/Modifier;Ljava/lang/Object;Landroidx/compose/ui/input/pointer/PointerInputEventHandler;)Landroidx/compose/ui/Modifier;

    move-result-object v15

    goto :goto_vol_scrim_draw

    :cond_vol_scrim_hidden
    const/16 v16, 0x0

    invoke-static/range {v16 .. v16}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v16

    invoke-static/range {v15 .. v16}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v15

    :goto_vol_scrim_draw
    move-object/from16 v16, v8

    const/16 v17, 0x0

    invoke-static/range {v15 .. v17}, Landroidx/compose/foundation/layout/BoxKt;->Box(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # Floating SeekBar volume bar with Final-pass consume-all blocker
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

    if-eqz v17, :cond_34d

    sget-object v17, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    sget-object v18, Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayVolumeBarFinalBlocker;

    check-cast v18, Landroidx/compose/ui/input/pointer/PointerInputEventHandler;

    invoke-static/range {v16 .. v18}, Landroidx/compose/ui/input/pointer/SuspendingPointerInputFilterKt;->pointerInput(Landroidx/compose/ui/Modifier;Ljava/lang/Object;Landroidx/compose/ui/input/pointer/PointerInputEventHandler;)Landroidx/compose/ui/Modifier;

    move-result-object v16

    :cond_34d
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeBarUpdater()Lkotlin/jvm/functions/Function1;

    move-result-object v17

    move-object/from16 v18, v8

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V""",
        "CarShellKt volume bar scrim + Final-pass touch blocker",
    )
    open(cs_path, "w", encoding="utf-8").write(cs)
    print("    * Patched CarShellKt: added ScrimBox (Initial) + VolumeBarFinalBlocker (Final) to stop all touch passthrough")

    # 1b) Guard StandaloneAppScreenKt$AppSurface$3$1$1 so embedded app NEVER receives touches while Volume Panel is open
    app_touch_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "StandaloneAppScreenKt$AppSurface$3$1$1.smali")
    at = open(app_touch_path, "r", encoding="utf-8").read()
    at = replace_once(
        at,
        """    .line 213
    :goto_4c
    check-cast v3, Landroidx/compose/ui/input/pointer/PointerInputChange;

    .line 215""",
        """    .line 213
    :goto_4c
    check-cast v3, Landroidx/compose/ui/input/pointer/PointerInputChange;

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isVolumePanelVisible()Z

    move-result v4

    if-eqz v4, :cond_allow_app_touch

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0

    :cond_allow_app_touch
    .line 215""",
        "StandaloneAppScreenKt$AppSurface$3$1$1 ignore touch while volume bar visible",
    )
    open(app_touch_path, "w", encoding="utf-8").write(at)

    # 2) Allow opening YouTube directly inside Bang lai Ban do (MAP_HUD) launcher:
    #    2a) CarRuntime$actions$1.openApp: when MAP_HUD and YouTube package tapped in Launcher,
    #        call setDashboardNavPkg(pkg) + goHome() instead of leaving launcher to SplitScreen SINGLE.
    act_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime$actions$1.smali")
    act = open(act_path, "r", encoding="utf-8").read()
    act = replace_once(
        act,
        """    .line 762
    :cond_65
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-direct {p0, v0}, Lnet/prototux/aare/host/CarRuntime$actions$1;->isYoutubePackage(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_77

    .line 763
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object p1

    invoke-direct {p0, p1}, Lnet/prototux/aare/host/CarRuntime$actions$1;->openPhoneAppFullScreen(Ljava/lang/String;)V

    return-void""",
        """    .line 762
    :cond_65
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-direct {p0, v0}, Lnet/prototux/aare/host/CarRuntime$actions$1;->isYoutubePackage(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_77

    .line 763
    invoke-virtual {p1}, Lnet/prototux/aare/ui/car/CarAppEntry;->getPackageName()Ljava/lang/String;

    move-result-object p1

    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime$actions$1;->this$0:Lnet/prototux/aare/host/CarRuntime;

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarRuntime;->getUi()Lnet/prototux/aare/ui/car/CarUiState;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object v0

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne v0, v1, :cond_yt_fullscreen

    invoke-virtual {p0, p1}, Lnet/prototux/aare/host/CarRuntime$actions$1;->setDashboardNavPkg(Ljava/lang/String;)V

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime$actions$1;->goHome()V

    return-void

    :cond_yt_fullscreen
    invoke-direct {p0, p1}, Lnet/prototux/aare/host/CarRuntime$actions$1;->openPhoneAppFullScreen(Ljava/lang/String;)V

    return-void""",
        "CarRuntime$actions$1 openApp YouTube embeds inside MAP_HUD launcher",
    )
    open(act_path, "w", encoding="utf-8").write(act)

    #    2b) CarRuntime.smali: do not overlay AA nav CarAppConnection when MAP_HUD is displaying YouTube
    cr_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    cr = open(cr_path, "r", encoding="utf-8").read()
    cr = replace_once(
        cr,
        """    if-eqz v4, :cond_c4

    iget-object v6, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;

    invoke-virtual {v6}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v6

    check-cast v6, Ljava/lang/CharSequence;

    invoke-static {v6}, Lkotlin/text/StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v6

    if-eqz v6, :cond_c4""",
        """    if-eqz v4, :cond_c4

    iget-object v6, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;

    invoke-virtual {v6}, Lnet/prototux/aare/ui/car/CarUiState;->getVip3RightPkg()Ljava/lang/String;

    move-result-object v6

    check-cast v6, Ljava/lang/CharSequence;

    invoke-static {v6}, Lkotlin/text/StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v6

    if-eqz v6, :cond_c4

    iget-object v6, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;

    invoke-virtual {v6}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardStyle()Lnet/prototux/aare/ui/car/DashboardStyle;

    move-result-object v6

    sget-object v7, Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;

    if-ne v6, v7, :cond_allow_aa_nav

    iget-object v6, p0, Lnet/prototux/aare/host/CarRuntime;->ui:Lnet/prototux/aare/ui/car/CarUiState;

    invoke-virtual {v6}, Lnet/prototux/aare/ui/car/CarUiState;->getDashboardNavPkg()Ljava/lang/String;

    move-result-object v6

    invoke-static {v6}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->isYoutubePkg(Ljava/lang/String;)Z

    move-result v6

    if-nez v6, :cond_c4

    :cond_allow_aa_nav""",
        "CarRuntime skip AA nav overlay when MAP_HUD embeds YouTube",
    )
    open(cr_path, "w", encoding="utf-8").write(cr)

    #    2c) DashboardPrimitivesKt.smali: add YouTube variants to KNOWN_NAV_APPS and bump chip take(4) -> take(6)
    dp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardPrimitivesKt.smali")
    dp = open(dp_path, "r", encoding="utf-8").read()
    dp = replace_once(
        dp,
        """    const/16 v0, 0xa

    .line 208
    new-array v0, v0, [Lkotlin/Pair;""",
        """    const/16 v0, 0xe

    .line 208
    new-array v0, v0, [Lkotlin/Pair;""",
        "DashboardPrimitivesKt KNOWN_NAV_APPS array 0xa -> 0xe",
    )
    dp = replace_once(
        dp,
        """    const/16 v2, 0x9

    aput-object v1, v0, v2

    .line 207
    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const/16 v2, 0x9

    aput-object v1, v0, v2

    const-string v1, "com.google.android.youtube"

    const-string v2, "YouTube"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xa

    aput-object v1, v0, v2

    const-string v1, "app.revanced.android.youtube"

    const-string v2, "YT ReVanced"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xb

    aput-object v1, v0, v2

    const-string v1, "app.rvx.android.youtube"

    const-string v2, "YT RVX"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xc

    aput-object v1, v0, v2

    const-string v1, "app.morphe.android.youtube"

    const-string v2, "YT Morphe"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xd

    aput-object v1, v0, v2

    .line 207
    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "DashboardPrimitivesKt add YouTube packages to KNOWN_NAV_APPS",
    )
    dp = replace_once(
        dp,
        """    move/from16 v11, v51

    invoke-static {v7, v11}, Lkotlin/collections/CollectionsKt;->take(Ljava/lang/Iterable;I)Ljava/util/List;""",
        """    const/4 v11, 0x6

    invoke-static {v7, v11}, Lkotlin/collections/CollectionsKt;->take(Ljava/lang/Iterable;I)Ljava/util/List;""",
        "DashboardPrimitivesKt QuickControlPopover take(6)",
    )
    open(dp_path, "w", encoding="utf-8").write(dp)
    print("    * Enabled opening YouTube directly inside MAP_HUD launcher (Launcher YouTube + Palette quick-switch)")

    # 3) Sync version constants to 1.1.36 (10136)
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

    print("[*] Updating AndroidManifest.xml (version 1.1.36)...")
    manifest_dir = os.path.join(WORK_DIR, "apk_meta")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", manifest_dir], "apktool d")

    yml_path = os.path.join(manifest_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*['\"]?\d+['\"]?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*['\"]?[^'\"\r\n]+['\"]?", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)

    meta_apk = os.path.join(WORK_DIR, "meta_rebuilt.apk")
    run_step([APKTOOL_CMD, "b", manifest_dir, "-o", meta_apk], "apktool b manifest")
    with zipfile.ZipFile(meta_apk, "r") as zm:
        new_manifest_bytes = zm.read("AndroidManifest.xml")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.36_VIP.apk...")
    unaligned_apk = os.path.join(WORK_DIR, "unaligned.apk")
    with zipfile.ZipFile(SRC_APK, "r") as zin, zipfile.ZipFile(unaligned_apk, "w") as zout:
        for item in zin.infolist():
            if item.filename == "classes4.dex":
                zout.write(out_dex, "classes4.dex", compress_type=zipfile.ZIP_DEFLATED)
            elif item.filename == "AndroidManifest.xml":
                zout.writestr("AndroidManifest.xml", new_manifest_bytes, compress_type=zipfile.ZIP_DEFLATED)
            elif item.filename.startswith("META-INF/") and (
                item.filename.endswith((".SF", ".RSA", ".DSA", ".EC")) or item.filename == "META-INF/MANIFEST.MF"
            ):
                continue
            else:
                zi = zipfile.ZipInfo(item.filename, item.date_time)
                zi.compress_type = item.compress_type
                zi.external_attr = item.external_attr
                zout.writestr(zi, zin.read(item.filename))

    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    run_step([ZIPALIGN_EXE, "-f", "-p", "4", unaligned_apk, aligned_apk], "zipalign")
    run_step([
        APKSIGNER_BAT, "sign",
        "--ks", KEYSTORE,
        "--ks-key-alias", KEY_ALIAS,
        "--ks-pass", f"pass:{KEY_PASS}",
        "--key-pass", f"pass:{KEY_PASS}",
        "--out", OUT_APK,
        aligned_apk,
    ], "apksigner sign")
    run_step([ZIPALIGN_EXE, "-c", "-p", "4", OUT_APK], "zipalign -c")
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    badg = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badg.splitlines():
        if line.startswith(("package:", "launchable-activity:")):
            print("   ", line)

    h = hashlib.sha256()
    with open(OUT_APK, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    sz = os.path.getsize(OUT_APK)
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK}")
    print(f"    Size: {sz:,} bytes ({sz / 1048576:.2f} MB)")
    print(f"    SHA256: {h.hexdigest()}")


if __name__ == "__main__":
    main()
