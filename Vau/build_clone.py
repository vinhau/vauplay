import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from compile_mods import compile_and_inject_mods
from generate_icons import generate_all_icons
from patch_bytecode import patch_all_bytecode
from patch_manifest_and_res import patch_all_resources
from version_config import bump_version, get_version

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE_APK = r"C:\Users\Admin\Downloads\TPlayAuto-1.9.3.apk"

APKTOOL_CMD = r"C:\Users\Admin\scoop\shims\apktool.cmd"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
KEYTOOL_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\keytool.exe"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"

BUILD_TOOLS = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0"
ZIPALIGN_EXE = os.path.join(BUILD_TOOLS, "zipalign.exe")
APKSIGNER_BAT = os.path.join(BUILD_TOOLS, "apksigner.bat")

WORK_DIR = os.path.join(BASE_DIR, "build")
RES_DECODED_DIR = os.path.join(WORK_DIR, "apk_res_decoded")
SMALI4_DIR = os.path.join(WORK_DIR, "smali_classes4")
DIST_DIR = os.path.join(BASE_DIR, "dist")
ASSETS_GEN_DIR = os.path.join(BASE_DIR, "assets_generated")
KEYSTORE_PATH = os.path.join(BASE_DIR, "vauplay_release.jks")
KEY_ALIAS = "vauplay_key"
KEY_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")

FINAL_APK = os.path.join(DIST_DIR, "VauPlayAuto_v1.1.2_VIP.apk")
CARS_SOURCE_DIR = r"C:\Users\Admin\Desktop\cars"


def sync_car_catalog(res_decoded_dir: str) -> tuple[int, int]:
    """Replace assets/cars with all .webp files from CARS_SOURCE_DIR and generate catalog.json."""
    import glob
    import json

    assert os.path.isdir(CARS_SOURCE_DIR), f"Cars dir not found: {CARS_SOURCE_DIR}"
    cars_dest = os.path.join(res_decoded_dir, "assets", "cars")
    if os.path.exists(cars_dest):
        shutil.rmtree(cars_dest)
    os.makedirs(cars_dest, exist_ok=True)

    all_webp_files = sorted(glob.glob(os.path.join(CARS_SOURCE_DIR, "*.webp")))
    color_suffixes = ("black", "blue", "gray", "green", "red", "white", "yellow")
    webp_files = [
        p for p in all_webp_files
        if not any(os.path.basename(p)[:-5].endswith("_" + c) for c in color_suffixes)
    ]
    for src in webp_files:
        shutil.copy2(src, os.path.join(cars_dest, os.path.basename(src)))

    # Known brand/display-name overrides
    brand_map = {
        "ford": "Ford",
        "honda": "Honda",
        "hyundai": "Hyundai",
        "kia": "Kia",
        "lexus": "Lexus",
        "mazda": "Mazda",
        "mercedes": "Mercedes-Benz",
        "mitsubishi": "Mitsubishi",
        "toyota": "Toyota",
        "vinfast": "VinFast",
    }
    name_overrides = {
        "honda_crv": "Honda CR-V",
        "honda_hrv": "Honda HR-V",
        "kia_k3": "Kia K3",
        "lexus_rx": "Lexus RX",
        "mazda_3": "Mazda 3",
        "mazda_cx5": "Mazda CX-5",
        "mazda_cx8": "Mazda CX-8",
        "mercedes_e_class": "Mercedes-Benz E-Class",
        "mercedes_glc": "Mercedes-Benz GLC",
        "vinfast_lux_a": "VinFast Lux A2.0",
        "vinfast_lux_sa": "VinFast Lux SA2.0",
        "vinfast_vf3": "VinFast VF 3",
        "vinfast_vf5": "VinFast VF 5",
        "vinfast_vf6": "VinFast VF 6",
        "vinfast_vf7": "VinFast VF 7",
        "vinfast_vf8": "VinFast VF 8",
        "vinfast_vf9": "VinFast VF 9",
        "vinfast_vfe34": "VinFast VF e34",
    }
    color_suffixes = ("black", "blue", "gray", "green", "red", "white", "yellow")

    base_ids = sorted(os.path.basename(p)[:-5] for p in webp_files)

    cars = []
    for cid in base_ids:
        parts = cid.split("_")
        brand = brand_map.get(parts[0], parts[0].capitalize())
        if cid in name_overrides:
            disp_name = name_overrides[cid]
        else:
            model_words = " ".join(w.capitalize() for w in parts[1:])
            disp_name = f"{brand} {model_words}"
        colors = {c: f"@recolor:{cid}.webp|{c}" for c in color_suffixes}
        cars.append({
            "id": cid,
            "name": disp_name,
            "brand": brand,
            "file": f"{cid}.webp",
            "colors": colors,
        })

    catalog_path = os.path.join(cars_dest, "catalog.json")
    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump({"version": 2, "cars": cars}, f, separators=(",", ":"), ensure_ascii=False)

    # Sync passenger greeting & arrival MP3s from assets_extra -> apk_res_decoded/assets/
    extra_dir = os.path.join(BASE_DIR, "assets_extra")
    assets_dir = os.path.dirname(cars_dest)
    if os.path.isdir(extra_dir):
        os.makedirs(assets_dir, exist_ok=True)
        for fn in os.listdir(extra_dir):
            if fn.lower().endswith(".mp3"):
                shutil.copy2(os.path.join(extra_dir, fn), os.path.join(assets_dir, fn))

    return len(cars), len(webp_files)


