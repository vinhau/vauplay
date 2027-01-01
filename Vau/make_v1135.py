import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.34_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.35_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1135_run")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.34"
OLD_VER_CODE_HEX = hex(10134)
NEW_VER_NAME = "1.1.35"
NEW_VER_CODE = 10135
NEW_VER_CODE_HEX = hex(NEW_VER_CODE)

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
AAPT2_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"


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


def main():
    t0 = time.time()
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("[*] Extracting & disassembling classes4.dex from v1.1.34...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    # 1) Fix "Doi app" crash (VoiceCommandParser.<clinit> NPE on Pair.component1()):
    #    (a) v18 was clobbered by const-string v18 in navPrefixes/musicPrefixes.
    #    (b) aliases array was allocated with 0x12 (18) slots, filled 0..13 then skipped 14 (0xe)
    #        and jumped to 15..17, leaving aliases[14] == null when SplitScreenKt/AppDrawer
    #        initialized VoiceCommandParser. Fix array length to 0x11 (17) and indices 0xe..0x10.
    vp_path = os.path.join(smali4_dir, "net", "prototux", "aare", "voice", "VoiceCommandParser.smali")
    vp = open(vp_path, "r", encoding="utf-8").read()
    vp = replace_once(
        vp,
        """.method static constructor <clinit>()V
    .registers 19""",
        """.method static constructor <clinit>()V
    .registers 20""",
        "VoiceCommandParser.<clinit> .registers 19 -> 20",
    )
    for txt_str in ("chi duong ", "dan duong ", "tim duong ", "tim nhac ", "tim bai hat ", "tim bai "):
        vp = replace_once(
            vp,
            f'    const-string v18, "{txt_str}"\n\n    aput-object v18, v1, v2',
            f'    const-string v19, "{txt_str}"\n\n    aput-object v19, v1, v2',
            f"VoiceCommandParser use v19 for {txt_str}",
        )
    vp = replace_once(
        vp,
        """    .line 92
    const/16 v1, 0x12

    new-array v0, v1, [Lkotlin/Pair;""",
        """    .line 92
    const/16 v1, 0x11

    new-array v0, v1, [Lkotlin/Pair;""",
        "VoiceCommandParser aliases size 0x12 -> 0x11",
    )
    vp = replace_once(
        vp,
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
        """    const-string v1, "spotify"

    const-string v2, "com.spotify.music"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xe

    aput-object v1, v0, v2

    const-string/jumbo v1, "youtubemorphe"

    const-string v2, "app.morphe.android.youtube"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xf

    aput-object v1, v0, v2

    const-string v1, "morphe"

    const-string v2, "app.morphe.android.youtube"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0x10

    aput-object v1, v0, v2""",
        "VoiceCommandParser aliases indices 0xe..0x10 contiguous",
    )
    open(vp_path, "w", encoding="utf-8").write(vp)
    print("    * Fixed VoiceCommandParser.<clinit> Pair NPE (Change App / SplitScreen crash)")

    # 2) Default Android Auto connection -> open Dashboard Launcher (CarScreen$Dashboard),
    #    do NOT auto-switch to SplitScreen from getSplitHome() / getLastOnSplitScreen().
    cr_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarRuntime.smali")
    cr = open(cr_path, "r", encoding="utf-8").read()
    cr = replace_once(
        cr,
        """    .line 572
    iput-boolean v6, v1, Lnet/prototux/aare/host/CarRuntime;->homeShown:Z

    .line 573
    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getSplitHome()Z

    move-result v0

    if-nez v0, :cond_41e

    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getLastOnSplitScreen()Z

    move-result v0

    if-eqz v0, :cond_45b""",
        """    .line 572
    iput-boolean v6, v1, Lnet/prototux/aare/host/CarRuntime;->homeShown:Z

    goto :cond_45b

    .line 573
    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getSplitHome()Z

    move-result v0

    if-nez v0, :cond_41e

    iget-object v0, v1, Lnet/prototux/aare/host/CarRuntime;->settings:Lnet/prototux/aare/Settings;

    invoke-virtual {v0}, Lnet/prototux/aare/Settings;->getLastOnSplitScreen()Z

    move-result v0

    if-eqz v0, :cond_45b""",
        "CarRuntime default to CarScreen$Dashboard on AA connect",
    )
    open(cr_path, "w", encoding="utf-8").write(cr)
    print("    * Patched CarRuntime: default to Dashboard launcher on Android Auto connect")

    # 3) Fix yellow/amber tint in Night Mode (NightThemeKt + CarAccentKt fallback):
    #    NightTheme previously tinted the whole UI + app icons with CarAccents.AMBER (0xffffb000).
    #    Switch NightTheme to cool BLUE accent and disable monochrome icon tinting (tintIcons=0).
    nt_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "theme", "NightThemeKt.smali")
    nt = open(nt_path, "r", encoding="utf-8").read()
    assert nt.count("CarAccents;->getAMBER()") == 2
    nt = nt.replace("CarAccents;->getAMBER()", "CarAccents;->getBLUE()")
    nt = replace_once(
        nt,
        """    const/4 v15, 0x0

    const/16 v16, 0x1

    const/16 v17, 0x0""",
        """    const/4 v15, 0x0

    const/16 v16, 0x0

    const/16 v17, 0x0""",
        "NightThemeKt tintIcons 1 -> 0",
    )
    open(nt_path, "w", encoding="utf-8").write(nt)

    ca_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "theme", "CarAccentKt.smali")
    ca = open(ca_path, "r", encoding="utf-8").read()
    ca = replace_once(
        ca,
        """    sget-object v0, Lnet/prototux/aare/ui/theme/CarAccents;->INSTANCE:Lnet/prototux/aare/ui/theme/CarAccents;

    invoke-virtual {v0}, Lnet/prototux/aare/ui/theme/CarAccents;->getAMBER()Lnet/prototux/aare/ui/theme/CarAccent;""",
        """    sget-object v0, Lnet/prototux/aare/ui/theme/CarAccents;->INSTANCE:Lnet/prototux/aare/ui/theme/CarAccents;

    invoke-virtual {v0}, Lnet/prototux/aare/ui/theme/CarAccents;->getBLUE()Lnet/prototux/aare/ui/theme/CarAccent;""",
        "CarAccentKt fallback AMBER -> BLUE",
    )
    open(ca_path, "w", encoding="utf-8").write(ca)
    print("    * Fixed NightThemeKt & CarAccentKt: removed yellow AMBER tint & icon filter")

    # 4) Sync version constants to 1.1.35 (10135)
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

    print("[*] Updating AndroidManifest.xml (version 1.1.35)...")
    manifest_dir = os.path.join(WORK_DIR, "apk_meta")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", manifest_dir], "apktool d")

    yml_path = os.path.join(manifest_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, y1 = re.subn(r"versionCode:\s*['\"]?\d+['\"]?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, y2 = re.subn(r"versionName:\s*['\"]?[^'\"\r\n]+['\"]?", f"versionName: {NEW_VER_NAME}", yml)
    assert y1 == 1 and y2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)

    rebuilt_meta = os.path.join(WORK_DIR, "meta_rebuilt.apk")
    run_step([APKTOOL_CMD, "b", manifest_dir, "-o", rebuilt_meta], "apktool b")
    with zipfile.ZipFile(rebuilt_meta, "r") as z:
        new_manifest_bin = z.read("AndroidManifest.xml")

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.35_VIP.apk...")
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
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 27, 0, 0, 0))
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
