import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.1_VIP.apk")
OUT_APK = os.path.join(BASE_DIR, "dist", "VauPlayAuto_v1.1.1_VIP_mod.apk")
KEYSTORE = os.path.join(BASE_DIR, "vauplay_release.jks")
KEYSTORE_PASS = os.environ.get("VAUPLAY_KEY_PASS", "")
KEY_ALIAS = "vauplay_key"

WORK_DIR = os.path.join(BASE_DIR, "build_v111")
ASSETS_EXTRA_DIR = os.path.join(BASE_DIR, "assets_extra")
MODS_V111_SRC = os.path.join(BASE_DIR, "java_mods_v111")
STUBS_SRC = os.path.join(BASE_DIR, "java_stubs")
HAND_SMALI_DIR = os.path.join(BASE_DIR, "smali_mods")

JAVAC_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\javac.exe"
JAVA_EXE = r"C:\Program Files\Java\jdk-27.0.1.1\bin\java.exe"
D8_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\d8.bat"
ZIPALIGN_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\zipalign.exe"
APKSIGNER_BAT = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
DEXDUMP_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\dexdump.exe"
AAPT2_EXE = r"C:\Users\Admin\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"
ANDROID_JAR = r"C:\Users\Admin\AppData\Local\Android\Sdk\platforms\android-36\android.jar"
BAKSMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\baksmali.jar"
SMALI_JAR = r"C:\Users\Admin\.gemini\antigravity\scratch\tools\smali.jar"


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
    count = text.count(target)
    if count != 1:
        raise RuntimeError(f"[{label}] Expected 1 match, found {count}")
    return text.replace(target, replacement, 1)


