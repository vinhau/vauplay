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
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.21_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1121")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.17"
OLD_VER_CODE_HEX = "0x2785"
NEW_VER_NAME = "1.1.21"
NEW_VER_CODE = 10121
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
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function1.java"),
        os.path.join(STUBS_SRC, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(STUBS_SRC, "net", "prototux", "aare", "launch", "AppLauncher.java"),
    ]
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files], "javac stubs")

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DividerView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3DockPillView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayVip3MapBarView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayYtPipOverlay.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayYtPipView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWirelessHelper.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac VIP3 + YT App PiP + Wireless helpers")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 helpers")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali helpers")

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    for f in os.listdir(vp_dir):
        if f.startswith(("VauPlayVip3", "VauPlayYtPip", "VauPlayWireless")) and f.endswith(".smali"):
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
    print(f"    * Injected {copied} helper smali files into smali4")


def patch_wireless(smali4_dir: str) -> None:
    # 1. ProjectionService.smali:
    #    - Log onDestroy & stopEverything (wirelessActive, hasSession)
    #    - Log FGS mic/location refusal to DiagLog (matching TPlayAuto 2.0.7 Android 15 diagnostics)
    #    - Log missing permissions on probeConnectedWireless (matching TPlayAuto 2.0.7)
    ps_path = os.path.join(smali4_dir, "net", "prototux", "aare", "service", "ProjectionService.smali")
    ps = open(ps_path, "r", encoding="utf-8").read()

    ps = replace_once(
        ps,
        """    .line 147
    iput-boolean v1, p0, Lnet/prototux/aare/service/ProjectionService;->destroyed:Z""",
        """    .line 147
    iput-boolean v1, p0, Lnet/prototux/aare/service/ProjectionService;->destroyed:Z

    iget-object v0, p0, Lnet/prototux/aare/service/ProjectionService;->wirelessJob:Lkotlinx/coroutines/Job;

    if-eqz v0, :cond_vp_d_wa0

    invoke-interface {v0}, Lkotlinx/coroutines/Job;->isActive()Z

    move-result v0

    goto :goto_vp_d_wa

    :cond_vp_d_wa0
    const/4 v0, 0x0

    :goto_vp_d_wa
    iget-object v2, p0, Lnet/prototux/aare/service/ProjectionService;->session:Lnet/prototux/aare/car/CarSession;

    if-eqz v2, :cond_vp_d_hs0

    const/4 v2, 0x1

    goto :goto_vp_d_hs

    :cond_vp_d_hs0
    const/4 v2, 0x0

    :goto_vp_d_hs
    invoke-static {v0, v2}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logServiceDestroyed(ZZ)V""",
        "ProjectionService.onDestroy log",
    )

    ps = replace_once(
        ps,
        """.method private final stopEverything()V
    .registers 3

    .line 795
    iget-object v0, p0, Lnet/prototux/aare/service/ProjectionService;->usbWait:Ljava/lang/Runnable;""",
        """.method private final stopEverything()V
    .registers 3

    iget-object v0, p0, Lnet/prototux/aare/service/ProjectionService;->wirelessJob:Lkotlinx/coroutines/Job;

    if-eqz v0, :cond_vp_s_wa0

    invoke-interface {v0}, Lkotlinx/coroutines/Job;->isActive()Z

    move-result v0

    goto :goto_vp_s_wa

    :cond_vp_s_wa0
    const/4 v0, 0x0

    :goto_vp_s_wa
    iget-object v1, p0, Lnet/prototux/aare/service/ProjectionService;->session:Lnet/prototux/aare/car/CarSession;

    if-eqz v1, :cond_vp_s_hs0

    const/4 v1, 0x1

    goto :goto_vp_s_hs

    :cond_vp_s_hs0
    const/4 v1, 0x0

    :goto_vp_s_hs
    invoke-static {v0, v1}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logStopEverything(ZZ)V

    .line 795
    iget-object v0, p0, Lnet/prototux/aare/service/ProjectionService;->usbWait:Ljava/lang/Runnable;""",
        "ProjectionService.stopEverything log",
    )

    ps = replace_once(
        ps,
        """    const-string v6, "no location foreground type: "

    invoke-virtual {v2, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v0, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I""",
        """    const-string v6, "no location foreground type: "

    invoke-virtual {v2, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v0, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logStage(Ljava/lang/String;)V""",
        "ProjectionService.goForeground location DiagLog",
    )

    ps = replace_once(
        ps,
        """    const-string v1, "no microphone foreground type: "

    invoke-virtual {p1, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v0, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I""",
        """    const-string v1, "no microphone foreground type: "

    invoke-virtual {p1, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v0, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logStage(Ljava/lang/String;)V""",
        "ProjectionService.goForeground microphone DiagLog",
    )

    ps = replace_once(
        ps,
        """    invoke-virtual {v2}, Lnet/prototux/aare/transport/wireless/WirelessConnector;->missingPermissions()Ljava/util/List;

    move-result-object v0

    check-cast v0, Ljava/util/Collection;

    invoke-interface {v0}, Ljava/util/Collection;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_4a

    invoke-direct {p0}, Lnet/prototux/aare/service/ProjectionService;->scheduleIdleStop()V

    return-void""",
        """    invoke-virtual {v2}, Lnet/prototux/aare/transport/wireless/WirelessConnector;->missingPermissions()Ljava/util/List;

    move-result-object v0

    move-object v3, v0

    check-cast v3, Ljava/util/Collection;

    invoke-interface {v3}, Ljava/util/Collection;->isEmpty()Z

    move-result v3

    if-nez v3, :cond_4a

    new-instance v1, Ljava/lang/StringBuilder;

    const-string/jumbo v3, "wireless: probe missing permissions "

    invoke-direct {v1, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-direct {p0, v0}, Lnet/prototux/aare/service/ProjectionService;->log(Ljava/lang/String;)V

    invoke-direct {p0}, Lnet/prototux/aare/service/ProjectionService;->scheduleIdleStop()V

    return-void""",
        "ProjectionService.probeConnectedWireless missing perms log",
    )

    open(ps_path, "w", encoding="utf-8").write(ps)
    print("    * Patched ProjectionService.smali: lifecycle + FGS + probe permission DiagLog")

    # 2. ProjectionService$connectWireless$4.smali:
    #    - Log CancellationException before rethrowing
    #    - Log Exception with class name + root cause
    #    - Catch & log fatal Throwable (Error) before rethrowing
    cw_path = os.path.join(smali4_dir, "net", "prototux", "aare", "service", "ProjectionService$connectWireless$4.smali")
    cw = open(cw_path, "r", encoding="utf-8").read()

    cw = replace_once(
        cw,
        """    .catch Ljava/util/concurrent/CancellationException; {:try_start_2c .. :try_end_2f} :catch_156
    .catch Ljava/lang/Exception; {:try_start_2c .. :try_end_2f} :catch_7b""",
        """    .catch Ljava/util/concurrent/CancellationException; {:try_start_2c .. :try_end_2f} :catch_156
    .catch Ljava/lang/Exception; {:try_start_2c .. :try_end_2f} :catch_7b
    .catchall {:try_start_2c .. :try_end_2f} :catchall_vp_fatal""",
        "connectWireless$4 catchall 1",
    )

    cw = replace_once(
        cw,
        """    .catch Ljava/util/concurrent/CancellationException; {:try_start_4e .. :try_end_7a} :catch_156
    .catch Ljava/lang/Exception; {:try_start_4e .. :try_end_7a} :catch_7b""",
        """    .catch Ljava/util/concurrent/CancellationException; {:try_start_4e .. :try_end_7a} :catch_156
    .catch Ljava/lang/Exception; {:try_start_4e .. :try_end_7a} :catch_7b
    .catchall {:try_start_4e .. :try_end_7a} :catchall_vp_fatal""",
        "connectWireless$4 catchall 2",
    )

    cw = replace_once(
        cw,
        """    # invokes: Lnet/prototux/aare/service/ProjectionService;->log(Ljava/lang/String;)V
    invoke-static {v8, v9}, Lnet/prototux/aare/service/ProjectionService;->access$log(Lnet/prototux/aare/service/ProjectionService;Ljava/lang/String;)V""",
        """    const-string/jumbo v8, "wireless: "

    invoke-static {v8, v0}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logThrowable(Ljava/lang/String;Ljava/lang/Throwable;)V""",
        "connectWireless$4 detailed exception log",
    )

    cw = replace_once(
        cw,
        """    :catch_156
    move-exception v0

    .line 241
    throw v0""",
        """    :catchall_vp_fatal
    move-exception v0

    const-string/jumbo v2, "wireless: fatal "

    invoke-static {v2, v0}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logThrowable(Ljava/lang/String;Ljava/lang/Throwable;)V

    throw v0

    :catch_156
    move-exception v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logCancelled(Ljava/lang/Throwable;)V

    .line 241
    throw v0""",
        "connectWireless$4 cancellation + fatal log",
    )

    open(cw_path, "w", encoding="utf-8").write(cw)
    print("    * Patched ProjectionService$connectWireless$4.smali: cancellation + error + fatal logging")

    # 3. WirelessConnector.smali: log connect thread throwable
    wc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "transport", "wireless", "WirelessConnector.smali")
    wc = open(wc_path, "r", encoding="utf-8").read()
    wc = replace_once(
        wc,
        """    :catchall_8
    move-exception p1

    .line 116
    invoke-interface {p0, p1}, Lkotlinx/coroutines/CompletableDeferred;->completeExceptionally(Ljava/lang/Throwable;)Z""",
        """    :catchall_8
    move-exception p1

    const-string/jumbo v0, "wireless: connect thread error: "

    invoke-static {v0, p1}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logThrowable(Ljava/lang/String;Ljava/lang/Throwable;)V

    .line 116
    invoke-interface {p0, p1}, Lkotlinx/coroutines/CompletableDeferred;->completeExceptionally(Ljava/lang/Throwable;)Z""",
        "WirelessConnector connect$lambda$0 error log",
    )
    # Bump .registers from 2 to 3 in connect$lambda$0
    wc = replace_once(
        wc,
        """.method static final connect$lambda$0(Lkotlinx/coroutines/CompletableDeferred;Lnet/prototux/aare/transport/wireless/WirelessConnector$Attempt;)Lkotlin/Unit;
    .registers 2""",
        """.method static final connect$lambda$0(Lkotlinx/coroutines/CompletableDeferred;Lnet/prototux/aare/transport/wireless/WirelessConnector$Attempt;)Lkotlin/Unit;
    .registers 3""",
        "WirelessConnector connect$lambda$0 registers",
    )
    open(wc_path, "w", encoding="utf-8").write(wc)
    print("    * Patched WirelessConnector.smali: connect thread throwable log")

    # 4. WirelessConnector$Attempt.smali:
    #    - Port TPlayAuto 2.0.7 AA_UUID_REVERSED + insecure RFCOMM fallback
    #    - Log bootstrap thread throwable & entry
    wa_path = os.path.join(smali4_dir, "net", "prototux", "aare", "transport", "wireless", "WirelessConnector$Attempt.smali")
    wa = open(wa_path, "r", encoding="utf-8").read()

    wa = replace_once(
        wa,
        """    .line 208
    iget-object v2, p0, Lnet/prototux/aare/transport/wireless/WirelessConnector$Attempt;->device:Landroid/bluetooth/BluetoothDevice;

    sget-object v3, Lnet/prototux/aare/transport/wireless/WirelessConnector;->Companion:Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;

    invoke-virtual {v3}, Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;->getAA_UUID()Ljava/util/UUID;

    move-result-object v3

    invoke-virtual {v2, v3}, Landroid/bluetooth/BluetoothDevice;->createRfcommSocketToServiceRecord(Ljava/util/UUID;)Landroid/bluetooth/BluetoothSocket;

    move-result-object v2""",
        """    .line 208
    iget-object v2, p0, Lnet/prototux/aare/transport/wireless/WirelessConnector$Attempt;->device:Landroid/bluetooth/BluetoothDevice;

    sget-object v3, Lnet/prototux/aare/transport/wireless/WirelessConnector;->Companion:Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;

    invoke-virtual {v3}, Lnet/prototux/aare/transport/wireless/WirelessConnector$Companion;->getAA_UUID()Ljava/util/UUID;

    move-result-object v3

    invoke-static {}, Lnet/prototux/aare/transport/wireless/WirelessConnector;->access$getAA_UUID_REVERSED$cp()Ljava/util/UUID;

    move-result-object v4

    invoke-static {v2, v3, v4, v0}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->createRfcommSocket(Landroid/bluetooth/BluetoothDevice;Ljava/util/UUID;Ljava/util/UUID;I)Landroid/bluetooth/BluetoothSocket;

    move-result-object v2""",
        "WirelessConnector$Attempt.openRfcomm UUID_REVERSED + insecure fallback",
    )

    wa = replace_once(
        wa,
        """    :catchall_e
    move-exception p0

    .line 241
    invoke-virtual {p2, p0}, Ljava/util/concurrent/CompletableFuture;->completeExceptionally(Ljava/lang/Throwable;)Z""",
        """    :catchall_e
    move-exception p0

    const-string/jumbo p1, "wireless: bootstrap thread error: "

    invoke-static {p1, p0}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logThrowable(Ljava/lang/String;Ljava/lang/Throwable;)V

    .line 241
    invoke-virtual {p2, p0}, Ljava/util/concurrent/CompletableFuture;->completeExceptionally(Ljava/lang/Throwable;)Z""",
        "WirelessConnector$Attempt.bootstrap$lambda$0 error log",
    )

    wa = replace_once(
        wa,
        """    invoke-static/range {v2 .. v9}, Lkotlin/concurrent/ThreadsKt;->thread$default(ZZLjava/lang/ClassLoader;Ljava/lang/String;ILkotlin/jvm/functions/Function0;ILjava/lang/Object;)Ljava/lang/Thread;

    .line 247
    :try_start_49""",
        """    invoke-static/range {v2 .. v9}, Lkotlin/concurrent/ThreadsKt;->thread$default(ZZLjava/lang/ClassLoader;Ljava/lang/String;ILkotlin/jvm/functions/Function0;ILjava/lang/Object;)Ljava/lang/Thread;

    const-string/jumbo p1, "wireless: waiting for WPP bootstrap handshake"

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayWirelessHelper;->logStage(Ljava/lang/String;)V

    .line 247
    :try_start_49""",
        "WirelessConnector$Attempt.bootstrap entry log",
    )
    open(wa_path, "w", encoding="utf-8").write(wa)
    print("    * Patched WirelessConnector$Attempt.smali: insecure RFCOMM + AA_UUID_REVERSED + bootstrap logging")

    # 5. WirelessBootstrap.smali: promote WPP frame RX/TX logs ("<-" / "->") from d() to i() so connection.log shows them
    wb_path = os.path.join(smali4_dir, "net", "prototux", "aare", "aap", "wireless", "WirelessBootstrap.smali")
    wb = open(wb_path, "r", encoding="utf-8").read()

    wb = replace_once(
        wb,
        """    const-string/jumbo v3, "wireless: <- "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    invoke-interface {v1, v2}, Lnet/prototux/aare/aap/AapLog;->d(Ljava/lang/String;)V""",
        """    const-string/jumbo v3, "wireless: <- "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    invoke-interface {v1, v2}, Lnet/prototux/aare/aap/AapLog;->i(Ljava/lang/String;)V""",
        "WirelessBootstrap promote RX log to DiagLog",
    )

    wb = replace_once(
        wb,
        """    const-string v3, " B)"

    invoke-virtual {v0, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-interface {v2, v0}, Lnet/prototux/aare/aap/AapLog;->d(Ljava/lang/String;)V""",
        """    const-string v3, " B)"

    invoke-virtual {v0, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-interface {v2, v0}, Lnet/prototux/aare/aap/AapLog;->i(Ljava/lang/String;)V""",
        "WirelessBootstrap promote TX log to DiagLog",
    )
    open(wb_path, "w", encoding="utf-8").write(wb)
    print("    * Patched WirelessBootstrap.smali: WPP RX/TX frames promoted to DiagLog")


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

    print("[*] Compiling & injecting VIP 3 + YT App PiP + Wireless helpers...")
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

    # Bind native "Đổi app" lambda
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

    # Floating overlay bar ([⇄ Đổi app] [▶ YT] [⤢/⤡]) on Frame 2
    t3 = replace_once(
        t3,
        """    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        """    move-object/from16 v10, p2

    invoke-interface {v10, v2, v5, v3}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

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

    # Overlay BOTH floating swipe-only dock handle (260dp x 28dp, dynamic bottom padding: 58dp above dock when shown / 0dp when hidden!)
    # AND global persistent YouTube App PiP on root Box!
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
    # Floating swipe-only dock grab handle at BottomCenter with dynamic bottom padding (58dp shown / 0dp hidden)
    # Placed ABOVE Android 15 bottom gesture nav bar when dock is visible, 0dp stolen from Map/Car!
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->dockPillFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v15

    sget-object v16, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v16, Landroidx/compose/ui/Modifier;

    sget-object v17, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual/range {v17 .. v17}, Landroidx/compose/ui/Alignment$Companion;->getBottomCenter()Landroidx/compose/ui/Alignment;

    move-result-object v17

    sget-object v18, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;

    check-cast v18, Landroidx/compose/foundation/layout/BoxScope;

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

    move-object/from16 v18, v5

    const/16 v19, 0x186

    const/16 v20, 0x0

    invoke-static/range {v15 .. v20}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    # Floating persistent YouTube App PiP overlay (promotes to WindowManager when permission granted)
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
        "VIP3 floating swipe-only dock handle (dynamic bottom pad) and persistent YouTube App PiP overlay",
    )

    open(p3, "w", encoding="utf-8").write(t3)
    print("    * Patched DashVipGarage3Kt.smali: 260x28dp swipe handle above dock (58dp shown / 0dp hidden) + YT App PiP")

    print("[*] Applying wireless Android Auto fixes & diagnostics...")
    patch_wireless(smali4_dir)

    # Sync version constants to 1.1.21 (0x2789)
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

    print("[*] Updating AndroidManifest.xml (SYSTEM_ALERT_WINDOW, supportsPictureInPicture, YouTube queries, 1.1.21)...")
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
    mf = replace_once(
        mf,
        '    <uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>',
        '    <uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>\n    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW"/>',
        "Add SYSTEM_ALERT_WINDOW permission",
    )
    mf = replace_once(
        mf,
        'android:name="net.prototux.aare.ui.CarPreviewActivity"',
        'android:name="net.prototux.aare.ui.CarPreviewActivity" android:supportsPictureInPicture="true"',
        "Add supportsPictureInPicture on CarPreviewActivity",
    )
    mf = replace_once(
        mf,
        '        <package android:name="com.chisadin.wazemod"/>',
        """        <package android:name="com.chisadin.wazemod"/>
        <package android:name="com.google.android.youtube"/>
        <package android:name="app.revanced.android.youtube"/>
        <package android:name="app.rvx.android.youtube"/>
        <package android:name="com.vanced.android.youtube"/>
        <package android:name="com.google.android.apps.youtube.music"/>""",
        "Add YouTube package queries",
    )
    open(mf_path, "w", encoding="utf-8").write(mf)

    rebuilt_meta = os.path.join(WORK_DIR, "meta_rebuilt.apk")
    run_step([APKTOOL_CMD, "b", manifest_dir, "-o", rebuilt_meta], "apktool b")
    with zipfile.ZipFile(rebuilt_meta, "r") as z:
        new_manifest_bin = z.read("AndroidManifest.xml")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.21_VIP.apk...")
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
