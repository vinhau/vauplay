import os
import subprocess
import sys
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
from version_config import get_version
ver_name, ver_code = get_version()
APK_PATH = os.path.join(BASE_DIR, "dist", f"VauPlayAuto_v{ver_name}_VIP.apk")

BUILD_TOOLS = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0"
AAPT2_EXE = os.path.join(BUILD_TOOLS, "aapt2.exe")
ZIPALIGN_EXE = os.path.join(BUILD_TOOLS, "zipalign.exe")
APKSIGNER_BAT = os.path.join(BUILD_TOOLS, "apksigner.bat")
DEXDUMP_EXE = os.path.join(BUILD_TOOLS, "dexdump.exe")

FORBIDDEN_BYTES = [
    b"com.trungplay.auto",
    b"trungplay-12c60",
    b"cloudfunctions.net",
    b"identitytoolkit.googleapis.com",
    b"securetoken.googleapis.com",
    b"tplay.io.vn",
    b"shinchii/tplay",
    b"zalo.me/g/epn5z0myyjj6p8f47rbc",
    b"1A64SE6KYq",
    b"AIzaSyBFXjImyZgFzyl8ITTIzAwaox2ak4t9bNc",
    b"642083340590",
    b"TPlay Auto",
    b"vn.vietmap.live",
]

REQUIRED_VIP_DASHBOARDS = [
    b"vip_garage",
    b"vip_garage_3",
]

REQUIRED_MOD_STRINGS_DEX4 = [
    b"Lnet/prototux/aare/vauplay/VauPlayMods;",
    b"Lnet/prototux/aare/vauplay/VauPlayModsUi;",
    b"WazeModPackageRow",
    b"com.chisadin.linhtinh",
    b"com.waze",
    b"vauplay-error-log.txt",
    b"https://raw.githubusercontent.com/vinhau/vauplay/main/update.json",
    b"https://api.github.com/repos/vinhau/vauplay/releases/latest",
    b"trySetPower",
    b"__VAU_SCREEN_OFF__",
    b"__VAU_SCREEN_ON__",
    b"runShellServerScreenPower",
    b"registerActiveLauncher",
    b"makeSpeedAppPickerAction",
    b"dropRootToShellForLaunchHost",
    b"getShellDisplayManager",
    b"wrapShellContext",
]

REQUIRED_RES_UTF8 = [
    "Ghi log & Xuất log".encode("utf-8"),
    "Xuất file log".encode("utf-8"),
    "Cảnh báo tốc độ Waze Mod".encode("utf-8"),
    "Cài Waze Mod cho thiết bị".encode("utf-8"),
]

FORBIDDEN_RES_UTF8 = [
    "Nhóm hỗ trợ Zalo".encode("utf-8"),
    "Nhóm hỗ trợ Facebook".encode("utf-8"),
    b"Zalo support group",
    b"Facebook support group",
    "Gửi nhật ký cho hỗ trợ".encode("utf-8"),
    b"Vietmap speed warning",
]


def check_cmd(cmd: list[str], title: str) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"[FAIL] {title}: exit={res.returncode}\n{res.stdout}\n{res.stderr}")
        sys.exit(1)
    print(f"[PASS] {title}")
    return res.stdout