def run_cmd(cmd: list[str], label: str) -> None:
    print(f"[*] {label}...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[!] Command failed ({res.returncode}): {' '.join(cmd)}")
        print("STDOUT:", res.stdout)
        print("STDERR:", res.stderr)
        sys.exit(1)


def ensure_keystore() -> None:
    if os.path.isfile(KEYSTORE_PATH):
        return
    run_cmd(
        [
            KEYTOOL_EXE,
            "-genkeypair",
            "-v",
            "-keystore",
            KEYSTORE_PATH,
            "-alias",
            KEY_ALIAS,
            "-keyalg",
            "RSA",
            "-keysize",
            "2048",
            "-validity",
            "10000",
            "-storepass",
            KEY_PASS,
            "-keypass",
            KEY_PASS,
            "-dname",
            "CN=VauPlay Auto, OU=Automotive, O=VauPlay, L=Hanoi, ST=HN, C=VN",
        ],
        "Generating VauPlay RSA-2048 signing keystore",
    )


def should_store_uncompressed(entry_name: str) -> bool:
    """
    Matches Android / apktool doNotCompress requirements:
    - resources.arsc MUST be uncompressed & 4-byte aligned on API 30+
    - lib/**/*.so MUST be uncompressed & 16KB page-aligned (extractNativeLibs=false, targetSdk=37)
    - png & webp media assets stored uncompressed for zero decode overhead
    """
    low = entry_name.lower()
    if entry_name == "resources.arsc":
        return True
    if low.startswith("lib/") and low.endswith(".so"):
        return True
    if low.endswith(".png") or low.endswith(".webp") or low.endswith(".mp3"):
        return True
    return False


