import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.39_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.0_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v120_run")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
V1136_VAUPLAY_DIR = os.path.join(BASE_DIR, "build_v1136_run", "smali4", "net", "prototux", "aare", "vauplay")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.39"
OLD_VER_CODE_HEX = hex(10139)
NEW_VER_NAME = "1.2.0"
NEW_VER_CODE = 10200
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
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"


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
        raise RuntimeError(f"Expected 1 occurrence of {label}, found {cnt}")
    return text.replace(old, new, 1)


def compile_wakeword_helper(smali4_dir):
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    stub_files = [
        os.path.join(STUBS_SRC, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(STUBS_SRC, "net", "prototux", "aare", "host", "CarRuntime.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    wake_java = os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWakeWord.java")
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, wake_java],
        "javac VauPlayWakeWord",
    )

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step(
        [D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files],
        "d8 VauPlayWakeWord",
    )
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali VauPlayWakeWord")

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
    print(f"    * Compiled & injected {copied} VauPlayWakeWord smali files")


def restore_volume_blockers(smali4_dir):
    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    blockers = [
        "VauPlayVolumeBarFinalBlocker.smali",
        "VauPlayVolumeBarFinalBlocker$1.smali",
        "VauPlayVolumeScrimBlocker.smali",
        "VauPlayVolumeScrimBlocker$1.smali",
    ]
    for fn in blockers:
        src = os.path.join(V1136_VAUPLAY_DIR, fn)
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing blocker smali in v1136 build: {src}")
        shutil.copy2(src, os.path.join(vp_dir, fn))
    print(f"    * Restored {len(blockers)} missing Volume touch-blocker smali files (fixes Speaker crash)")


