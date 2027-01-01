import os

BASE = r"C:\Users\Admin\.gemini\antigravity\scratch\vauplay_auto_clone"
with open(os.path.join(BASE, "make_v166.py"), "r", encoding="utf-8") as f:
    src = f.read()

# Bump version -> 1.6.7 / 10607 / 0x296f
src = src.replace("VauPlayAuto_v1.6.6_VIP.apk", "VauPlayAuto_v1.6.7_VIP.apk")
src = src.replace("build_v166_run", "build_v167_run")
src = src.replace('NEW_VER_NAME = "1.6.6"', 'NEW_VER_NAME = "1.6.7"')
src = src.replace("NEW_VER_CODE = 10606", "NEW_VER_CODE = 10607")
src = src.replace('NEW_VER_CODE_HEX = "0x296e"', 'NEW_VER_CODE_HEX = "0x296f"')
src = src.replace("v1.6.6", "v1.6.7")

# Add VauPlayLeftDialAlertView.java to javac list
anchor_java = 'os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAutoBugReporter.java"),'
add_java = anchor_java + """
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayLeftDialAlertView.java"),"""
assert src.count(anchor_java) == 1, "anchor_java"
src = src.replace(anchor_java, add_java, 1)

# Cleanup prefix
anchor_pref = '"VauPlayAutoBugReporter",'
add_pref = anchor_pref + '\n        "VauPlayLeftDialAlert",'
assert src.count(anchor_pref) == 1, "anchor_pref"
src = src.replace(anchor_pref, add_pref, 1)

# Emit VauPlayLeftDialAlertHost.smali right after VauPlayRightDockHost
anchor_host = '    open(os.path.join(vp_dir, "VauPlayRightDockHost.smali"), "w", encoding="utf-8").write(right_dock_host)'
left_alert_host = anchor_host + r'''

    # Left Speedometer Dial Alert Overlay Host (shows ALL Waze Mod alerts bottom-center inside left dial)
    left_alert_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V
    .registers 8

    const v0, 0x56415597

    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    move-object v1, p0

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p1

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayLeftDialAlertHost.smali"), "w", encoding="utf-8").write(left_alert_host)
'''
assert src.count(anchor_host) == 1, "anchor_host"
src = src.replace(anchor_host, left_alert_host, 1)

# Place VauPlayLeftDialAlertHost right on top of the Left Speedometer Dial (same align/padding/size!)
anchor_left_end = """    invoke-static/range {v5 .. v12}, Lnet/prototux/aare/ui/car/DashMapDualDialKt;->DualSpeedDial-aoAMqTM(ILjava/lang/String;IZZFLandroidx/compose/runtime/Composer;I)V

    move-object/from16 v12, p9

    invoke-interface {v12}, Landroidx/compose/runtime/Composer;->endNode()V"""
new_left_end = anchor_left_end + """

    # 1b) LEFT DIAL ALERT PILL overlay (bottom-center INSIDE the Left Speedometer Dial)
    sget-object v5, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v5, Landroidx/compose/ui/Modifier;

    sget-object v6, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;

    invoke-virtual {v6}, Landroidx/compose/ui/Alignment$Companion;->getTopStart()Landroidx/compose/ui/Alignment;

    move-result-object v6

    move-object/from16 v7, p0

    invoke-interface {v7, v5, v6}, Landroidx/compose/foundation/layout/BoxWithConstraintsScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;

    move-result-object v13

    invoke-static {v3}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v14

    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v15

    const/16 v16, 0x0

    const/16 v17, 0x0

    invoke-static/range {v13 .. v17}, Landroidx/compose/foundation/layout/PaddingKt;->padding-qDBjuR0(Landroidx/compose/ui/Modifier;FFFF)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v6

    invoke-static {v5, v6}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;

    move-result-object v5

    invoke-static {v5, v12}, Lnet/prototux/aare/vauplay/VauPlayLeftDialAlertHost;->render(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;)V"""
assert src.count(anchor_left_end) == 1, "anchor_left_end"
src = src.replace(anchor_left_end, new_left_end, 1)

# Remove external "Xuất file log" (setup_log_save) TextButton call in LogCard while preserving all registers!
anchor_log_fix = 'print("    * Tightened Home spacing (16dp -> 10dp) so header sits snugly above HeroCard")'
extra_log_fix = anchor_log_fix + r'''

    # 8) Remove external "Xuất file log" (setup_log_save) TextButton from LogCard; keep only "Xuất file log nội bộ"
    old_save_btn = """    sget-object v1, Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;->INSTANCE:Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;

    invoke-virtual {v1}, Lnet/prototux/aare/ui/ComposableSingletons$MainActivityKt;->getLambda$1013082093$app()Lkotlin/jvm/functions/Function3;

    move-result-object v9

    const/high16 v11, 0x30000000

    const/16 v12, 0x1fe

    const/4 v1, 0x0

    const/4 v2, 0x0

    move-object/from16 v33, v3

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    move-object/from16 v14, v33

    move/from16 v15, v36

    move-object/from16 v13, v38

    invoke-static/range {v0 .. v12}, Landroidx/compose/material3/ButtonKt;->TextButton(Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;ZLandroidx/compose/ui/graphics/Shape;Landroidx/compose/material3/ButtonColors;Landroidx/compose/material3/ButtonElevation;Landroidx/compose/foundation/BorderStroke;Landroidx/compose/foundation/layout/PaddingValues;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V"""
    new_save_btn = """    move-object/from16 v33, v3

    move-object/from16 v14, v33

    move/from16 v15, v36

    move-object/from16 v13, v38"""
    ma_t = open(ma_p, "r", encoding="utf-8").read()
    ma_t = replace_once(ma_t, old_save_btn, new_save_btn, "Remove external setup_log_save TextButton in LogCard")
    open(ma_p, "w", encoding="utf-8").write(ma_t)
    print("    * Removed external Xuất file log button; kept only Xuất file log nội bộ")'''
assert src.count(anchor_log_fix) == 1, "anchor_log_fix"
src = src.replace(anchor_log_fix, extra_log_fix, 1)

# Update log_send string label in values-vi/strings.xml -> "Xuất file log nội bộ"
anchor_vi = 'print("    * Updated values-vi/strings.xml: Bảng lái -> Giao diện")'
extra_vi = anchor_vi + r'''
        s_txt = s_txt.replace('<string name="log_send">Xuất file log</string>', '<string name="log_send">Xuất file log nội bộ</string>')
        open(vi_strings, "w", encoding="utf-8").write(s_txt)
        print("    * Updated values-vi/strings.xml: log_send -> Xuất file log nội bộ")'''
assert src.count(anchor_vi) == 1, "anchor_vi"
src = src.replace(anchor_vi, extra_vi, 1)

out_path = os.path.join(BASE, "make_v167.py")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(src)
print("Generated make_v167.py successfully!")