def merge_apk_with_patched_dex(res_apk: str, patched_dex4: str, merged_unsigned_apk: str) -> None:
    print("[*] Packaging & slimming merged APK (stripping Picnic PQC tables/baseline.prof/x86, max Deflate)...")
    if os.path.exists(merged_unsigned_apk):
        os.remove(merged_unsigned_apk)

    seven_zip = shutil.which("7z") or r"C:\Users\Admin\scoop\shims\7z.EXE"
    use_7z = bool(seven_zip and os.path.isfile(seven_zip))

    if not use_7z:
        with zipfile.ZipFile(res_apk, "r") as zin, zipfile.ZipFile(merged_unsigned_apk, "w") as zout:
            for item in zin.infolist():
                name = item.filename
                if name.startswith("META-INF/") and (
                    name.endswith(".SF") or name.endswith(".RSA") or name.endswith(".DSA") or name == "META-INF/MANIFEST.MF"
                ):
                    continue
                if name in ("assets/dexopt/baseline.prof", "assets/dexopt/baseline.profm", "DebugProbesKt.bin"):
                    continue
                if name.startswith("org/bouncycastle/pqc/crypto/picnic/"):
                    continue
                if name.startswith("lib/x86/") or name.startswith("lib/x86_64/"):
                    continue
                payload = open(patched_dex4, "rb").read() if name == "classes4.dex" else zin.read(name)
                zi = zipfile.ZipInfo(filename=name, date_time=(2026, 1, 1, 0, 0, 0))
                zi.external_attr = item.external_attr
                if should_store_uncompressed(name):
                    zi.compress_type = zipfile.ZIP_STORED
                    zout.writestr(zi, payload)
                else:
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    zout.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        return

    stage_dir = tempfile.mkdtemp(prefix="vau_stage_")
    try:
        deflate_list = []
        store_list = []
        with zipfile.ZipFile(res_apk, "r") as zin:
            for item in zin.infolist():
                name = item.filename
                if name.endswith("/"):
                    continue
                if name.startswith("META-INF/") and (
                    name.endswith(".SF") or name.endswith(".RSA") or name.endswith(".DSA") or name == "META-INF/MANIFEST.MF"
                ):
                    continue
                if name in ("assets/dexopt/baseline.prof", "assets/dexopt/baseline.profm", "DebugProbesKt.bin"):
                    continue
                if name.startswith("org/bouncycastle/pqc/crypto/picnic/"):
                    continue
                if name.startswith("lib/x86/") or name.startswith("lib/x86_64/"):
                    continue

                payload = open(patched_dex4, "rb").read() if name == "classes4.dex" else zin.read(name)
                dest_path = os.path.join(stage_dir, name.replace("/", os.sep))
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                with open(dest_path, "wb") as df:
                    df.write(payload)

                if should_store_uncompressed(name):
                    store_list.append(name)
                else:
                    deflate_list.append(name)

        def write_list(fname: str, items: list[str]) -> str:
            lp = os.path.join(stage_dir, fname)
            with open(lp, "w", encoding="utf-8") as lf:
                for it in items:
                    lf.write(it + "\n")
            return lp

        abs_out = os.path.abspath(merged_unsigned_apk)
        if deflate_list:
            d_lst = write_list("_deflate.lst", deflate_list)
            r = subprocess.run(
                [seven_zip, "a", "-tzip", "-mm=Deflate", "-mx=9", "-mpass=5", "-mtc=off", abs_out, f"@{d_lst}"],
                cwd=stage_dir,
                capture_output=True,
                text=True,
            )
            assert r.returncode == 0, f"7z deflate failed: {r.stderr}\n{r.stdout}"
        if store_list:
            s_lst = write_list("_store.lst", store_list)
            r = subprocess.run(
                [seven_zip, "a", "-tzip", "-mx=0", "-mtc=off", abs_out, f"@{s_lst}"],
                cwd=stage_dir,
                capture_output=True,
                text=True,
            )
            assert r.returncode == 0, f"7z store failed: {r.stderr}\n{r.stdout}"
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