def compile_standalone_mods(smali4_dir: str) -> None:
    stubs_classes = os.path.join(WORK_DIR, "stubs_cls")
    mods_classes = os.path.join(WORK_DIR, "mods_cls")
    mods_dex_dir = os.path.join(WORK_DIR, "mods_dex")
    mods_smali_tmp = os.path.join(WORK_DIR, "mods_smali")
    for d in (stubs_classes, mods_classes, mods_dex_dir, mods_smali_tmp):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # Compile minimal Kotlin stubs needed by Function0<Unit>
    stub_files = [
        os.path.join(STUBS_SRC, "kotlin", "Unit.java"),
        os.path.join(STUBS_SRC, "kotlin", "jvm", "functions", "Function0.java"),
    ]
    for p in stub_files:
        assert os.path.isfile(p), f"Missing stub: {p}"

    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", ANDROID_JAR, "-d", stubs_classes, *stub_files],
        "Compile Kotlin stubs",
    )

    mod_files = [
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayPassengerVoice.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayPassengerAction.java"),
    ]
    cp = ANDROID_JAR + os.pathsep + stubs_classes
    run_step(
        [JAVAC_EXE, "--release", "17", "-encoding", "UTF-8", "-cp", cp, "-d", mods_classes, *mod_files],
        "Compile standalone passenger voice mods",
    )

    cls_files = []
    for r, _, files in os.walk(mods_classes):
        for f in files:
            if f.endswith(".class"):
                cls_files.append(os.path.join(r, f))

    run_step(
        [D8_BAT, "--min-api", "26", "--lib", ANDROID_JAR, "--classpath", stubs_classes, "--output", mods_dex_dir, *cls_files],
        "d8 standalone mods",
    )

    run_step(
        [JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(mods_dex_dir, "classes.dex"), "-o", mods_smali_tmp],
        "baksmali standalone mods",
    )

    for r, _, files in os.walk(mods_smali_tmp):
        for f in files:
            if f.endswith(".smali"):
                src = os.path.join(r, f)
                rel = os.path.relpath(src, mods_smali_tmp)
                dst = os.path.join(smali4_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                print(f"    + {rel}")

    # Copy hand-crafted VauPlayIcons.smali (car with open door icon)
    icon_src = os.path.join(HAND_SMALI_DIR, "net", "prototux", "aare", "vauplay", "VauPlayIcons.smali")
    icon_dst = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay", "VauPlayIcons.smali")
    assert os.path.isfile(icon_src), f"Missing {icon_src}"
    shutil.copy2(icon_src, icon_dst)
    print("    + net\\prototux\\aare\\vauplay\\VauPlayIcons.smali")


def dock_btns_vip3() -> str:
    # Uses v15..v22; v5 is Composer
    return """
    # LacViet: Greeting (Chào lên xe) & Arrival (Chào xuống xe) dock buttons
    sget-object v15, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v15}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xff14b8a6L

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    sget-object v19, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v19, Lkotlin/jvm/functions/Function0;

    move-object/from16 v20, v5

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v16, 0xfff59e0bL

    invoke-static/range {v16 .. v17}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    sget-object v19, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v19, Lkotlin/jvm/functions/Function0;

    move-object/from16 v20, v5

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V
"""


def dock_btns_v10_composer(composer_reg: str, restore_color_from: str | None = None) -> str:
    restore = f"\n    move-wide/from16 v12, {restore_color_from}\n" if restore_color_from else ""
    return f"""
    # LacViet: Greeting (Chào lên xe) & Arrival (Chào xuống xe) dock buttons
    sget-object v10, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {{v10}}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xff14b8a6L

    invoke-static {{v11, v12}}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    move-object/from16 v15, {composer_reg}

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {{v10 .. v17}}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {{}}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xfff59e0bL

    invoke-static {{v11, v12}}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    move-object/from16 v15, {composer_reg}

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {{v10 .. v17}}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V
{restore}"""


def patch_v111_smali(smali4_dir: str) -> None:
    car_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "car")

    # 1. DashVipGarage3Kt:
    #    - Expose Vip3DockBtn-sW7UJKQ as public
    #    - Remove col2 (YouTube frame) cleanly, restoring all 5 live-out float registers for col3
    #    - Expand col3 (Bản đồ / switchable app frame) from 0.35f -> 0.66f
    #    - Enlarge "Đổi" -> "Đổi app" (13sp, 16dp icon, 10dp/5dp padding)
    #    - Add Greeting & Arrival buttons to VIP 3 dock
    p3 = os.path.join(car_dir, "DashVipGarage3Kt.smali")
    t3 = open(p3, "r", encoding="utf-8").read()

    t3 = replace_once(
        t3,
        ".method private static final Vip3DockBtn-sW7UJKQ(",
        ".method public static final Vip3DockBtn-sW7UJKQ(",
        "VIP3 expose Vip3DockBtn-sW7UJKQ public",
    )

    col2_start_anchor = """    .line 382
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    move-object/from16 v16, v2

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v19, 0x2

    const/16 v20, 0x0

    const v17, 0x3e9eb852    # 0.31f"""
    col3_start_anchor = """    .line 454
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    move-object/from16 v16, v2

    check-cast v16, Landroidx/compose/ui/Modifier;

    const/16 v19, 0x2

    const/16 v20, 0x0

    const v17, 0x3eb33333    # 0.35f"""

    i_start = t3.index(col2_start_anchor)
    i_end = t3.index(col3_start_anchor)
    assert i_start < i_end, "Invalid col2/col3 ordering"

    col2_replacement = """    # VIP 3 clean 2-frame layout: YouTube slot (col2) removed; restore live-out regs for col3 + dock
    move-object/from16 v48, v11

    move-object/from16 v63, v10

    move-wide/from16 v11, v77

    move-object/from16 v7, v86

    const/high16 v41, 0x40000000    # 2.0f

    const/high16 v51, 0x41800000    # 16.0f (SwapHoriz icon size)

    const/high16 v54, 0x41200000    # 10.0f (Doi app horizontal padding)

    const/high16 v77, 0x40a00000    # 5.0f (Doi app vertical padding)

    const/high16 v78, 0x41600000    # 14.0f (header icon size)

"""
    t3 = t3[:i_start] + col2_replacement + t3[i_end:]

    # Expand col3 weight from 0.35f -> 0.66f (matches col1 0.34f => 1.00f total)
    t3 = replace_once(
        t3,
        "    const v17, 0x3eb33333    # 0.35f",
        "    const v17, 0x3f28f5c3    # 0.66f",
        "VIP3 expand col3 to 0.66f",
    )

    # Enlarge "Đổi" button inside col3 -> "Đổi app" (13sp)
    t3 = replace_once(
        t3,
        """    const/16 v2, 0xa

    .line 507
    invoke-static {v2}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v20

    sget-object v2, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;

    move-result-object v23

    const/16 v39, 0x0

    const v40, 0x3ffaa

    const-string/jumbo v15, "\\u0110\\u1ed5i\"""",
        """    const/16 v2, 0xd

    .line 507
    invoke-static {v2}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v20

    sget-object v2, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;

    invoke-virtual {v2}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;

    move-result-object v23

    const/16 v39, 0x0

    const v40, 0x3ffaa

    const-string/jumbo v15, "\\u0110\\u1ed5i app\"""",
        "VIP3 col3 Đổi -> Đổi app (13sp)",
    )

    # Add Greeting & Arrival buttons to VIP 3 dock right before Spacer(weight=1.0f)
    vip3_dock_anchor = """    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 549
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    t3 = replace_once(
        t3,
        vip3_dock_anchor,
        """    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V