def patch_dash_map_dual_dial(smali4_dir):
    dd_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dd = open(dd_path, "r", encoding="utf-8").read()

    # 1a) Left Media pill weight: 1.05f -> 1.0f so left & right spacer balance symmetrically around center Action pill
    dd = replace_once(
        dd,
        """    const v19, 0x3f866666    # 1.05f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default""",
        """    const/high16 v19, 0x3f800000    # 1.0f

    const/16 v20, 0x0

    .line 269
    invoke-static/range {v17 .. v22}, Landroidx/compose/foundation/layout/RowScope;->weight$default""",
        "Left Media pill symmetric weight 1.0f",
    )

    # 1b) Remove Middle Dock pill (.line 338 .. end of InfoChips Row at .line 975 before .line 363)
    mid_start = """    .line 338
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    move-object/from16 v18, v2

    check-cast v18, Landroidx/compose/ui/Modifier;

    const/16 v21, 0x2

    const/16 v22, 0x0

    const/high16 v19, 0x3fa00000    # 1.25f"""
    mid_end = """    .line 363
    sget-object v6, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    i1 = dd.index(mid_start)
    i2 = dd.index(mid_end, i1)
    restore_mid_regs = (
        "    move-wide/from16 v26, v40\n\n"
        "    move-wide/from16 v2, v23\n\n"
        "    move-object/from16 v5, v60\n\n"
        "    const-string v6, \"C101@5233L9:Row.kt#2w3rfo\"\n\n"
        "    move-object/from16 v45, v6\n\n"
        "    const/16 v62, 0x1\n\n"
    )
    dd = dd[:i1] + restore_mid_regs + dd[i2:]

    # 1c) Moderately enlarge Right Action pill padding (10->14dp) & spacing (8->9dp) and add balancing Spacer(weight=1.0f) after it
    dd = replace_once(
        dd,
        """    .line 1052
    invoke-static/range {v35 .. v35}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3""",
        """    .line 1052
    const/high16 v3, 0x41600000    # 14.0f

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v3""",
        "Action pill horizontal padding 14dp",
    )

    dd = replace_once(
        dd,
        """    .line 1053
    invoke-static/range {v34 .. v34}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6""",
        """    .line 1053
    const/high16 v6, 0x41100000    # 9.0f

    invoke-static {v6}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6""",
        "Action pill item spacing 9dp",
    )

    dd = replace_once(
        dd,
        """    .line 1054
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 259
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        """    .line 1054
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    const/high16 v6, 0x3f800000    # 1.0f

    const/4 v7, 0x0

    const/4 v8, 0x2

    const/4 v9, 0x0

    move-object/from16 v4, v47

    invoke-static/range {v4 .. v9}, Landroidx/compose/foundation/layout/RowScope;->weight$default(Landroidx/compose/foundation/layout/RowScope;Landroidx/compose/ui/Modifier;FZILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v4

    const/4 v5, 0x0

    invoke-static {v4, v15, v5}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    .line 259
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V""",
        "Add balancing right Spacer(weight=1.0f) to center Action pill",
    )

    # 1d) Moderately enlarge PodActionTile: 28dp -> 36dp tile, 20dp -> 22dp icon
    dd = replace_once(
        dd,
        """    const/high16 v4, 0x41e00000    # 28.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v4, 0x42100000    # 36.0f

    .line 1552
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "PodActionTile size 28dp -> 36dp",
    )
    dd = replace_once(
        dd,
        """    const/high16 v2, 0x41a00000    # 20.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        """    const/high16 v2, 0x41b00000    # 22.0f

    .line 1586
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F""",
        "PodActionTile icon size 20dp -> 22dp",
    )

    open(dd_path, "w", encoding="utf-8").write(dd)
    print("    * Patched DashMapDualDialKt.smali: removed center dock, centered & enlarged right dock")


def patch_wakeword_hooks(smali4_dir):
    # 3a) VoiceCommandParser.smali: add Hi Vau / Hey Vau / Oke Vau to politePrefixes
    vcp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "voice", "VoiceCommandParser.smali")
    vcp = open(vcp_path, "r", encoding="utf-8").read()
    vcp = replace_once(
        vcp,
        """    const/16 v0, 0xf

    .line 17
    new-array v1, v0, [Ljava/lang/String;""",
        """    const/16 v0, 0x18

    .line 17
    new-array v1, v0, [Ljava/lang/String;""",
        "VoiceCommandParser politePrefixes array size 15 -> 24",
    )
    vcp = replace_once(
        vcp,
        """    const-string v2, "giup em "

    move/from16 v17, v4

    const/16 v4, 0xe

    aput-object v2, v1, v4

    .line 16
    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const-string v2, "giup em "

    move/from16 v17, v4

    const/16 v4, 0xe

    aput-object v2, v1, v4

    const/16 v2, 0xf

    const-string v3, "hi vau "

    aput-object v3, v1, v2

    const/16 v2, 0x10

    const-string v3, "hai vau "

    aput-object v3, v1, v2

    const/16 v2, 0x11

    const-string v3, "hey vau "

    aput-object v3, v1, v2

    const/16 v2, 0x12

    const-string v3, "oke vau "

    aput-object v3, v1, v2

    const/16 v2, 0x13

    const-string v3, "ok vau "

    aput-object v3, v1, v2

    const/16 v2, 0x14

    const-string v3, "o ke vau "

    aput-object v3, v1, v2

    const/16 v2, 0x15

    const-string v3, "okay vau "

    aput-object v3, v1, v2

    const/16 v2, 0x16

    const-string v3, "hi vao "

    aput-object v3, v1, v2

    const/16 v2, 0x17

    const-string v3, "oke vao "

    aput-object v3, v1, v2

    .line 16
    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "VoiceCommandParser append Hi/Hey/Oke Vau politePrefixes",
    )
    open(vcp_path, "w", encoding="utf-8").write(vcp)

    # 3b) CarVoice.smali: notify VauPlayWakeWord.onAssistantActive(true/false) + add handleWakeCommand(String)
    cv_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(cv_path, "r", encoding="utf-8").read()
    cv = replace_once(
        cv,
        """    .line 59
    :cond_a
    invoke-direct {p0}, Lnet/prototux/aare/host/CarVoice;->recognitionService()Landroid/content/ComponentName;""",
        """    .line 59
    :cond_a
    const/4 v0, 0x1

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayWakeWord;->onAssistantActive(Z)V

    invoke-direct {p0}, Lnet/prototux/aare/host/CarVoice;->recognitionService()Landroid/content/ComponentName;""",
        "CarVoice.toggle pause wake-word listener",
    )
    cv = replace_once(
        cv,
        """    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Lnet/prototux/aare/ui/car/CarUiState;->setListening(Z)V

    return-void""",
        """    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Lnet/prototux/aare/ui/car/CarUiState;->setListening(Z)V

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayWakeWord;->onAssistantActive(Z)V

    return-void""",
        "CarVoice.release resume wake-word listener",
    )
    handle_wake_method = """
.method public final handleWakeCommand(Ljava/lang/String;)Z
    .registers 12

    const-string v0, "text"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    invoke-direct {p0}, Lnet/prototux/aare/host/CarVoice;->voiceApps()Ljava/util/List;

    move-result-object v0

    sget-object v1, Lnet/prototux/aare/voice/VoiceCommandParser;->INSTANCE:Lnet/prototux/aare/voice/VoiceCommandParser;

    invoke-virtual {v1, p1, v0}, Lnet/prototux/aare/voice/VoiceCommandParser;->parse(Ljava/lang/String;Ljava/util/List;)Ljava/util/List;

    move-result-object v0

    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z

    move-result v1

    if-eqz v1, :cond_exec

    const/4 v0, 0x0

    return v0

    :cond_exec
    const/4 v5, 0x0

    const-wide/16 v6, 0x0

    const/4 v8, 0x4

    const/4 v9, 0x0

    move-object v3, p0

    move-object v4, p1

    invoke-static/range {v3 .. v9}, Lnet/prototux/aare/host/CarVoice;->show$default(Lnet/prototux/aare/host/CarVoice;Ljava/lang/String;ZJILjava/lang/Object;)V

    iget-object v1, p0, Lnet/prototux/aare/host/CarVoice;->scope:Lkotlinx/coroutines/CoroutineScope;

    new-instance v2, Lnet/prototux/aare/host/CarVoice$listener$1$onResults$3;

    const/4 v3, 0x0

    invoke-direct {v2, v0, p1, p0, v3}, Lnet/prototux/aare/host/CarVoice$listener$1$onResults$3;-><init>(Ljava/util/List;Ljava/lang/String;Lnet/prototux/aare/host/CarVoice;Lkotlin/coroutines/Continuation;)V

    move-object v4, v2

    check-cast v4, Lkotlin/jvm/functions/Function2;

    const/4 v5, 0x3

    const/4 v6, 0x0

    const/4 v2, 0x0

    invoke-static/range {v1 .. v6}, Lkotlinx/coroutines/BuildersKt;->launch$default(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/CoroutineContext;Lkotlinx/coroutines/CoroutineStart;Lkotlin/jvm/functions/Function2;ILjava/lang/Object;)Lkotlinx/coroutines/Job;

    const/4 v0, 0x1

    return v0
.end method
"""
    cv = cv.rstrip() + "\n" + handle_wake_method
    open(cv_path, "w", encoding="utf-8").write(cv)

    # 3c) CarRuntime.smali: hook VauPlayWakeWord.start/stop & add wakeCommand(String)
    cr_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    cr = open(cr_path, "r", encoding="utf-8").read()
    cr = replace_once(
        cr,
        """    invoke-static/range {v9 .. v14}, Lkotlinx/coroutines/BuildersKt;->launch$default(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/CoroutineContext;Lkotlinx/coroutines/CoroutineStart;Lkotlin/jvm/functions/Function2;ILjava/lang/Object;)Lkotlinx/coroutines/Job;

    return-void
.end method

.method public startCarApp""",
        """    invoke-static/range {v9 .. v14}, Lkotlinx/coroutines/BuildersKt;->launch$default(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/CoroutineContext;Lkotlinx/coroutines/CoroutineStart;Lkotlin/jvm/functions/Function2;ILjava/lang/Object;)Lkotlinx/coroutines/Job;

    iget-object v1, v0, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-static {v1, v0}, Lnet/prototux/aare/vauplay/VauPlayWakeWord;->start(Landroid/content/Context;Lnet/prototux/aare/host/CarRuntime;)V

    return-void
.end method

.method public startCarApp""",
        "CarRuntime.start() launch VauPlayWakeWord",
    )
    cr = replace_once(
        cr,
        """    invoke-direct {p0}, Lnet/prototux/aare/host/CarRuntime;->getVoice()Lnet/prototux/aare/host/CarVoice;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarVoice;->close()V""",
        """    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayWakeWord;->stop(Lnet/prototux/aare/host/CarRuntime;)V

    invoke-direct {p0}, Lnet/prototux/aare/host/CarRuntime;->getVoice()Lnet/prototux/aare/host/CarVoice;

    move-result-object v0

    invoke-virtual {v0}, Lnet/prototux/aare/host/CarVoice;->close()V""",
        "CarRuntime.stop() stop VauPlayWakeWord",
    )
    wake_cmd_method = """
.method public final wakeCommand(Ljava/lang/String;)V
    .registers 3

    const-string v0, "text"

    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    invoke-direct {p0}, Lnet/prototux/aare/host/CarRuntime;->getVoice()Lnet/prototux/aare/host/CarVoice;

    move-result-object v0

    invoke-virtual {v0, p1}, Lnet/prototux/aare/host/CarVoice;->handleWakeCommand(Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_done

    invoke-virtual {p0}, Lnet/prototux/aare/host/CarRuntime;->assistant()V

    :cond_done
    return-void
.end method
"""
    cr = cr.rstrip() + "\n" + wake_cmd_method
    open(cr_path, "w", encoding="utf-8").write(cr)
    print("    * Hooked VauPlayWakeWord (Hi Vau / Hey Vau / Oke Vau) into CarRuntime, CarVoice & VoiceCommandParser")


def sync_version(smali4_dir):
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
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.1.39...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    patch_dash_map_dual_dial(smali4_dir)
    restore_volume_blockers(smali4_dir)
    compile_wakeword_helper(smali4_dir)
    patch_wakeword_hooks(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating AndroidManifest.xml (version {NEW_VER_NAME})...")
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

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.2.0_VIP.apk...")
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