def main() -> None:
    t0 = time.time()
    if "--no-bump" in sys.argv:
        ver_name, ver_code = get_version()
    else:
        ver_name, ver_code = bump_version()
    final_apk = os.path.join(DIST_DIR, f"VauPlayAuto_v{ver_name}_VIP.apk")
    print(f"[*] Building VauPlay Auto v{ver_name} (versionCode={ver_code})...")
    assert os.path.isfile(SOURCE_APK), f"Source APK not found: {SOURCE_APK}"
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(DIST_DIR, exist_ok=True)

    # Step 1: Decode resources & AndroidManifest.xml with apktool (-s keeps original DEX untouched)
    if os.path.exists(RES_DECODED_DIR):
        shutil.rmtree(RES_DECODED_DIR)
    run_cmd([APKTOOL_CMD, "d", "-s", "-f", SOURCE_APK, "-o", RES_DECODED_DIR], "Decoding APK resources & manifest (apktool -s)")

    car_models, car_files = sync_car_catalog(RES_DECODED_DIR)
    print(f"    -> Bundled {car_models} car models ({car_files} .webp assets) from {CARS_SOURCE_DIR}")

    # Step 2: Generate custom VauPlay adaptive & status bar icons directly into decoded res/
    icon_files = generate_all_icons(os.path.join(RES_DECODED_DIR, "res"), ASSETS_GEN_DIR)
    print(f"    -> Rendered {len(icon_files)} VauPlay icon PNGs")

    # Step 3: Patch AndroidManifest.xml (com.vauplay.auto, strip Firebase) & EN/VI strings.xml
    res_report = patch_all_resources(RES_DECODED_DIR)
    print(
        f"    -> Manifest package={res_report['manifest']['new_package']}, "
        f"stripped {len(res_report['manifest']['removed_components'])} Firebase/telemetry components, "
        f"updated {res_report['strings_en_updated']} EN + {res_report['strings_vi_updated']} VI strings"
    )

    # Step 4: Rebuild resource APK with apktool b
    rebuilt_res_apk = os.path.join(WORK_DIR, "res_rebuilt.apk")
    run_cmd([APKTOOL_CMD, "b", RES_DECODED_DIR, "-o", rebuilt_res_apk], "Compiling modified resources & AndroidManifest (apktool b)")

    # Step 5: Disassemble ONLY classes4.dex -> smali_classes4, patch bytecode, and reassemble classes4.dex
    orig_dex4 = os.path.join(RES_DECODED_DIR, "classes4.dex")
    assert os.path.isfile(orig_dex4), "classes4.dex missing from decoded directory"
    if os.path.exists(SMALI4_DIR):
        shutil.rmtree(SMALI4_DIR)
    run_cmd([JAVA_EXE, "-jar", BAKSMALI_JAR, "d", orig_dex4, "-o", SMALI4_DIR], "Disassembling classes4.dex (baksmali)")

    injected_mods = compile_and_inject_mods(SMALI4_DIR, WORK_DIR)
    print(f"    -> Compiled & injected {len(injected_mods)} VauPlayMods smali classes")

    bc_report = patch_all_bytecode(SMALI4_DIR)
    print(
        f"    -> Kept {bc_report['unlocked_dashboards']} VIP dashboards, "
        f"rebranded {bc_report['rebranded_smali_files']} smali classes"
    )

    patched_dex4 = os.path.join(WORK_DIR, "classes4_patched.dex")
    if os.path.exists(patched_dex4):
        os.remove(patched_dex4)
    run_cmd([JAVA_EXE, "-jar", SMALI_JAR, "a", SMALI4_DIR, "-o", patched_dex4], "Assembling patched classes4.dex (smali)")
    assert os.path.isfile(patched_dex4), f"smali failed to produce {patched_dex4}"

    # Step 6: Merge rebuilt resources + patched classes4.dex
    merged_unsigned = os.path.join(WORK_DIR, "vauplay_unsigned_unaligned.apk")
    merge_apk_with_patched_dex(rebuilt_res_apk, patched_dex4, merged_unsigned)

    # Step 7: 16KB ELF page alignment + 4-byte resource alignment (Android 8..17 compliant)
    aligned_unsigned = os.path.join(WORK_DIR, "vauplay_unsigned_aligned16k.apk")
    run_cmd([ZIPALIGN_EXE, "-f", "-P", "16", "4", merged_unsigned, aligned_unsigned], "Aligning APK to 16KB ELF page boundary (zipalign -P 16 4)")

    # Step 8: Sign APK with v1 + v2 + v3 schemes
    ensure_keystore()
    if os.path.exists(final_apk):
        os.remove(final_apk)
    shutil.copy2(aligned_unsigned, final_apk)
    run_cmd(
        [
            APKSIGNER_BAT,
            "sign",
            "--ks",
            KEYSTORE_PATH,
            "--ks-key-alias",
            KEY_ALIAS,
            "--ks-pass",
            f"pass:{KEY_PASS}",
            "--key-pass",
            f"pass:{KEY_PASS}",
            "--v1-signing-enabled",
            "true",
            "--v2-signing-enabled",
            "true",
            "--v3-signing-enabled",
            "true",
            final_apk,
        ],
        f"Signing VauPlayAuto_v{ver_name}_VIP.apk (APK Signature Scheme v1 + v2 + v3)",
    )

    elapsed = time.time() - t0
    size_mb = os.path.getsize(final_apk) / (1024 * 1024)
    print(f"\n[+] BUILD COMPLETE in {elapsed:.1f}s -> {final_apk} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