"""
        + dock_btns_vip3()
        + """
    .line 549
    sget-object v2, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        "VIP3 dock Greeting & Arrival buttons",
    )
    open(p3, "w", encoding="utf-8").write(t3)
    print("    * Patched DashVipGarage3Kt.smali (2 frames 0.34/0.66 + Đổi app 13sp + dock buttons)")

    # 2. DashVipGarageKt (VIP 1): add Greeting & Arrival buttons right before clock
    p1 = os.path.join(car_dir, "DashVipGarageKt.smali")
    t1 = open(p1, "r", encoding="utf-8").read()
    vip1_anchor = """    .line 1929
    invoke-static/range {v32 .. v32}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 617
    invoke-virtual/range {v36 .. v36}, Lnet/prototux/aare/ui/car/ClockInfo;->getTime()Ljava/lang/String;"""
    t1 = replace_once(
        t1,
        vip1_anchor,
        """    .line 1929
    invoke-static/range {v32 .. v32}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V
"""
        + dock_btns_v10_composer("v32")
        + """
    .line 617
    invoke-virtual/range {v36 .. v36}, Lnet/prototux/aare/ui/car/ClockInfo;->getTime()Ljava/lang/String;""",
        "VIP1 dock Greeting & Arrival buttons",
    )
    open(p1, "w", encoding="utf-8").write(t1)
    print("    * Patched DashVipGarageKt.smali (dock buttons)")

    # 3. DashVipGarage2Kt (VIP 2): add Greeting & Arrival buttons right before clock (restore v12..v13 from v52..v53)
    p2 = os.path.join(car_dir, "DashVipGarage2Kt.smali")
    t2 = open(p2, "r", encoding="utf-8").read()
    vip2_anchor = """    .line 2240
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 668
    invoke-virtual/range {v43 .. v43}, Lnet/prototux/aare/ui/car/ClockInfo;->getTime()Ljava/lang/String;"""
    t2 = replace_once(
        t2,
        vip2_anchor,
        """    .line 2240
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V
"""
        + dock_btns_v10_composer("v15", restore_color_from="v52")
        + """
    .line 668
    invoke-virtual/range {v43 .. v43}, Lnet/prototux/aare/ui/car/ClockInfo;->getTime()Ljava/lang/String;""",
        "VIP2 dock Greeting & Arrival buttons",
    )
    open(p2, "w", encoding="utf-8").write(t2)
    print("    * Patched DashVipGarage2Kt.smali (dock buttons)")

    # 4. PremiumDashboardsKt (CompactCarBottomBar): add Greeting & Arrival buttons right after Settings btn
    pp = os.path.join(car_dir, "PremiumDashboardsKt.smali")
    tp = open(pp, "r", encoding="utf-8").read()
    prem_anchor = """    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 208
    invoke-static/range {p9 .. p9}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"""
    prem_rep = """    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    # LacViet: Greeting & Arrival buttons on CompactCarBottomBar
    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v0}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v0

    const-wide v1, 0xff14b8a6L

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v1

    const/4 v3, 0x0

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0xc30

    const/4 v7, 0x4

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v0

    const-wide v1, 0xfff59e0bL

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v1

    const/4 v3, 0x0

    sget-object v4, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v4, Lkotlin/jvm/functions/Function0;

    move-object/from16 v5, p9

    const/16 v6, 0xc30

    const/4 v7, 0x4

    invoke-static/range {v0 .. v7}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 208
    invoke-static/range {p9 .. p9}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V"""
    tp = replace_once(tp, prem_anchor, prem_rep, "PremiumDashboardsKt CompactCarBottomBar buttons")
    open(pp, "w", encoding="utf-8").write(tp)
    print("    * Patched PremiumDashboardsKt.smali (dock buttons)")

    # 5. DesktopDockKt (global dock): add Greeting & Arrival buttons after DockMedia
    pd = os.path.join(car_dir, "DesktopDockKt.smali")
    td = open(pd, "r", encoding="utf-8").read()
    dd_anchor = """    invoke-static/range {v0 .. v6}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockMedia-aM-cp0Q(Lnet/prototux/aare/host/CarRuntime;JFZLandroidx/compose/runtime/Composer;I)V

    invoke-interface {v14}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V"""
    dd_rep = """    invoke-static/range {v0 .. v6}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockMedia-aM-cp0Q(Lnet/prototux/aare/host/CarRuntime;JFZLandroidx/compose/runtime/Composer;I)V

    # LacViet: Greeting & Arrival buttons on global DesktopDock
    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v0}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xff14b8a6L

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    move-object/from16 v15, v14

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {v10 .. v17}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v10

    const-wide v11, 0xfff59e0bL

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v11

    const/4 v13, 0x0

    sget-object v14, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v14, Lkotlin/jvm/functions/Function0;

    const/16 v16, 0xc30

    const/16 v17, 0x4

    invoke-static/range {v10 .. v17}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    move-object/from16 v14, v15

    invoke-interface {v14}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V"""
    td = replace_once(td, dd_anchor, dd_rep, "DesktopDockKt LacViet buttons")
    open(pd, "w", encoding="utf-8").write(td)
    print("    * Patched DesktopDockKt.smali (dock buttons)")

    # 6. Account.smali: grant ownership of vip_garage_3 alongside vip_garage
    p_acc = os.path.join(smali4_dir, "net", "prototux", "aare", "account", "Account.smali")
    t_acc = open(p_acc, "r", encoding="utf-8").read()
    t_acc = replace_once(
        t_acc,
        """    const-string/jumbo v0, "vip_garage"

    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z""",
        """    const-string/jumbo v0, "vip_garage"

    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z

    const-string/jumbo v0, "vip_garage_3"

    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z""",
        "Account.smali unlock vip_garage_3",
    )
    open(p_acc, "w", encoding="utf-8").write(t_acc)
    print("    * Patched Account.smali (unlocked vip_garage_3)")

    # 7. DashboardStoreScreenKt.smali: show both ★ VIP 1 and ★ VIP 3 in Bảng lái catalog
    p_ds = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "DashboardStoreScreenKt.smali")
    t_ds = open(p_ds, "r", encoding="utf-8").read()
    t_ds = replace_once(
        t_ds,
        """    const/4 v0, 0x1

    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;""",
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;""",
        "DashboardStoreScreenKt catalog size 1 -> 2",
    )
    t_ds = replace_once(
        t_ds,
        """    const/4 v1, 0x0

    aput-object v3, v0, v1

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const/4 v1, 0x0

    aput-object v3, v0, v1

    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;

    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v1}, Landroidx/compose/material/icons/rounded/StarKt;->getStar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v5

    const-wide v1, 0xfff5c451L

    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v6

    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage_3:I

    const/4 v9, 0x1

    const/4 v10, 0x0

    const-string/jumbo v11, "\\u2605 VIP 3"

    const/4 v12, 0x0

    const/4 v13, 0x0

    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V

    const/4 v1, 0x1

    aput-object v3, v0, v1

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "DashboardStoreScreenKt add ★ VIP 3 card",
    )
    open(p_ds, "w", encoding="utf-8").write(t_ds)
    print("    * Patched DashboardStoreScreenKt.smali (added ★ VIP 3 alongside ★ VIP 1)")

    # 8. DashboardStyle$Companion.byId: map "vip_garage_3" -> VIP_GARAGE_3, else VIP_GARAGE
    p_dc = os.path.join(car_dir, "DashboardStyle$Companion.smali")
    t_dc = open(p_dc, "r", encoding="utf-8").read()
    t_dc = replace_once(
        t_dc,
        """.method public final byId(Ljava/lang/String;)Lnet/prototux/aare/ui/car/DashboardStyle;
    .registers 2

    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object p0
.end method""",
        """.method public final byId(Ljava/lang/String;)Lnet/prototux/aare/ui/car/DashboardStyle;
    .registers 3

    const-string/jumbo v0, "vip_garage_3"

    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_ret_vip1

    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0

    :cond_ret_vip1
    sget-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    return-object v0
.end method""",
        "DashboardStyle$Companion.byId allow vip_garage_3",
    )
    open(p_dc, "w", encoding="utf-8").write(t_dc)
    print("    * Patched DashboardStyle$Companion.smali (byId maps vip_garage_3)")

    # 9. Settings.getDashboardStyle: read real SharedPreferences "dashboard_style" (default "vip_garage")
    p_set = os.path.join(smali4_dir, "net", "prototux", "aare", "Settings.smali")
    t_set = open(p_set, "r", encoding="utf-8").read()
    t_set = replace_once(
        t_set,
        """.method public final getDashboardStyle()Ljava/lang/String;
    .registers 2

    const-string/jumbo v0, "vip_garage"

    return-object v0
.end method""",
        """.method public final getDashboardStyle()Ljava/lang/String;
    .registers 4

    iget-object v0, p0, Lnet/prototux/aare/Settings;->prefs:Landroid/content/SharedPreferences;

    const-string v1, "dashboard_style"

    const-string/jumbo v2, "vip_garage"

    invoke-interface {v0, v1, v2}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    if-nez v0, :cond_ret

    return-object v2

    :cond_ret
    return-object v0
.end method""",
        "Settings.getDashboardStyle read real SharedPreferences",
    )
    open(p_set, "w", encoding="utf-8").write(t_set)
    print("    * Patched Settings.smali (getDashboardStyle reads prefs)")