def main() -> None:
    assert os.path.isfile(APK_PATH), f"APK missing: {APK_PATH}"
    print(f"=== VERIFYING {APK_PATH} ({os.path.getsize(APK_PATH):,} bytes) ===")

    # 1. Verify 16KB ELF page alignment & 4-byte ZIP alignment
    check_cmd([ZIPALIGN_EXE, "-c", "-P", "16", "4", APK_PATH], "zipalign -c -P 16 4 (16KB ELF + 4B resource alignment)")

    # 2. Verify v2 + v3 cryptographic signatures (minSdk=26 uses APK Signature Scheme v2 + v3)
    sig_out = check_cmd([APKSIGNER_BAT, "verify", "--verbose", "--print-certs", APK_PATH], "apksigner verify (v2 + v3)")
    for scheme in ["Verified using v2 scheme (APK Signature Scheme v2): true", "Verified using v3 scheme (APK Signature Scheme v3): true"]:
        assert scheme in sig_out, f"Missing signature verification line: {scheme}"

    # 3. Verify package metadata, labels & Waze Mod <queries>
    badging = check_cmd([AAPT2_EXE, "dump", "badging", APK_PATH], "aapt2 dump badging")
    assert "package: name='com.vauplay.auto'" in badging, "Package name mismatch in badging!"
    assert f"versionCode='{ver_code}'" in badging, f"versionCode mismatch in badging! Expected {ver_code}"
    assert f"versionName='{ver_name}'" in badging, f"versionName mismatch in badging! Expected {ver_name}"
    assert "application-label:'VauPlay Auto'" in badging, "App label mismatch in badging!"
    assert "application-label-vi:'VauPlay Auto'" in badging, "VI app label mismatch in badging!"

    manifest_xml = check_cmd(
        [AAPT2_EXE, "dump", "xmltree", "--file", "AndroidManifest.xml", APK_PATH],
        "aapt2 dump xmltree AndroidManifest.xml",
    )
    assert "com.chisadin.linhtinh" in manifest_xml, "Missing com.chisadin.linhtinh in AndroidManifest <queries>"
    assert "com.waze" in manifest_xml, "Missing com.waze in AndroidManifest <queries>"
    print("[PASS] AndroidManifest.xml <queries> declares com.chisadin.linhtinh and com.waze")

    # 4. Inspect ZIP entries: native libs uncompressed, zero forbidden endpoints/strings across all DEX & resources.arsc
    with zipfile.ZipFile(APK_PATH, "r") as zf:
        import json
        names = set(zf.namelist())
        catalog = json.loads(zf.read("assets/cars/catalog.json").decode("utf-8"))
        assert len(catalog.get("cars", [])) == 40, f"Expected 40 cars in catalog.json, got {len(catalog.get('cars', []))}"
        print(f"[PASS] assets/cars/catalog.json verified ({len(catalog['cars'])} car models)")
        for req in [
            "AndroidManifest.xml",
            "resources.arsc",
            "classes.dex",
            "classes2.dex",
            "classes3.dex",
            "classes4.dex",
            "classes5.dex",
            "assets/cars/catalog.json",
            "assets/vehicles.json",
            "lib/arm64-v8a/libspake2.so",
            "lib/arm64-v8a/libconscrypt_jni.so",
        ]:
            assert req in names, f"Missing required entry: {req}"

        arsc_info = zf.getinfo("resources.arsc")
        assert arsc_info.compress_type == zipfile.ZIP_STORED, "resources.arsc must be STORED (uncompressed)"

        for info in zf.infolist():
            if info.filename.startswith("lib/") and info.filename.endswith(".so"):
                assert info.compress_type == zipfile.ZIP_STORED, f"{info.filename} must be STORED"

        # Scan all DEX files + AndroidManifest.xml + resources.arsc for leaked TPlay domains/keys/brand
        for entry in ["AndroidManifest.xml", "resources.arsc", "classes.dex", "classes2.dex", "classes3.dex", "classes4.dex", "classes5.dex"]:
            raw = zf.read(entry)
            for fb in FORBIDDEN_BYTES:
                if fb in raw:
                    print(f"[FAIL] Leaked forbidden byte sequence {fb!r} inside {entry}!")
                    sys.exit(1)
            # Also check UTF-16LE inside binary XML / resources.arsc
            if entry in ("AndroidManifest.xml", "resources.arsc"):
                for fb in [b"com.trungplay.auto", b"TPlay Auto", b"tplay.io.vn"]:
                    fb16 = fb.decode("ascii").encode("utf-16-le")
                    if fb16 in raw:
                        print(f"[FAIL] Leaked UTF-16LE {fb!r} inside {entry}!")
                        sys.exit(1)

        res_raw = zf.read("resources.arsc")
        for req_res in REQUIRED_RES_UTF8:
            assert req_res in res_raw, f"Missing required resource string: {req_res.decode('utf-8')}"
        for forb_res in FORBIDDEN_RES_UTF8:
            assert forb_res not in res_raw, f"Forbidden old resource string still present: {forb_res}"
        print("[PASS] resources.arsc verified: Ghi log & Xuất log + Waze Mod strings present, Zalo/FB/Vietmap removed")

        dex4 = zf.read("classes4.dex")
        assert b"VauPlay Auto VIP" in dex4, "Missing 'VauPlay Auto VIP' active state in classes4.dex"
        assert b"vauplay oi " in dex4, "Missing 'vauplay oi ' Vietnamese wake word in classes4.dex"
        assert b"com.vauplay.auto" in dex4, "Missing 'com.vauplay.auto' BuildConfig.APPLICATION_ID in classes4.dex"
        for d in REQUIRED_VIP_DASHBOARDS:
            assert d in dex4, f"Missing VIP dashboard ID {d!r} in classes4.dex"
        for req_s in REQUIRED_MOD_STRINGS_DEX4:
            assert req_s in dex4, f"Missing mod bytecode marker {req_s!r} in classes4.dex"

        # Extract classes4.dex temporarily and run dexdump -c (checksum + structural verification)
        tmp_dex4 = os.path.join(BASE_DIR, "build", "_verify_classes4.dex")
        os.makedirs(os.path.dirname(tmp_dex4), exist_ok=True)
        open(tmp_dex4, "wb").write(dex4)
        check_cmd([DEXDUMP_EXE, "-c", tmp_dex4], "dexdump -c checksum & header validation on patched classes4.dex")
        os.remove(tmp_dex4)

    print("[PASS] Zero TPlay endpoints, Firebase keys, or vn.vietmap.live present across all 5 DEX files, Manifest, and resources.arsc")
    print("[PASS] VIP 1 & VIP 3 + Shell-Server Trusted Display + Cars + Log Recording/Export + Speed App Picker verified")
    print("\nALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
