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
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.14_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.15_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1115")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
HAND_SMALI_DIR = os.path.join(BASE_DIR, "smali_mods")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

NEW_VER_NAME = "1.1.15"
NEW_VER_CODE = 10115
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


def compile_and_inject_gain(smali4_dir: str) -> None:
    stubs_cls = os.path.join(WORK_DIR, "stubs_cls")
    mods_cls = os.path.join(WORK_DIR, "mods_cls")
    mods_dex = os.path.join(WORK_DIR, "mods_dex")
    mods_smali = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_cls, mods_cls, mods_dex, mods_smali):
        os.makedirs(d, exist_ok=True)

    stub_files = [
        os.path.join(STUBS_SRC, "androidx", "compose", "runtime", "MutableState.java"),
        os.path.join(STUBS_SRC, "kotlin", "Pair.java"),
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function1.java"),
    ]
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files], "javac stubs")

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAudioGain.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayGainCallback.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_cls
    run_step([JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_cls, *mod_files], "javac VauPlayAudioGain")

    cls_files = [os.path.join(r, f) for r, _, fs in os.walk(mods_cls) for f in fs if f.endswith(".class")]
    run_step([D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_cls, "--output", mods_dex, *cls_files], "d8 VauPlayAudioGain")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex, "classes.dex"), "-o", mods_smali], "baksmali VauPlayAudioGain")

    for r, _, fs in os.walk(mods_smali):
        for f in fs:
            if f.endswith(".smali"):
                src = os.path.join(r, f)
                rel = os.path.relpath(src, mods_smali)
                dst = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                print(f"    + {rel}")

    sec_src = os.path.join(HAND_SMALI_DIR, "net", "prototux", "aare", "vauplay", "VauPlayGainSection.smali")
    sec_dst = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayGainSection.smali")
    shutil.copy2(sec_src, sec_dst)
    print("    + net\\prototux\\aare\\vauplay\\VauPlayGainSection.smali")


