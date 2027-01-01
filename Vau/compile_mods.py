import os
import shutil
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JAVAC_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\javac.exe"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
D8_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\d8.bat"
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"

STUBS_SRC_DIR = os.path.join(BASE_DIR, "java_stubs")
MODS_SRC_DIR = os.path.join(BASE_DIR, "java_mods")
HAND_SMALI_DIR = os.path.join(BASE_DIR, "smali_mods")


def collect_java_files(root_dir: str) -> list[str]:
    out = []
    for r, _, files in os.walk(root_dir):
        for f in files:
            if f.endswith(".java"):
                out.append(os.path.join(r, f))
    return sorted(out)


def run_step(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[!] {label} failed ({res.returncode}): {' '.join(cmd)}")
        if res.stdout:
            print("STDOUT:\n", res.stdout)
        if res.stderr:
            print("STDERR:\n", res.stderr)
        sys.exit(1)


def compile_and_inject_mods(smali4_dir: str, work_dir: str) -> list[str]:
    stubs_classes = os.path.join(work_dir, "mods_stubs_classes")
    mods_classes = os.path.join(work_dir, "mods_classes")
    mods_dex_dir = os.path.join(work_dir, "mods_dex")
    mods_smali_tmp = os.path.join(work_dir, "mods_smali_tmp")

    for d in (stubs_classes, mods_classes, mods_dex_dir, mods_smali_tmp):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    stub_files = collect_java_files(STUBS_SRC_DIR)
    mod_files = collect_java_files(MODS_SRC_DIR)
    assert stub_files and mod_files, "Missing Java stub or mod sources"

    # 1. Compile stubs
    run_step(
        [
            JAVAC_EXE,
            "--release",
            "17",
            "-encoding",
            "UTF-8",
            "-cp",
            ANDROID_JAR,
            "-d",
            stubs_classes,
            *stub_files,
        ],
        "Compiling compile-time Java stubs",
    )

    # 2. Compile VauPlayMods against android.jar + stubs
    cp = ANDROID_JAR + os.pathsep + stubs_classes
    run_step(
        [
            JAVAC_EXE,
            "--release",
            "17",
            "-encoding",
            "UTF-8",
            "-cp",
            cp,
            "-d",
            mods_classes,
            *mod_files,
        ],
        "Compiling VauPlayMods Java helper",
    )

    # 3. Collect ONLY mods .class files (never stubs!) and convert to DEX via d8
    mod_class_files = []
    for r, _, files in os.walk(mods_classes):
        for f in files:
            if f.endswith(".class"):
                mod_class_files.append(os.path.join(r, f))
    assert mod_class_files, "No compiled mod .class files produced"

    run_step(
        [
            D8_BAT,
            "--min-api",
            "26",
            "--lib",
            ANDROID_JAR,
            "--classpath",
            stubs_classes,
            "--output",
            mods_dex_dir,
            *mod_class_files,
        ],
        "Converting VauPlayMods bytecode to DEX (d8)",
    )

    mods_dex = os.path.join(mods_dex_dir, "classes.dex")
    assert os.path.isfile(mods_dex), f"Missing d8 output: {mods_dex}"

    # 4. Disassemble into smali & copy into smali_classes4
    run_step(
        [JAVA_EXE, "-jar", BAKSMALI_JAR, "d", mods_dex, "-o", mods_smali_tmp],
        "Disassembling VauPlayMods DEX to smali",
    )

    injected = []
    for r, _, files in os.walk(mods_smali_tmp):
        for f in files:
            if f.endswith(".smali"):
                src = os.path.join(r, f)
                rel = os.path.relpath(src, mods_smali_tmp)
                dst = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                injected.append(rel)

    # 5. Also copy hand-crafted Compose bridge smali files (if present)
    if os.path.isdir(HAND_SMALI_DIR):
        for r, _, files in os.walk(HAND_SMALI_DIR):
            for f in files:
                if f.endswith(".smali"):
                    src = os.path.join(r, f)
                    rel = os.path.relpath(src, HAND_SMALI_DIR)
                    dst = os.path.join(smali4_dir, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    injected.append(rel)

    return sorted(injected)


if __name__ == "__main__":
    work = os.path.join(BASE_DIR, "build")
    smali4 = os.path.join(work, "smali_classes4")
    res = compile_and_inject_mods(smali4, work)
    print(f"[+] Compiled & injected {len(res)} smali files:")
    for item in res:
        print("   ", item)
