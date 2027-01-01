import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.13_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.14_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1114")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

NEW_VER_NAME = "1.1.14"
NEW_VER_CODE = 10114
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


def replace_method(text: str, signature_prefix: str, new_body: str, label: str) -> str:
    idx = text.find(signature_prefix)
    if idx < 0:
        raise RuntimeError(f"[{label}] Method not found: {signature_prefix}")
    if text.find(signature_prefix, idx + 1) >= 0:
        raise RuntimeError(f"[{label}] Multiple matches for: {signature_prefix}")
    end_marker = ".end method"
    end_idx = text.find(end_marker, idx)
    if end_idx < 0:
        raise RuntimeError(f"[{label}] Missing .end method")
    return text[:idx] + new_body + text[end_idx + len(end_marker):]


def replace_once(text: str, target: str, replacement: str, label: str) -> str:
    cnt = text.count(target)
    if cnt != 1:
        raise RuntimeError(f"[{label}] Expected 1 match, found {cnt}")
    return text.replace(target, replacement, 1)


def recompile_passenger_voice(smali4_dir: str) -> None:
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    stub_files = [
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function0.java"),
    ]
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files], "javac stubs")

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayPassengerVoice.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayPassengerAction.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac passenger voice")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 passenger voice")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali passenger voice")

    # Remove stale VauPlayPassengerVoice*.smali before copying new ones
    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith("VauPlayPassengerVoice") and f.endswith(".smali"):
            os.remove(os.path.join(vp_dir, f))

    for r, _, fs in os.walk(mods_smali):
        for f in fs:
            if f.endswith(".smali"):
                src = os.path.join(r, f)
                rel = os.path.relpath(src, mods_smali)
                dst = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
    print("    * Recompiled VauPlayPassengerVoice (async prepare + generation guard + safe AFD close)")