def patch_audio_gain_hooks(smali4_dir: str) -> None:
    # 1. CarAudioOut.loop(): apply VauPlayAudioGain on non-silent PCM-16 chunks (MEDIA / GUIDANCE only)
    p_ao = os.path.join(smali4_dir, "net", "prototux", "aare", "audio", "CarAudioOut.smali")
    t_ao = open(p_ao, "r", encoding="utf-8").read()
    t_ao = replace_once(
        t_ao,
        """    if-nez v6, :cond_8a

    move-wide/from16 v20, v4

    goto :goto_8c""",
        """    if-nez v6, :cond_8a

    # VauPlay adaptive car audio volume compensation (0 / +3 / +6 dB; skips telephony/system)
    iget-object v6, v1, Lnet/prototux/aare/audio/CarAudioOut;->channel:Lnet/prototux/aare/aap/channels/AudioChannel;

    const/16 v7, 0xa

    invoke-static {v11, v7, v8, v6}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->apply([BIILjava/lang/Object;)V

    move-wide/from16 v20, v4

    goto :goto_8c""",
        "CarAudioOut.loop hook VauPlayAudioGain.apply",
    )
    open(p_ao, "w", encoding="utf-8").write(t_ao)
    print("    * Hooked CarAudioOut.loop() -> VauPlayAudioGain.apply()")

    # 2. MainActivityKt.AudioSettings(): insert native "Bù âm lượng xe" Section (Tắt / +3 dB / +6 dB)
    p_ma = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "MainActivityKt.smali")
    t_ma = open(p_ma, "r", encoding="utf-8").read()
    t_ma = replace_once(
        t_ma,
        """    invoke-static {v12, v0, v14, v2}, Lnet/prototux/aare/ui/MainActivityKt;->Section(Ljava/lang/String;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V

    .line 1028
    sget v0, Lnet/prototux/aare/R$string;->audio_section_methods:I""",
        """    invoke-static {v12, v0, v14, v2}, Lnet/prototux/aare/ui/MainActivityKt;->Section(Ljava/lang/String;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V

    # VauPlay: Bù âm lượng xe (+3 dB / +6 dB, auto-limiting, live apply)
    move v15, v1

    const-string v0, "B\\u00f9 \\u00e2m l\\u01b0\\u1ee3ng xe"

    sget-object v1, Lnet/prototux/aare/vauplay/VauPlayGainSection;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayGainSection;

    check-cast v1, Lkotlin/jvm/functions/Function2;

    const/16 v2, 0x36

    invoke-static {v0, v1, v14, v2}, Lnet/prototux/aare/ui/MainActivityKt;->Section(Ljava/lang/String;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V

    move v1, v15

    .line 1028
    sget v0, Lnet/prototux/aare/R$string;->audio_section_methods:I""",
        "MainActivityKt.AudioSettings insert Bù âm lượng xe section",
    )
    open(p_ma, "w", encoding="utf-8").write(t_ma)
    print("    * Added 'Bù âm lượng xe' section into MainActivityKt.AudioSettings()")

    # 3. Bump version constants cleanly to 1.1.15 (0x2783)
    bc_path = os.path.join(smali4_dir, "net", "prototux", "aare", "BuildConfig.smali")
    bc = open(bc_path, "r", encoding="utf-8").read()
    bc, c1 = re.subn(r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+", f".field public static final VERSION_CODE:I = {NEW_VER_CODE_HEX}", bc)
    bc, c2 = re.subn(r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"', f'.field public static final VERSION_NAME:Ljava/lang/String; = "{NEW_VER_NAME}"', bc)
    assert c1 == 1 and c2 == 1
    open(bc_path, "w", encoding="utf-8").write(bc)

    stale_targets = [
        ("UpdateChecker.smali", [("const/16 v2, 0x2782", f"const/16 v2, {NEW_VER_CODE_HEX}"), ("const/16 v1, 0x2782", f"const/16 v1, {NEW_VER_CODE_HEX}"), ("VauPlayAuto/1.1.14", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("ui", "PhoneHomeKt.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("ui", "MainActivityKt.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("vauplay", "VauPlayMods.smali"), [("const/16 v12, 0x2782", f"const/16 v12, {NEW_VER_CODE_HEX}"), ("const/16 v0, 0x2782", f"const/16 v0, {NEW_VER_CODE_HEX}"), ("1.1.14", NEW_VER_NAME)]),
        (os.path.join("account", "Account.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "Account$uploadLog$2.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("account", "CrashReporter.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
        (os.path.join("car", "CarPhotoFetcher.smali"), [("VauPlayAuto/1.1.14", f"VauPlayAuto/{NEW_VER_NAME}")]),
        (os.path.join("car", "DriveReport.smali"), [('"1.1.14"', f'"{NEW_VER_NAME}"')]),
    ]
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
    print(f"    * Synced version constants -> {NEW_VER_NAME} ({NEW_VER_CODE_HEX})")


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

    print("[*] Extracting classes4.dex from VauPlayAuto_v1.1.14_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        z.extract("classes4.dex", dex_dir)

    print("[*] Disassembling classes4.dex (baksmali)...")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes4.dex"), "-o", smali4_dir], "baksmali")

    print("[*] Compiling & injecting VauPlayAudioGain + UI bridge...")
    compile_and_inject_gain(smali4_dir)
    patch_audio_gain_hooks(smali4_dir)

    patched_dex = os.path.join(dex_dir, "classes4_patched.dex")
    print("[*] Assembling patched classes4.dex (smali)...")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", patched_dex], "smali assemble")
    print("[*] Validating DEX checksum & header (dexdump -c)...")
    run_step([DEXDUMP_EXE, "-c", patched_dex], "dexdump -c")

    # Bump AndroidManifest.xml versionCode/versionName
    dec_dir = os.path.join(WORK_DIR, "decoded")
    rebuilt_res_apk = os.path.join(WORK_DIR, "rebuilt_res.apk")
    print("[*] Bumping AndroidManifest.xml version via apktool -s...")
    run_step([APKTOOL_CMD, "d", "-s", "-f", SRC_APK, "-o", dec_dir], "apktool decode")
    yml_path = os.path.join(dec_dir, "apktool.yml")
    yml = open(yml_path, "r", encoding="utf-8").read()
    yml, n1 = re.subn(r"versionCode:\s*'?\d+'?", f"versionCode: {NEW_VER_CODE}", yml)
    yml, n2 = re.subn(r"versionName:\s*'?[\d\.]+'?", f"versionName: {NEW_VER_NAME}", yml)
    assert n1 == 1 and n2 == 1
    open(yml_path, "w", encoding="utf-8").write(yml)
    run_step([APKTOOL_CMD, "b", dec_dir, "-o", rebuilt_res_apk], "apktool build")
    with zipfile.ZipFile(rebuilt_res_apk, "r") as zr:
        new_manifest = zr.read("AndroidManifest.xml")

    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    if os.path.exists(OUT_APK):
        os.remove(OUT_APK)

    print("[*] Repackaging VauPlayAuto_v1.1.15_VIP.apk...")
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
            b"VauPlayAudioGain", b"VauPlayGainCallback", b"VauPlayGainSection",
            b"vauplay_audio_gain", b"AUDIO_STREAM_MEDIA", b"AUDIO_STREAM_GUIDANCE",
            b"VauPlayPassengerVoice", b"VauPlayIcons", b"DashVipGarage3Kt",
        ):
            assert sym in c4, f"Missing symbol: {sym}"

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