def main() -> None:
    t0 = time.time()
    assert os.path.isfile(SRC_APK), f"Missing source APK: {SRC_APK}"

    smali4_dir = os.path.join(WORK_DIR, "smali4")
    dex_dir = os.path.join(WORK_DIR, "dex")
    # Fresh disassemble from original v1.1.1 classes4.dex so script is 100% idempotent
    if os.path.exists(smali4_dir):
        shutil.rmtree(smali4_dir)
    if os.path.exists(dex_dir):
        shutil.rmtree(dex_dir)
    os.makedirs(smali4_dir, exist_ok=True)
    os.makedirs(dex_dir, exist_ok=True)

    print("[*] Extracting classes4.dex from VauPlayAuto_v1.1.1_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as z:
        z.extract("classes4.dex", dex_dir)

    print("[*] Disassembling v1.1.1 classes4.dex (baksmali)...")
    run_step(
        [JAVA_EXE, "-jar", BAKSMALI_JAR, "d", os.path.join(dex_dir, "classes4.dex"), "-o", smali4_dir],
        "baksmali v1.1.1 classes4.dex",
    )

    print("[*] Compiling & injecting standalone passenger voice + car-door-open icon...")
    compile_standalone_mods(smali4_dir)

    print("[*] Patching VIP 3 (2 frames: Car 0.34f + App 0.66f + Đổi app) & all docks...")
    patch_v111_smali(smali4_dir)

    patched_dex = os.path.join(dex_dir, "classes4_patched.dex")
    print("[*] Assembling patched classes4.dex (smali)...")
    run_step([JAVA_EXE, "-jar", SMALI_JAR, "a", smali4_dir, "-o", patched_dex], "smali assemble classes4.dex")

    print("[*] Validating DEX checksum & header (dexdump -c)...")
    run_step([DEXDUMP_EXE, "-c", patched_dex], "dexdump -c")

    # Package new APK copying EVERY entry from VauPlayAuto_v1.1.1_VIP.apk verbatim
    # except classes4.dex (replaced), META-INF/*.SF|RSA|DSA|MF (re-signed),
    # and adding assets/passenger_greeting.mp3 + assets/passenger_arrival.mp3 (STORED)
    unsigned_apk = os.path.join(WORK_DIR, "unsigned.apk")
    aligned_apk = os.path.join(WORK_DIR, "aligned.apk")
    for p in (unsigned_apk, aligned_apk, OUT_APK):
        if os.path.exists(p):
            os.remove(p)

    greet_mp3 = os.path.join(ASSETS_EXTRA_DIR, "passenger_greeting.mp3")
    arrive_mp3 = os.path.join(ASSETS_EXTRA_DIR, "passenger_arrival.mp3")
    assert os.path.isfile(greet_mp3), f"Missing {greet_mp3}"
    assert os.path.isfile(arrive_mp3), f"Missing {arrive_mp3}"

    print("[*] Repackaging APK verbatim from VauPlayAuto_v1.1.1_VIP.apk...")
    with zipfile.ZipFile(SRC_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            # Skip old APK signatures (apksigner will recreate them)
            if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC", ".MF")):
                continue
            if name == "classes4.dex":
                zi = zipfile.ZipInfo("classes4.dex")
                zi.compress_type = info.compress_type
                zi.date_time = info.date_time
                with open(patched_dex, "rb") as f:
                    zout.writestr(zi, f.read(), compress_type=info.compress_type)
                continue
            if name in ("assets/passenger_greeting.mp3", "assets/passenger_arrival.mp3"):
                continue
            data = zin.read(name)
            zi = zipfile.ZipInfo(name)
            zi.compress_type = info.compress_type
            zi.date_time = info.date_time
            zi.external_attr = info.external_attr
            zout.writestr(zi, data, compress_type=info.compress_type)

        # Add passenger audio MP3s UNCOMPRESSED (ZIP_STORED) for AssetManager.openFd()
        for asset_path, local_path in (
            ("assets/passenger_greeting.mp3", greet_mp3),
            ("assets/passenger_arrival.mp3", arrive_mp3),
        ):
            zi = zipfile.ZipInfo(asset_path)
            zi.compress_type = zipfile.ZIP_STORED
            with open(local_path, "rb") as f:
                zout.writestr(zi, f.read(), compress_type=zipfile.ZIP_STORED)

    print("[*] Aligning APK (zipalign -P 16 4)...")
    run_step([ZIPALIGN_EXE, "-f", "-P", "16", "4", unsigned_apk, aligned_apk], "zipalign")

    print("[*] Signing APK (v1 + v2 + v3)...")
    run_step(
        [
            APKSIGNER_BAT,
            "sign",
            "--ks", KEYSTORE,
            "--ks-pass", f"pass:{KEYSTORE_PASS}",
            "--ks-key-alias", KEY_ALIAS,
            "--key-pass", f"pass:{KEYSTORE_PASS}",
            "--v1-signing-enabled", "true",
            "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true",
            "--out", OUT_APK,
            aligned_apk,
        ],
        "apksigner sign",
    )

    print("[*] Verifying output APK...")
    run_step([ZIPALIGN_EXE, "-c", "-P", "16", "4", OUT_APK], "zipalign verify")
    run_step([APKSIGNER_BAT, "verify", "--verbose", OUT_APK], "apksigner verify")
    run_step([AAPT2_EXE, "dump", "badging", OUT_APK], "aapt2 dump badging")

    with zipfile.ZipFile(OUT_APK, "r") as z:
        for mp3 in ("assets/passenger_greeting.mp3", "assets/passenger_arrival.mp3"):
            info = z.getinfo(mp3)
            assert info.compress_type == zipfile.ZIP_STORED, f"{mp3} must be ZIP_STORED"
        c4 = z.read("classes4.dex")
        for sym in (
            b"VauPlayPassengerVoice",
            b"VauPlayPassengerAction",
            b"VauPlayIcons",
            b"getCarDoorOpen",
            b"passenger_greeting.mp3",
            b"passenger_arrival.mp3",
            b"DashVipGarage3Kt",
        ):
            assert sym in c4, f"Missing symbol in classes4.dex: {sym}"

    size = os.path.getsize(OUT_APK)
    print(f"[+] DONE in {time.time() - t0:.1f}s -> {OUT_APK} ({size:,} bytes / {size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