def apply_fixes(smali4_dir: str) -> None:
    # 1. MediaSinkChannel.noteAttempt() — prevent permanent video/audio stall when head unit skips/stalls ACKs
    p_ms = os.path.join(smali4_dir, "net", "prototux", "aare", "aap", "channels", "MediaSinkChannel.smali")
    t_ms = open(p_ms, "r", encoding="utf-8").read()
    new_note_attempt = """.method protected final noteAttempt()V
    .registers 7

    iget-boolean v0, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->ackless:Z

    if-eqz v0, :cond_5

    return-void

    :cond_5
    iget-object v0, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->sinceAck:Ljava/util/concurrent/atomic/AtomicInteger;

    invoke-virtual {v0}, Ljava/util/concurrent/atomic/AtomicInteger;->incrementAndGet()I

    move-result v0

    invoke-static {}, Ljava/lang/System;->nanoTime()J

    move-result-wide v1

    iget-wide v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->lastAckNs:J

    sub-long/2addr v1, v3

    const-wide/32 v3, 0xf4240

    div-long/2addr v1, v3

    iget-boolean v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->ackSeen:Z

    iget v4, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->maxUnacked:I

    const/4 v5, 0x1

    shl-int/2addr v4, v5

    add-int/lit8 v4, v4, 0x10

    if-nez v3, :cond_33

    if-gt v0, v4, :cond_45

    iget-object v0, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->unacked:Ljava/util/concurrent/atomic/AtomicInteger;

    invoke-virtual {v0}, Ljava/util/concurrent/atomic/AtomicInteger;->get()I

    move-result v0

    iget v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->maxUnacked:I

    if-lt v0, v3, :cond_32

    iget-wide v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->ackStallMs:J

    cmp-long v0, v1, v3

    if-gez v0, :cond_45

    :cond_32
    return-void

    :cond_33
    if-gt v0, v4, :cond_3f

    iget-object v0, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->unacked:Ljava/util/concurrent/atomic/AtomicInteger;

    invoke-virtual {v0}, Ljava/util/concurrent/atomic/AtomicInteger;->get()I

    move-result v0

    iget v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->maxUnacked:I

    if-lt v0, v3, :cond_4d

    :cond_3f
    iget-wide v3, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->ackStallMs:J

    cmp-long v0, v1, v3

    if-ltz v0, :cond_4d

    :cond_45
    iput-boolean v5, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->ackless:Z

    iget-object p0, p0, Lnet/prototux/aare/aap/channels/MediaSinkChannel;->unacked:Ljava/util/concurrent/atomic/AtomicInteger;

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Ljava/util/concurrent/atomic/AtomicInteger;->set(I)V

    :cond_4d
    return-void
.end method"""
    t_ms = replace_method(t_ms, ".method protected final noteAttempt()V", new_note_attempt, "MediaSinkChannel.noteAttempt")
    open(p_ms, "w", encoding="utf-8").write(t_ms)
    print("    * [2.0.7] MediaSinkChannel.noteAttempt() — ACK-stall freeze fix")

    # 2. VideoChannel.pump() & sendFrame() — call noteAttempt() when blocked on !canSend()
    p_vc = os.path.join(smali4_dir, "net", "prototux", "aare", "aap", "channels", "VideoChannel.smali")
    t_vc = open(p_vc, "r", encoding="utf-8").read()
    t_vc = replace_once(
        t_vc,
        """.method private final pump()V
    .registers 14

    .line 382
    :goto_0
    iget-object v0, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->pending:Ljava/util/ArrayDeque;""",
        """.method private final pump()V
    .registers 14

    iget-object v0, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->pending:Ljava/util/ArrayDeque;

    check-cast v0, Ljava/util/Collection;

    invoke-interface {v0}, Ljava/util/Collection;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_13

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->canSend()Z

    move-result v0

    if-nez v0, :cond_13

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->noteAttempt()V

    :cond_13
    .line 382
    :goto_0
    iget-object v0, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->pending:Ljava/util/ArrayDeque;""",
        "VideoChannel.pump noteAttempt",
    )
    t_vc = replace_once(
        t_vc,
        """    iget-wide p2, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    add-long/2addr p2, v1

    iput-wide p2, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    .line 349
    invoke-interface {v7, p1}, Lkotlin/jvm/functions/Function1;->invoke(Ljava/lang/Object;)Ljava/lang/Object;""",
        """    iget-wide p2, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    add-long/2addr p2, v1

    iput-wide p2, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->canSend()Z

    move-result p2

    if-nez p2, :cond_na_kf

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->noteAttempt()V

    :cond_na_kf
    .line 349
    invoke-interface {v7, p1}, Lkotlin/jvm/functions/Function1;->invoke(Ljava/lang/Object;)Ljava/lang/Object;""",
        "VideoChannel.sendFrame keyframe-wait noteAttempt",
    )
    t_vc = replace_once(
        t_vc,
        """    iget-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    add-long/2addr p1, v1

    iput-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    .line 360
    iget-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->congestionDrops:J""",
        """    iget-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    add-long/2addr p1, v1

    iput-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->droppedFrames:J

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->canSend()Z

    move-result p1

    if-nez p1, :cond_na_cg

    invoke-virtual {p0}, Lnet/prototux/aare/aap/channels/VideoChannel;->noteAttempt()V

    :cond_na_cg
    .line 360
    iget-wide p1, p0, Lnet/prototux/aare/aap/channels/VideoChannel;->congestionDrops:J""",
        "VideoChannel.sendFrame congestion-drop noteAttempt",
    )
    open(p_vc, "w", encoding="utf-8").write(t_vc)
    print("    * [2.0.7] VideoChannel.pump() & sendFrame() — video congestion deadlock fix")

    # 3. BridgeGrants.grantMicrophone() — also set appops RECORD_AUDIO allow on target + host
    p_bg = os.path.join(smali4_dir, "net", "prototux", "aare", "launch", "BridgeGrants.smali")
    t_bg = open(p_bg, "r", encoding="utf-8").read()
    new_grant_mic = """.method public final grantMicrophone(Landroid/content/Context;Ljava/lang/String;)Z
    .registers 10

    const-string p0, "context"

    invoke-static {p1, p0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string p0, "pkg"

    invoke-static {p2, p0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    invoke-virtual {p1}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    sget-object v0, Lnet/prototux/aare/launch/AdbBridge;->INSTANCE:Lnet/prototux/aare/launch/AdbBridge;

    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "pm grant "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v2, " android.permission.RECORD_AUDIO; appops set "

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v2, " RECORD_AUDIO allow; appops set "

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p0, " RECORD_AUDIO allow"

    invoke-virtual {v1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    const/4 v5, 0x4

    const/4 v6, 0x0

    const-wide/16 v3, 0x0

    move-object v1, p1

    invoke-static/range {v0 .. v6}, Lnet/prototux/aare/launch/AdbBridge;->shell$default(Lnet/prototux/aare/launch/AdbBridge;Landroid/content/Context;Ljava/lang/String;JILjava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    const/4 p1, 0x0

    if-nez p0, :cond_40

    return p1

    :cond_40
    invoke-virtual {v1}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object p0

    const-string v0, "android.permission.RECORD_AUDIO"

    invoke-virtual {p0, v0, p2}, Landroid/content/pm/PackageManager;->checkPermission(Ljava/lang/String;Ljava/lang/String;)I

    move-result p0

    if-nez p0, :cond_4e

    const/4 p0, 0x1

    return p0

    :cond_4e
    return p1
.end method"""
    t_bg = replace_method(t_bg, ".method public final grantMicrophone(Landroid/content/Context;Ljava/lang/String;)Z", new_grant_mic, "BridgeGrants.grantMicrophone")
    open(p_bg, "w", encoding="utf-8").write(t_bg)
    print("    * [2.0.7] BridgeGrants.grantMicrophone() — appops RECORD_AUDIO allow fix")

    # 4. WirelessConnector.findConnectedHeadUnits() — trigger fetchUuidsWithSdp() when UUIDs uncached
    p_wc = os.path.join(smali4_dir, "net", "prototux", "aare", "transport", "wireless", "WirelessConnector.smali")
    t_wc = open(p_wc, "r", encoding="utf-8").read()
    new_find_hu = """.method public final findConnectedHeadUnits()Ljava/util/List;
    .registers 7
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Ljava/util/List<",
            "Landroid/bluetooth/BluetoothDevice;",
            ">;"
        }
    .end annotation

    iget-object v0, p0, Lnet/prototux/aare/transport/wireless/WirelessConnector;->context:Landroid/content/Context;

    invoke-static {v0}, Landroid/bluetooth/BluetoothManager;->class:Ljava/lang/Class;

    move-result-object v1

    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/bluetooth/BluetoothManager;

    if-eqz v0, :cond_18

    invoke-virtual {v0}, Landroid/bluetooth/BluetoothManager;->getAdapter()Landroid/bluetooth/BluetoothAdapter;

    move-result-object v0

    if-nez v0, :cond_1d

    :cond_18
    invoke-static {}, Lkotlin/collections/CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    :cond_1d
    invoke-virtual {v0}, Landroid/bluetooth/BluetoothAdapter;->getBondedDevices()Ljava/util/Set;

    move-result-object v0

    if-nez v0, :cond_28

    invoke-static {}, Lkotlin/collections/CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    :cond_28
    check-cast v0, Ljava/lang/Iterable;

    new-instance v1, Ljava/util/ArrayList;

    invoke-direct {v1}, Ljava/util/ArrayList;-><init>()V

    check-cast v1, Ljava/util/Collection;

    invoke-interface {v0}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_32
    :goto_32
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v2

    if-eqz v2, :cond_4c

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v2

    move-object v3, v2

    check-cast v3, Landroid/bluetooth/BluetoothDevice;

    invoke-static {v3}, Lkotlin/jvm/internal/Intrinsics;->checkNotNull(Ljava/lang/Object;)V

    invoke-direct {p0, v3}, Lnet/prototux/aare/transport/wireless/WirelessConnector;->isConnected(Landroid/bluetooth/BluetoothDevice;)Z

    move-result v3

    if-eqz v3, :cond_32

    invoke-interface {v1, v2}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    goto :goto_32

    :cond_4c
    check-cast v1, Ljava/util/List;

    check-cast v1, Ljava/lang/Iterable;

    new-instance v0, Ljava/util/ArrayList;

    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V

    check-cast v0, Ljava/util/Collection;

    invoke-interface {v1}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v2

    :cond_5b
    :goto_5b
    invoke-interface {v2}, Ljava/util/Iterator;->hasNext()Z

    move-result v3

    if-eqz v3, :cond_77

    invoke-interface {v2}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v3

    move-object v4, v3

    check-cast v4, Landroid/bluetooth/BluetoothDevice;

    sget-object v5, Lnet/prototux/aare/transport/wireless/WirelessConnector;->Companion:Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;

    invoke-static {v4}, Lkotlin/jvm/internal/Intrinsics;->checkNotNull(Ljava/lang/Object;)V

    invoke-virtual {v5, v4}, Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;->isHeadUnit(Landroid/bluetooth/BluetoothDevice;)Z

    move-result v4

    if-eqz v4, :cond_5b

    invoke-interface {v0, v3}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    goto :goto_5b

    :cond_77
    check-cast v0, Ljava/util/List;

    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z

    move-result v2

    if-eqz v2, :cond_ab

    invoke-interface {v1}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v1

    :goto_83
    invoke-interface {v1}, Ljava/util/Iterator;->hasNext()Z

    move-result v2

    if-eqz v2, :cond_ab

    invoke-interface {v1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Landroid/bluetooth/BluetoothDevice;

    :try_start_8f
    sget-object v3, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-virtual {v2}, Landroid/bluetooth/BluetoothDevice;->fetchUuidsWithSdp()Z

    move-result v2

    invoke-static {v2}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v2

    invoke-static {v2}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_9f
    .catchall {:try_start_8f .. :try_end_9f} :catchall_a0

    goto :goto_83

    :catchall_a0
    move-exception v2

    sget-object v3, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v2}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v2

    invoke-static {v2}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    goto :goto_83

    :cond_ab
    return-object v0
.end method"""
    # Use const-class instead of invalid syntax above
    new_find_hu = new_find_hu.replace(
        "invoke-static {v0}, Landroid/bluetooth/BluetoothManager;->class:Ljava/lang/Class;\n\n    move-result-object v1",
        "const-class v1, Landroid/bluetooth/BluetoothManager;",
    )
    t_wc = replace_method(t_wc, ".method public final findConnectedHeadUnits()Ljava/util/List;", new_find_hu, "WirelessConnector.findConnectedHeadUnits")
    open(p_wc, "w", encoding="utf-8").write(t_wc)
    print("    * [2.0.7] WirelessConnector.findConnectedHeadUnits() — SDP UUID refresh fix")

    # 5. ProjectionService.togglePhoneScreen() — honor PhoneDim.getDimmed() & allow restore when disconnected
    p_ps = os.path.join(smali4_dir, "net", "prototux", "aare", "service", "ProjectionService.smali")
    t_ps = open(p_ps, "r", encoding="utf-8").read()
    new_toggle = """.method private final togglePhoneScreen()V
    .registers 3

    sget-object v0, Lnet/prototux/aare/launch/PhoneScreen;->INSTANCE:Lnet/prototux/aare/launch/PhoneScreen;

    invoke-virtual {v0}, Lnet/prototux/aare/launch/PhoneScreen;->getBlanked()Z

    move-result v0

    if-nez v0, :cond_12

    sget-object v0, Lnet/prototux/aare/ui/car/PhoneDim;->INSTANCE:Lnet/prototux/aare/ui/car/PhoneDim;

    invoke-virtual {v0}, Lnet/prototux/aare/ui/car/PhoneDim;->getDimmed()Z

    move-result v0

    if-nez v0, :cond_12

    const/4 v0, 0x1

    goto :goto_13

    :cond_12
    const/4 v0, 0x0

    :goto_13
    iget-object v1, p0, Lnet/prototux/aare/service/ProjectionService;->settings:Lnet/prototux/aare/Settings;

    if-nez v1, :cond_1e

    const-string v1, "settings"

    invoke-static {v1}, Lkotlin/jvm/internal/Intrinsics;->throwUninitializedPropertyAccessException(Ljava/lang/String;)V

    const/4 v1, 0x0

    :cond_1e
    invoke-virtual {v1, v0}, Lnet/prototux/aare/Settings;->setPhoneScreenOffInCar(Z)V

    iget-object v1, p0, Lnet/prototux/aare/service/ProjectionService;->session:Lnet/prototux/aare/car/CarSession;

    if-nez v1, :cond_28

    if-eqz v0, :cond_28

    return-void

    :cond_28
    invoke-direct {p0, v0}, Lnet/prototux/aare/service/ProjectionService;->setPhoneScreen(Z)V

    return-void
.end method"""
    t_ps = replace_method(t_ps, ".method private final togglePhoneScreen()V", new_toggle, "ProjectionService.togglePhoneScreen")
    open(p_ps, "w", encoding="utf-8").write(t_ps)
    print("    * [2.0.7] ProjectionService.togglePhoneScreen() — PhoneDim + disconnect restore fix")

    # 6. HeadUnitNetwork — BSSID-pinned join retry without BSSID lock (using v1.1.13's own clean specifier & join$cb$1)
    p_hn = os.path.join(smali4_dir, "net", "prototux", "aare", "transport", "wireless", "HeadUnitNetwork.smali")
    t_hn = open(p_hn, "r", encoding="utf-8").read()

    # 6a. Change specifier(WifiCredentials) -> specifier(WifiCredentials, Z) gating setBssid on p2
    t_hn = replace_once(
        t_hn,
        ".method private final specifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;)Landroid/net/wifi/WifiNetworkSpecifier;",
        ".method private final specifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;Z)Landroid/net/wifi/WifiNetworkSpecifier;",
        "HeadUnitNetwork.specifier signature",
    )
    t_hn = replace_once(
        t_hn,
        """    iget-boolean p0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->matchBssid:Z

    if-eqz p0, :cond_23""",
        """    if-eqz p2, :cond_23""",
        "HeadUnitNetwork.specifier gate BSSID on param p2",
    )

    # 6b. Replace join() with smart BSSID-pin + automatic unlocked retry, backed by requestSpecifier()
    new_join_and_req = """.method public final join(Lnet/prototux/aare/aap/wireless/WifiCredentials;)Lnet/prototux/aare/aap/wireless/JoinResult;
    .registers 11

    const-string v0, "credentials"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    iget-boolean v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->released:Z

    const-string v1, "cancelled"

    const/16 v2, -0xb

    if-eqz v0, :cond_15

    new-instance p0, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    invoke-direct {p0, v2, v1}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;-><init>(ILjava/lang/String;)V

    check-cast p0, Lnet/prototux/aare/aap/wireless/JoinResult;

    return-object p0

    :cond_15
    iget-object v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->wifi:Landroid/net/wifi/WifiManager;

    const/4 v3, 0x1

    if-eqz v0, :cond_chk_wifi_off

    invoke-virtual {v0}, Landroid/net/wifi/WifiManager;->isWifiEnabled()Z

    move-result v0

    if-ne v0, v3, :cond_chk_wifi_off

    invoke-virtual {p1}, Lnet/prototux/aare/aap/wireless/WifiCredentials;->getSsid()Ljava/lang/String;

    move-result-object v0

    iput-object v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->ssid:Ljava/lang/String;

    invoke-direct {p0, p1}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->findExisting(Lnet/prototux/aare/aap/wireless/WifiCredentials;)Lnet/prototux/aare/aap/wireless/JoinResult;

    move-result-object v0

    if-eqz v0, :cond_after_existing

    return-object v0

    :cond_after_existing
    sget v0, Landroid/os/Build$VERSION;->SDK_INT:I

    const/16 v4, 0x1d

    if-ge v0, v4, :cond_modern

    invoke-direct {p0, p1}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->joinLegacy(Lnet/prototux/aare/aap/wireless/WifiCredentials;)Lnet/prototux/aare/aap/wireless/JoinResult;

    move-result-object p0

    return-object p0

    :cond_modern
    iget-boolean v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->matchBssid:Z

    const/4 v4, 0x0

    if-eqz v0, :cond_no_pin

    invoke-virtual {p1}, Lnet/prototux/aare/aap/wireless/WifiCredentials;->getBssid()Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_no_pin

    goto :goto_has_pin

    :cond_no_pin
    move v3, v4

    :goto_has_pin
    iget-wide v5, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->timeoutMs:J

    invoke-direct {p0, p1, v3, v5, v6}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->requestSpecifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;ZJ)Lnet/prototux/aare/aap/wireless/JoinResult;

    move-result-object v0

    if-eqz v3, :cond_ret_res

    instance-of v3, v0, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    if-eqz v3, :cond_ret_res

    move-object v3, v0

    check-cast v3, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    invoke-virtual {v3}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;->getStatus()I

    move-result v3

    if-eq v3, v2, :cond_ret_res

    const/4 v2, -0x3

    if-eq v3, v2, :cond_ret_res

    iget-boolean v2, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->released:Z

    if-nez v2, :cond_ret_res

    iget-object v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->log:Lnet/prototux/aare/aap/AapLog;

    invoke-virtual {p1}, Lnet/prototux/aare/aap/wireless/WifiCredentials;->getSsid()Ljava/lang/String;

    move-result-object v2

    new-instance v3, Ljava/lang/StringBuilder;

    const-string v7, "wireless: BSSID-pinned join failed for \\""

    invoke-direct {v3, v7}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v2, "\\", retrying without BSSID lock"

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    const/4 v3, 0x0

    const/4 v7, 0x2

    invoke-static {v0, v2, v3, v7, v3}, Lnet/prototux/aare/aap/AapLog;->w$default(Lnet/prototux/aare/aap/AapLog;Ljava/lang/String;Ljava/lang/Throwable;ILjava/lang/Object;)V

    invoke-direct {p0, p1, v4, v5, v6}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->requestSpecifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;ZJ)Lnet/prototux/aare/aap/wireless/JoinResult;

    move-result-object v0

    :cond_ret_res
    return-object v0

    :cond_chk_wifi_off
    new-instance p0, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    const/16 p1, -0xa

    const-string v0, "Wi-Fi is turned off on the phone"

    invoke-direct {p0, p1, v0}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;-><init>(ILjava/lang/String;)V

    check-cast p0, Lnet/prototux/aare/aap/wireless/JoinResult;

    return-object p0
.end method

.method private final requestSpecifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;ZJ)Lnet/prototux/aare/aap/wireless/JoinResult;
    .registers 14

    # Cleanly unregister any previous callback before issuing a new request
    iget-object v0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->callback:Landroid/net/ConnectivityManager$NetworkCallback;

    if-eqz v0, :cond_no_old_cb

    const/4 v1, 0x0

    iput-object v1, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->callback:Landroid/net/ConnectivityManager$NetworkCallback;

    :try_start_unreg
    iget-object v1, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->connectivity:Landroid/net/ConnectivityManager;

    invoke-virtual {v1, v0}, Landroid/net/ConnectivityManager;->unregisterNetworkCallback(Landroid/net/ConnectivityManager$NetworkCallback;)V
    :try_end_unreg
    .catchall {:try_start_unreg .. :try_end_unreg} :catchall_unreg

    goto :cond_no_old_cb

    :catchall_unreg
    move-exception v0

    :cond_no_old_cb
    const-string v1, "cancelled"

    const/16 v2, -0xb

    :try_start_spec
    invoke-direct {p0, p1, p2}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->specifier(Lnet/prototux/aare/aap/wireless/WifiCredentials;Z)Landroid/net/wifi/WifiNetworkSpecifier;

    move-result-object v0
    :try_end_spec
    .catch Ljava/lang/IllegalArgumentException; {:try_start_spec .. :try_end_spec} :catch_bad_creds

    new-instance v3, Landroid/net/NetworkRequest$Builder;

    invoke-direct {v3}, Landroid/net/NetworkRequest$Builder;-><init>()V

    const/4 v4, 0x1

    invoke-virtual {v3, v4}, Landroid/net/NetworkRequest$Builder;->addTransportType(I)Landroid/net/NetworkRequest$Builder;

    move-result-object v3

    const/16 v4, 0xc

    invoke-virtual {v3, v4}, Landroid/net/NetworkRequest$Builder;->removeCapability(I)Landroid/net/NetworkRequest$Builder;

    move-result-object v3

    check-cast v0, Landroid/net/NetworkSpecifier;

    invoke-virtual {v3, v0}, Landroid/net/NetworkRequest$Builder;->setNetworkSpecifier(Landroid/net/NetworkSpecifier;)Landroid/net/NetworkRequest$Builder;

    move-result-object v0

    invoke-virtual {v0}, Landroid/net/NetworkRequest$Builder;->build()Landroid/net/NetworkRequest;

    move-result-object v0

    new-instance v3, Ljava/util/concurrent/CompletableFuture;

    invoke-direct {v3}, Ljava/util/concurrent/CompletableFuture;-><init>()V

    iput-object v3, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->pending:Ljava/util/concurrent/CompletableFuture;

    new-instance v4, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork$join$cb$1;

    invoke-direct {v4, p0, p1, v3}, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork$join$cb$1;-><init>(Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;Lnet/prototux/aare/aap/wireless/WifiCredentials;Ljava/util/concurrent/CompletableFuture;)V

    check-cast v4, Landroid/net/ConnectivityManager$NetworkCallback;

    iput-object v4, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->callback:Landroid/net/ConnectivityManager$NetworkCallback;

    iget-object v5, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->log:Lnet/prototux/aare/aap/AapLog;

    invoke-virtual {p1}, Lnet/prototux/aare/aap/wireless/WifiCredentials;->getSsid()Ljava/lang/String;

    move-result-object v6

    new-instance v7, Ljava/lang/StringBuilder;

    const-string v8, "wireless: requesting network \\""

    invoke-direct {v7, v8}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v7, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v6, "\\" (pinBssid="

    invoke-virtual {v7, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7, p2}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;

    const-string p2, "); Android may ask the user to approve"

    invoke-virtual {v7, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-interface {v5, p2}, Lnet/prototux/aare/aap/AapLog;->i(Ljava/lang/String;)V

    iget-object p2, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->connectivity:Landroid/net/ConnectivityManager;

    long-to-int v5, p3

    invoke-virtual {p2, v0, v4, v5}, Landroid/net/ConnectivityManager;->requestNetwork(Landroid/net/NetworkRequest;Landroid/net/ConnectivityManager$NetworkCallback;I)V

    iget-boolean p2, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->released:Z

    if-eqz p2, :cond_wait

    :try_start_cancel
    iget-object p0, p0, Lnet/prototux/aare/transport/wireless/HeadUnitNetwork;->connectivity:Landroid/net/ConnectivityManager;

    invoke-virtual {p0, v4}, Landroid/net/ConnectivityManager;->unregisterNetworkCallback(Landroid/net/ConnectivityManager$NetworkCallback;)V
    :try_end_cancel
    .catchall {:try_start_cancel .. :try_end_cancel} :catchall_cancel

    goto :cond_ret_cancel

    :catchall_cancel
    move-exception p0

    :cond_ret_cancel
    new-instance p0, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    invoke-direct {p0, v2, v1}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;-><init>(ILjava/lang/String;)V

    check-cast p0, Lnet/prototux/aare/aap/wireless/JoinResult;

    return-object p0

    :cond_wait
    :try_start_get
    const-wide/16 v0, 0x1388

    add-long/2addr v0, p3

    sget-object p2, Ljava/util/concurrent/TimeUnit;->MILLISECONDS:Ljava/util/concurrent/TimeUnit;

    invoke-virtual {v3, v0, v1, p2}, Ljava/util/concurrent/CompletableFuture;->get(JLjava/util/concurrent/TimeUnit;)Ljava/lang/Object;

    move-result-object p2

    invoke-static {p2}, Lkotlin/jvm/internal/Intrinsics;->checkNotNull(Ljava/lang/Object;)V

    check-cast p2, Lnet/prototux/aare/aap/wireless/JoinResult;
    :try_end_get
    .catch Ljava/util/concurrent/TimeoutException; {:try_start_get .. :try_end_get} :catch_timeout

    return-object p2

    :catch_timeout
    new-instance p2, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    invoke-virtual {p1}, Lnet/prototux/aare/aap/wireless/WifiCredentials;->getSsid()Ljava/lang/String;

    move-result-object p1

    const-wide/16 v0, 0x3e8

    div-long/2addr p3, v0

    new-instance p0, Ljava/lang/StringBuilder;

    const-string v0, "no address on \\""

    invoke-direct {p0, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, "\\" after "

    invoke-virtual {p0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0, p3, p4}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    const-string p1, " s"

    invoke-virtual {p0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-direct {p2, v2, p0}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;-><init>(ILjava/lang/String;)V

    check-cast p2, Lnet/prototux/aare/aap/wireless/JoinResult;

    return-object p2

    :catch_bad_creds
    move-exception p0

    new-instance p1, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;

    invoke-virtual {p0}, Ljava/lang/IllegalArgumentException;->getMessage()Ljava/lang/String;

    move-result-object p0

    new-instance p2, Ljava/lang/StringBuilder;

    const-string p3, "unusable credentials: "

    invoke-direct {p2, p3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p2, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    const/4 p2, -0x3

    invoke-direct {p1, p2, p0}, Lnet/prototux/aare/aap/wireless/JoinResult$Failed;-><init>(ILjava/lang/String;)V

    check-cast p1, Lnet/prototux/aare/aap/wireless/JoinResult;

    return-object p1
.end method"""
    t_hn = replace_method(t_hn, ".method public final join(Lnet/prototux/aare/aap/wireless/WifiCredentials;)Lnet/prototux/aare/aap/wireless/JoinResult;", new_join_and_req, "HeadUnitNetwork.join + requestSpecifier")
    open(p_hn, "w", encoding="utf-8").write(t_hn)
    print("    * [2.0.7] HeadUnitNetwork.join() — BSSID-pin retry without lock + callback cleanup")

    # 7. DashboardStyle.smali: expose BOTH VIP_GARAGE (VIP 1) and VIP_GARAGE_3 (VIP 3) in carStyles / $ENTRIES
    p_ds = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashboardStyle.smali")
    t_ds = open(p_ds, "r", encoding="utf-8").read()
    t_ds = replace_once(
        t_ds,
        """    const/4 v0, 0x1

    new-array v0, v0, [Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x0

    aput-object v1, v0, v2""",
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x0

    aput-object v1, v0, v2

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x1

    aput-object v1, v0, v2""",
        "DashboardStyle carStyles expose VIP_GARAGE + VIP_GARAGE_3",
    )
    open(p_ds, "w", encoding="utf-8").write(t_ds)
    print("    * [Audit] DashboardStyle.carStyles — show BOTH VIP 1 & VIP 3 in car quick-switcher")

    # 8. Fix stale hardcoded 1.9.2 / 0x2775 (10101) / VauPlayAuto/1.1.1 across UpdateChecker, PhoneHomeKt, MainActivityKt, VauPlayMods, etc.
    stale_targets = [
        ("UpdateChecker.smali", [("const/16 v2, 0x2775", f"const/16 v2, {NEW_VER_CODE_HEX}"), ("const/16 v1, 0x2775", f"const/16 v1, {NEW_VER_CODE_HEX}"), ("VauPlayAuto/1.1.1", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("ui", "PhoneHomeKt.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "MainActivityKt.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("vauplay", "VauPlayMods.smali"), [("const/16 v12, 0x2775", f"const/16 v12, {NEW_VER_CODE_HEX}"), ("const/16 v0, 0x2775", f"const/16 v0, {NEW_VER_CODE_HEX}"), ("1.9.2", NEW_VER_NAME)]),
        (os.path.join("account", "Account.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "Account$uploadLog$2.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "CrashReporter.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("car", "CarPhotoFetcher.smali"), [("VauPlayAuto/1.1.1", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("car", "DriveReport.smali"), [('"1.9.2"', f'"{NEW_VER_NAME}"')]),
    ]
    fixed_ver_files = 0
    for rel, repls in stale_targets:
        fp = os.path.join(smali4_dir, "net", "prototux", "aare", rel)
        if not os.path.isfile(fp):
            continue
        txt = open(fp, "r", encoding="utf-8").read()
        orig = txt
        for old, new in repls:
            txt = txt.replace(old, new)
        if txt != orig:
            open(fp, "w", encoding="utf-8").write(txt)
            fixed_ver_files += 1
    print(f"    * [Audit] Fixed stale 0x2775/1.9.2/1.1.1 version constants in {fixed_ver_files} smali files -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")


def main() -> None:
    t0 = time.time()
    assert os.path.isfile(SRC_APK), f"Missing {SRC_APK}"
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    smali4_dir = os.path.join(WORK_DIR, "smali4")
    dex_dir = os.path.join(WORK_DIR, "dex")
    os.makedirs(smali4_dir, exist_ok=True)
    os.makedirs(dex_dir, exist_ok=True)

    print("[*] Extracting classes4.dex from VauPlayAuto_v1.1.13_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        z.extract("classes4.dex", dex_dir)

    print("[*] Disassembling classes4.dex (baksmali)...")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes4.dex"), "-o", smali4_dir], "baksmali classes4.dex")

    print("[*] Applying verified TPlayAuto 2.0.7 bug fixes + VauPlayPassengerVoice fix...")
    apply_fixes(smali4_dir)
    recompile_passenger_voice(smali4_dir)

    # Bump BuildConfig version to 1.1.14 / 10114
    bc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc, c1 = re.subn(r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+", f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}", bc)
    bc, c2 = re.subn(r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"', f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"', bc)
    assert c1 == 1 and c2 == 1, f"BuildConfig update failed ({c1}, {c2})"
    open(bc_path, "w", encoding="utf-8").write(bc)

    patched_dex = os.path.join(dex_dir, "classes4_patched.dex")
    print("[*] Assembling patched classes4.dex (smali)...")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", patched_dex], "smali assemble")
    print("[*] Validating DEX checksum & header (dexdump -c)...")
    run_step([DEXDUMP_EXE, "-c", patched_dex], "dexdump -c")

    # Bump AndroidManifest.xml versionCode/versionName cleanly via apktool
    dec_dir = os.path.join(WORK_DIR, "decoded")
    rebuilt_res_apk = os.path.join(WORK_DIR, "rebuilt_res.apk")
    print("[*] Bumping AndroidManifest.xml version via apktool -s...")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool decode")
    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, n1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, n2 = re.subn(r"versionName:\s*'?[\d\.]+'?", f"versionName: {NEW_VER_NAME}", yml)
    assert n1 == 1 and n2 == 1, f"apktool.yml update failed ({n1}, {n2})"
    open(yml_path, "w", encoding="utf-8").write(yml)
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", rebuilt_res_apk], "apktool build")
    with zipfile.ZipFile(rebuilt_res_apk, "r") as zr:
        new_manifest = zr.read("AndroidManifest.xml")

    # Repackage verbatim from v1.1.13 replacing only AndroidManifest.xml and classes4.dex
    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    if os.path.exists(OUT_APK):
        os.remove(OUT_APK)

    print("[*] Repackaging VauPlayAuto_v1.1.14_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC", ".MF")):
                continue
            if name == "AndroidManifest.xml":
                zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time
                zout.writestr(zi, new_manifest, compress_type=info.compress_type)
                continue
            if name == "classes4.dex":
                zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time
                with open(patched_dex, "rb") as f:
                    zout.writestr(zi, f.read(), compress_type=info.compress_type)
                continue
            data = zin.read(name)
            zi = zipfile.ZipInfo(name); zi.compress_type = info.compress_type; zi.date_time = info.date_time; zi.external_attr = info.external_attr
            zout.writestr(zi, data, compress_type=info.compress_type)

    print("[*] Aligning (zipalign -P 16 4)...")
    run_step([ZIPALIGN_EXE, "-f", "-P", "16", "4", unsigned_apk, aligned_apk], "zipalign")
    print("[*] Signing (v1 + v2 + v3)...")
    run_step([
        APKSIGNER_BAT, "sign",
        "--ks", KEYSTORE, "--ks-pass", f"pass:{KEY_PASS}",
        "--ks-key-alias", KEY_ALIAS, "--key-pass", f"pass:{KEY_PASS}",
        "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
        "--out", OUT_APK, aligned_apk,
    ], "apksigner sign")

    print("[*] Verifying...")
    run_step([ZIPALIGN_EXE, "-c", "-P", "16", "4", OUT_APK], "zipalign verify")
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    badg = run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging").stdout
    for line in badg.splitlines():
        if line.startswith(("package:", "launchable-activity:")):
            print("   ", line)

    with zipfile.ZipFile(OUT_APK, "r") as z:
        for mp3 in ("assets/passenger_greeting.mp3", "assets/passenger_arrival.mp3"):
            assert z.getinfo(mp3).compress_type == zipfile.ZIP_STORED, f"{mp3} not STORED"
        c4 = z.read("classes4.dex")
        for sym in (
            b"VauPlayPassengerVoice", b"VauPlayPassengerAction", b"VauPlayIcons",
            b"getCarDoorOpen", b"DashVipGarage3Kt", b"requestSpecifier",
            b"BSSID-pinned join failed", b"RECORD_AUDIO allow", b"fetchUuidsWithSdp",
        ):
            assert sym in c4, f"Missing symbol: {sym}"

    # Update local version.json
    with open(os.path.join(BASE_DIR, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"versionName": NEW_VER_NAME, "versionCode": NEW_VER_CODE}, f, indent=2)
        f.write("\n")

    size = os.path.getsize(OUT_APK)
    sha256 = hashlib.sha256(open(OUT_APK, "rb").read()).hexdigest()
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK}")
    print(f"    Size: {size:,} bytes ({size / (1024*1024):.2f} MB)")
    print(f"    SHA256: {sha256}")


if __name__ == "__main__":
    main()
