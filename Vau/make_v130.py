import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.2.2_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.3.0_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v130_run")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")

JAVAC_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\javac.exe"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
D8_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\d8.bat"
APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.2.2"
NEW_VER_NAME = "1.3.0"
OLD_VER_CODE = 10202
NEW_VER_CODE = 10300
OLD_VER_CODE_HEX = "0x27da"
NEW_VER_CODE_HEX = "0x283c"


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


def remove_crash_reporter_and_github_log(smali4_dir):
    aare = os.path.join(smali4_dir, "net", "prototux", "aare")
    to_delete = [
        os.path.join(aare, "account", "CrashReporter.smali"),
        os.path.join(aare, "account", "CrashReporter$$ExternalSyntheticLambda0.smali"),
        os.path.join(aare, "account", "Account$uploadLog$1.smali"),
        os.path.join(aare, "account", "Account$uploadLog$2.smali"),
    ]
    deleted_cnt = 0
    for fp in to_delete:
        if os.path.exists(fp):
            os.remove(fp)
            deleted_cnt += 1

    # Remove CrashReporter.sendPending() in Account.smali
    p_acc = os.path.join(aare, "account", "Account.smali")
    acc = open(p_acc, "r", encoding="utf-8").read()
    acc = replace_once(
        acc,
        """    .line 351
    sget-object v0, Lnet/prototux/aare/account/CrashReporter;->INSTANCE:Lnet/prototux/aare/account/CrashReporter;

    new-instance v4, Lnet/prototux/aare/account/Account$$ExternalSyntheticLambda2;

    invoke-direct {v4, v2}, Lnet/prototux/aare/account/Account$$ExternalSyntheticLambda2;-><init>(Landroid/content/Context;)V

    invoke-virtual {v0, v2, v4}, Lnet/prototux/aare/account/CrashReporter;->sendPending(Landroid/content/Context;Lkotlin/jvm/functions/Function2;)V

""",
        "",
        "Account.apply remove CrashReporter.sendPending",
    )
    open(p_acc, "w", encoding="utf-8").write(acc)

    # Remove CrashReporter.install() in MainActivity.smali
    p_main = os.path.join(aare, "ui", "MainActivity.smali")
    main_txt = open(p_main, "r", encoding="utf-8").read()
    main_txt = replace_once(
        main_txt,
        """    .line 188
    sget-object p1, Lnet/prototux/aare/account/CrashReporter;->INSTANCE:Lnet/prototux/aare/account/CrashReporter;

    invoke-virtual {p1, v1}, Lnet/prototux/aare/account/CrashReporter;->install(Landroid/content/Context;)V

""",
        "",
        "MainActivity.onCreate remove CrashReporter.install",
    )
    open(p_main, "w", encoding="utf-8").write(main_txt)

    # Remove CrashReporter.install() in ProjectionService.smali
    p_ps = os.path.join(aare, "service", "ProjectionService.smali")
    ps_txt = open(p_ps, "r", encoding="utf-8").read()
    ps_txt = replace_once(
        ps_txt,
        """    .line 119
    sget-object v0, Lnet/prototux/aare/account/CrashReporter;->INSTANCE:Lnet/prototux/aare/account/CrashReporter;

    move-object v1, p0

    check-cast v1, Landroid/content/Context;

    invoke-virtual {v0, v1}, Lnet/prototux/aare/account/CrashReporter;->install(Landroid/content/Context;)V""",
        """    .line 119
    move-object v1, p0

    check-cast v1, Landroid/content/Context;""",
        "ProjectionService.onCreate remove CrashReporter.install",
    )
    open(p_ps, "w", encoding="utf-8").write(ps_txt)

    # Neutralize SendLogDialog call to Account.uploadLog
    p_sl = os.path.join(aare, "ui", "AccountScreensKt$SendLogDialog$1$1$1$1.smali")
    if os.path.exists(p_sl):
        sl = open(p_sl, "r", encoding="utf-8").read()
        sl = replace_once(
            sl,
            "    invoke-virtual {v1, v3, v4, v5}, Lnet/prototux/aare/account/Account;->uploadLog(Landroid/content/Context;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;",
            '    const-string v1, "DA_GO_GUI_LOG"',
            "SendLogDialog disable uploadLog call",
        )
        open(p_sl, "w", encoding="utf-8").write(sl)

    print(f"    * Removed {deleted_cnt} CrashReporter/uploadLog smali files & cleaned all call sites")


