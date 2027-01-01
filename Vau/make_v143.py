import os
import re
import shutil
import subprocess
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.4.2_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.4.3_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v143_run")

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

OLD_VER_NAME = "1.4.2"
NEW_VER_NAME = "1.4.3"
OLD_VER_CODE = 10402
NEW_VER_CODE = 10403
OLD_VER_CODE_HEX = "0x28a2"
NEW_VER_CODE_HEX = "0x28a3"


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

    vp = os.path.join(stubs_src, "net", "prototux", "aare", "vauplay")
    os.makedirs(vp, exist_ok=True)
    with open(os.path.join(vp, "VauPlayMods.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import android.content.Context;\n"
            "public final class VauPlayMods {\n"
            "    public static String getSpeedAppPackage(Context ctx) { return \"vn.vietmap.live\"; }\n"
            "}\n"
        )
    with open(os.path.join(vp, "VauPlayVip3State.java"), "w", encoding="utf-8") as f:
        f.write(
            "package net.prototux.aare.vauplay;\n"
            "import kotlin.Unit;\n"
            "import kotlin.jvm.functions.Function0;\n"
            "public final class VauPlayVip3State {\n"
            "    public static String getMapHudYoutubePkg() { return null; }\n"
            "    public static void setMapHudYoutubePkg(String pkg) {}\n"
            "    public static void closeMapHudYoutube() {}\n"
            "    public static boolean isMapHudYoutubeLarge() { return false; }\n"
            "    public static void toggleMapHudYoutubeLarge() {}\n"
            "    public static void setDockVisible(boolean visible) {}\n"
            "    public static Function0<Unit> backAction() { return null; }\n"
            "}\n"
        )

    stub_files = [
        os.path.join(JAVA_STUBS, "kotlin", "Unit.java"),
        os.path.join(JAVA_STUBS, "kotlin", "jvm", "functions", "Function0.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "DiagLog.java"),
        os.path.join(JAVA_STUBS, "net", "prototux", "aare", "car", "VietmapSpeed.java"),
        os.path.join(vp, "VauPlayMods.java"),
        os.path.join(vp, "VauPlayVip3State.java"),
    ]
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_cls, *stub_files],
        "javac stubs",
    )

    java_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayWazeSpeedBridge.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayLuxAiOrb.java"),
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
    removed_pip = 0
    for f in os.listdir(vp_dir):
        if f.startswith("VauPlayFloatingPip") and f.endswith(".smali"):
            os.remove(os.path.join(vp_dir, f))
            removed_pip += 1
        elif (f.startswith("VauPlayWazeSpeedBridge") or f.startswith("VauPlayLuxAiOrb")) and f.endswith(".smali"):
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
    print(f"    * Removed {removed_pip} VauPlayFloatingPip smali files; injected {copied} LuxAiOrb + Multi-Source SpeedBridge smali files")


def patch_car_preview_activity(smali4_dir):
    fp = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "CarPreviewActivity.smali")
    txt = open(fp, "r", encoding="utf-8").read()

    # Replace FloatingPip attach/detach with LuxCar AI Orb attach/detach
    txt = replace_once(
        txt,
        """    iget-object v1, p0, Lnet/prototux/aare/ui/CarPreviewActivity;->runtime:Lnet/prototux/aare/host/CarRuntime;

    invoke-static {p0, v1}, Lnet/prototux/aare/vauplay/VauPlayFloatingPip;->attach(Landroid/app/Activity;Ljava/lang/Object;)V""",
        """    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayLuxAiOrb;->attach(Landroid/app/Activity;)V""",
        "CarPreviewActivity.onCreate: remove FloatingPip -> attach LuxAiOrb",
    )

    txt = replace_once(
        txt,
        """    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayFloatingPip;->detach(Landroid/app/Activity;)V""",
        """    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayLuxAiOrb;->detach(Landroid/app/Activity;)V""",
        "CarPreviewActivity.onDestroy: remove FloatingPip -> detach LuxAiOrb",
    )

    open(fp, "w", encoding="utf-8").write(txt)
    print("    * Replaced VauPlayFloatingPip with VauPlayLuxAiOrb in CarPreviewActivity")


def patch_dock_music_widths(smali4_dir):
    # 1) VIP_GARAGE_3 ("Vau"): cap music text width 104dp -> 52dp so ALL dock icons stay visible
    vp_state = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayVip3State.smali")
    st = open(vp_state, "r", encoding="utf-8").read()
    st = replace_once(
        st,
        """    :cond_6
    const/high16 v0, 0x42d00000    # 104.0f""",
        """    :cond_6
    const/high16 v0, 0x42500000    # 52.0f""",
        "VauPlayVip3State.getDockMusicTextWidthDp 104dp -> 52dp",
    )
    open(vp_state, "w", encoding="utf-8").write(st)

    # 2) MAP_HUD ("Bản đồ"): shrink music pill RowScope weight 1.55f -> 0.90f
    dm_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dm = open(dm_path, "r", encoding="utf-8").read()
    dm = replace_once(
        dm,
        """    const v19, 0x3fc66666    # 1.55f""",
        """    const v19, 0x3f666666    # 0.90f""",
        "DashMapDualDialKt dock music weight 1.55f -> 0.90f",
    )
    open(dm_path, "w", encoding="utf-8").write(dm)
    print("    * Fixed dock music width (Vau 104dp->52dp, MAP_HUD weight 1.55f->0.90f)")


def patch_car_voice_to_lux_ai(smali4_dir):
    cv_path = os.path.join(smali4_dir, "net", "prototux", "aare", "host", "CarVoice.smali")
    cv = open(cv_path, "r", encoding="utf-8").read()

    # Route CarVoice.toggle() directly to LuxCar AI Orb zero-delay engine when attached
    idx = cv.find(".method public final toggle()V")
    assert idx != -1, "CarVoice.toggle() not found"
    reg_line_end = cv.find("\n", cv.find(".registers", idx))
    inject = (
        "\n\n    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayLuxAiOrb;->triggerVoiceFromCarVoice()Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :cond_vau_cv_fallback\n\n"
        "    return-void\n\n"
        "    :cond_vau_cv_fallback\n"
    )
    cv = cv[:reg_line_end + 1] + inject + cv[reg_line_end + 1:]
    open(cv_path, "w", encoding="utf-8").write(cv)

    # Also speed up fallback VauPlayVoiceFast endpointing (700/500/300 -> 500/350/250ms)
    vf_path = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayVoiceFast.smali")
    if os.path.exists(vf_path):
        vf = open(vf_path, "r", encoding="utf-8").read()
        vf = vf.replace("0x1f4L", "0x15eL").replace("0x2bcL", "0x1f4L").replace("0x12cL", "0xfaL")
        open(vf_path, "w", encoding="utf-8").write(vf)
    print("    * Routed CarVoice.toggle() -> VauPlayLuxAiOrb zero-delay LuxCar AI engine")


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

    print("[*] Extracting & disassembling classes4.dex from v1.4.2...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    compile_helpers(smali4_dir)
    patch_car_preview_activity(smali4_dir)
    patch_dock_music_widths(smali4_dir)
    patch_car_voice_to_lux_ai(smali4_dir)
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

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.4.3_VIP.apk...")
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
