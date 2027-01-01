import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.33_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.34_VIP.apk")
WORK_DIR = os.path.join(BASE_DIR, "build_v1134_run")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

OLD_VER_NAME = "1.1.33"
OLD_VER_CODE_HEX = hex(10133)
NEW_VER_NAME = "1.1.34"
NEW_VER_CODE = 10134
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

    print("[*] Extracting & disassembling classes4.dex from v1.1.33...")
    src_dex = os.path.join(WORK_DIR, "src_classes4.dex")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        with open(src_dex, "wb") as f:
            f.write(z.read("classes4.dex"))
    smali4_dir = os.path.join(WORK_DIR, "smali4")
    run_step([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", src_dex, "-o", smali4_dir], "baksmali")

    # 1) DashMapDualDialKt (Ban do):
    #    - Fix Mic button: DashVipGarage3Kt$$ExternalSyntheticLambda21 (Split) ->
    #      DashVipGarage3Kt$$ExternalSyntheticLambda26 (CarActions.assistant())
    #    - Add VolumeUp PodActionTile calling VauPlayVip3State.volumeToggleAction()
    #    - Adjust PodActionTile size 32dp -> 28dp so all 8 buttons fit cleanly
    dm_path = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car", "DashMapDualDialKt.smali")
    dm = open(dm_path, "r", encoding="utf-8").read()
    dm = replace_once(
        dm,
        """    new-instance v13, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;

    invoke-direct {v13, v1}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda21;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V""",
        """    new-instance v13, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda26;

    invoke-direct {v13, v1}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt$$ExternalSyntheticLambda26;-><init>(Lnet/prototux/aare/ui/car/CarActions;)V""",
        "DashMapDualDialKt Mic Lambda21 -> Lambda26 (assistant)",
    )
    dm = replace_once(
        dm,
        """    sget-object v13, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14""",
        """    sget-object v13, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v13, Lkotlin/jvm/functions/Function0;

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14

    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/VolumeUpKt;->getVolumeUp(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v8

    const-wide v2, 0x380ea5e9

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v9

    const-wide v2, 0xff38bdf8L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayVip3State;->volumeToggleAction()Lkotlin/jvm/functions/Function0;

    move-result-object v13

    move-object v14, v15

    const/16 v15, 0x1b0

    invoke-static/range {v8 .. v15}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->PodActionTile-RIQooxk(Landroidx/compose/ui/graphics/vector/ImageVector;JJLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    move-object v15, v14""",
        "DashMapDualDialKt add VolumeUp PodActionTile",
    )
    dm = replace_once(
        dm,
        """    const-string v5, "net.prototux.aare.ui.car.PodActionTile (DashMapDualDial.kt:676)"

    invoke-static {v0, v1, v4, v5}, Landroidx/compose/runtime/ComposerKt;->traceEventStart(IIILjava/lang/String;)V

    .line 679
    :cond_79
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v4, 0x42000000    # 32.0f""",
        """    const-string v5, "net.prototux.aare.ui.car.PodActionTile (DashMapDualDial.kt:676)"

    invoke-static {v0, v1, v4, v5}, Landroidx/compose/runtime/ComposerKt;->traceEventStart(IIILjava/lang/String;)V

    .line 679
    :cond_79
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v0, Landroidx/compose/ui/Modifier;

    const/high16 v4, 0x41e00000    # 28.0f""",
        "DashMapDualDialKt PodActionTile 32dp -> 28dp",
    )
    open(dm_path, "w", encoding="utf-8").write(dm)
    print("    * Patched DashMapDualDialKt: Mic -> assistant() + VolumeUp tile + 28dp")

    # 2) Sync version constants to 1.1.34 (10134)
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

    print("[*] Updating AndroidManifest.xml (version 1.1.34)...")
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

    print("[*] Repackaging, aligning & signing VauPlayAuto_v1.1.34_VIP.apk...")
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
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 26, 0, 0, 0))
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