def compile_and_inject_new_helpers(smali4_dir):
    cls_dir = os.path.join(WORK_DIR, "new_cls")
    dex_dir = os.path.join(WORK_DIR, "new_dex")
    s_dir = os.path.join(WORK_DIR, "new_smali")
    os.makedirs(cls_dir, exist_ok=True)
    os.makedirs(dex_dir, exist_ok=True)

    srcs = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlaySafety.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "ui", "VoiceWakeActivity.java"),
    ]
    run_step(
        [JAVAC_EXE, "-encoding", "UTF-8", "--release", "8", "-cp", ANDROID_JAR, "-d", cls_dir] + srcs,
        "javac helpers",
    )
    class_files = []
    for dp, _, fns in os.walk(cls_dir):
        for fn in fns:
            if fn.endswith(".class"):
                class_files.append(os.path.join(dp, fn))
    run_step([D8_BAT, "--min-api", "26", "--output", dex_dir] + class_files, "d8 helpers")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes.dex"), "-o", s_dir], "baksmali helpers")

    copied = 0
    for dp, _, fns in os.walk(s_dir):
        for fn in fns:
            if fn.endswith(".smali"):
                src_fp = os.path.join(dp, fn)
                rel = os.path.relpath(src_fp, s_dir)
                dst_fp = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst_fp), exist_ok=True)
                shutil.copy2(src_fp, dst_fp)
                copied += 1
    print(f"    * Compiled & injected {copied} smali files (VauPlaySafety + VoiceWakeActivity)")


def hook_car_preview_lockscreen(smali4_dir):
    p_cp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "CarPreviewActivity.smali")
    cp = open(p_cp, "r", encoding="utf-8").read()
    cp = replace_once(
        cp,
        """    .line 32
    invoke-virtual {p0}, Lnet/prototux/aare/ui/CarPreviewActivity;->getWindow()Landroid/view/Window;

    move-result-object p1

    const/16 v1, 0x80

    invoke-virtual {p1, v1}, Landroid/view/Window;->addFlags(I)V""",
        """    .line 32
    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlaySafety;->applyShowWhenLocked(Landroid/app/Activity;)V

    invoke-virtual {p0}, Lnet/prototux/aare/ui/CarPreviewActivity;->getWindow()Landroid/view/Window;

    move-result-object p1

    const/16 v1, 0x80

    invoke-virtual {p1, v1}, Landroid/view/Window;->addFlags(I)V""",
        "CarPreviewActivity applyShowWhenLocked",
    )
    open(p_cp, "w", encoding="utf-8").write(cp)
    print("    * Hooked VauPlaySafety.applyShowWhenLocked into CarPreviewActivity")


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

    print("[*] Extracting & disassembling classes4.dex from v1.2.2...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    remove_crash_reporter_and_github_log(smali4_dir)
    compile_and_inject_new_helpers(smali4_dir)
    hook_car_preview_lockscreen(smali4_dir)
    sync_version(smali4_dir)

    print("[*] Assembling & verifying classes4.dex...")
    out_dex = os.path.join(WORK_DIR, "classes4.dex")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", out_dex], "smali")
    run_step([DEXDUMP_EXE, "-c", out_dex], "dexdump verify")

    print(f"[*] Updating AndroidManifest.xml (version {NEW_VER_NAME} + VoiceWakeActivity)...")
    dec_dir = os.path.join(WORK_DIR, "decoded_res")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool d")

    # Add VoiceWakeActivity (ported from TPlay 2.1.8 Full, NO TPlay Lite)
    mf_path = os.path.join(dec_dir, "AndroidManifest.xml")
    mf = open(mf_path, "r", encoding="utf-8").read()
    assert "net.prototux.aare.lite" not in mf, "Unexpected TPlay Lite component in manifest!"
    if "net.prototux.aare.ui.VoiceWakeActivity" not in mf:
        anchor = '<activity android:excludeFromRecents="true" android:exported="false" android:launchMode="singleTask" android:name="net.prototux.aare.ui.PhoneBlackoutActivity" android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"/>'
        add_act = (
            anchor
            + '\n        <activity android:excludeFromRecents="true" android:exported="true" '
            + 'android:name="net.prototux.aare.ui.VoiceWakeActivity" android:noHistory="true" '
            + 'android:showWhenLocked="true" android:taskAffinity="" '
            + 'android:theme="@android:style/Theme.Translucent.NoTitleBar" android:turnScreenOn="true"/>'
        )
        mf = replace_once(mf, anchor, add_act, "Manifest add VoiceWakeActivity")
        open(mf_path, "w", encoding="utf-8").write(mf)

    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*[^\s]+", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    res_apk = os.path.join(WORK_DIR, "res_updated.apk")
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", res_apk], "apktool b")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.3.0_VIP.apk...")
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
