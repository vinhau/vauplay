import os
import re

BASE = r"C:\Users\Admin\.gemini\antigravity\scratch\vauplay_auto_clone"
HERO_SRC = r"C:\Users\Admin\.gemini\antigravity\brain\9974ab39-c721-487a-9529-a0e9f764367c\luxury_navy_coupe_showroom_v2_1798769712837.jpg"

with open(os.path.join(BASE, "make_v161.py"), "r", encoding="utf-8") as f:
    src = f.read()

# Bump version -> 1.6.2 / 10602 / 0x296a
src = src.replace("VauPlayAuto_v1.6.1_VIP.apk", "VauPlayAuto_v1.6.2_VIP.apk")
src = src.replace("build_v161_run", "build_v162_run")
src = src.replace('NEW_VER_NAME = "1.6.1"', 'NEW_VER_NAME = "1.6.2"')
src = src.replace("NEW_VER_CODE = 10601", "NEW_VER_CODE = 10602")
src = src.replace('NEW_VER_CODE_HEX = "0x2969"', 'NEW_VER_CODE_HEX = "0x296a"')
src = src.replace("v1.6.1", "v1.6.2")

# Add new showroom Java files
anchor_java = 'os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayMapHudYtBarView.java"),'
add_java = anchor_java + """
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomNavBar.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomHomeView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomHomeBridge.java"),"""
assert src.count(anchor_java) == 1, "anchor_java"
src = src.replace(anchor_java, add_java, 1)

# Add cleanup prefixes
anchor_pref = '"VauPlayMapHudYtBarView",'
add_pref = anchor_pref + '\n        "VauPlayShowroom",'
assert src.count(anchor_pref) == 1, "anchor_pref"
src = src.replace(anchor_pref, add_pref, 1)

# Append Compose hosts right inside write_compose_hosts
anchor_host = '    open(os.path.join(vp_dir, "VauPlayRightDockHost.smali"), "w", encoding="utf-8").write(right_dock_host)'
extra_hosts = anchor_host + r'''

    # Showroom Home Host (full-bleed)
    showroom_home_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomHomeHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/State;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415591

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->homeFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxSize$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    if-eqz p1, :cond_null_st

    invoke-interface {p1}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object v4

    :cond_null_st
    invoke-static {p0, v4}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->homeUpdater(Lkotlin/jvm/functions/Function0;Ljava/lang/Object;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomHomeHost.smali"), "w", encoding="utf-8").write(showroom_home_host)

    # Showroom Floating Glass Bottom Nav Bar Host
    showroom_nav_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarHost;
.super Ljava/lang/Object;


# direct methods
.method public static final render(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x56415592

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->navFactory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeBridge;->navUpdater(Ljava/lang/Object;Lkotlin/jvm/functions/Function1;)Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p2

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomNavBarHost.smali"), "w", encoding="utf-8").write(showroom_nav_host)
'''
assert src.count(anchor_host) == 1, "anchor_host"
src = src.replace(anchor_host, extra_hosts, 1)

# Add patch function and call it before assembling classes4.dex
patch_fn = r'''

def patch_showroom_phone_ui(smali4_dir):
    # 1) Upgrade PhoneDark palette in CarThemeKt.smali & force luxury dark showroom theme globally
    theme_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "theme", "CarThemeKt.smali")
    tt = open(theme_p, "r", encoding="utf-8").read()
    color_swaps = [
        ("0xff2f6bffL", "0xff38bdf8L"),   # PhoneBlue -> electric cyan-blue
        ("0xff8eb1ffL", "0xff4cc3ffL"),   # primary
        ("0xff00225fL", "0xff062742L"),   # onPrimary
        ("0xff1e46b8L", "0xff0f4c81L"),   # primaryContainer
        ("0xffdce6ffL", "0xffe0f2feL"),   # onPrimaryContainer
        ("0xff26407fL", "0xff153454L"),   # secondaryContainer
        ("0xff0b0f19L", "0xff060b14L"),   # background/surface obsidian navy
        ("0xffe3e7f2L", "0xfff1f5f9L"),   # onSurface crisp white-slate
        ("0xff242b3bL", "0xff132238L"),   # surfaceVariant
        ("0xffa9b2c6L", "0xff9fb4ccL"),   # onSurfaceVariant
        ("0xff070a12L", "0xff050911L"),   # surfaceContainerLowest
        ("0xff111725L", "0xff0b1626L"),   # surfaceContainerLow
        ("0xff151c2cL", "0xff0e1b2eL"),   # surfaceContainer (cards)
        ("0xff1c2436L", "0xff14253dL"),   # surfaceContainerHigh
        ("0xff242d42L", "0xff1c3250L"),   # surfaceContainerHighest
        ("0xff6d778cL", "0xff486588L"),   # outline
        ("0xff2c3446L", "0xff1f3654L"),   # outlineVariant
    ]
    swapped = 0
    for old_c, new_c in color_swaps:
        if old_c in tt:
            tt = tt.replace(old_c, new_c)
            swapped += 1
    tt = replace_once(
        tt,
        "if-eqz p0, :cond_53\n\n    .line 141\n    sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;",
        "sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;\n\n    goto :goto_55\n\n    if-eqz p0, :cond_53\n\n    .line 141\n    sget-object v0, Lnet/prototux/aare/ui/theme/CarThemeKt;->PhoneDark:Landroidx/compose/material3/ColorScheme;",
        "PhoneTheme force PhoneDark",
    )
    open(theme_p, "w", encoding="utf-8").write(tt)
    print(f"    * Patched CarThemeKt.PhoneDark ({swapped} obsidian-blue tokens, forced PhoneDark globally)")

    # 2) Redirect PhoneHomeKt.PhoneBottomBar -> VauPlayShowroomNavBarHost (floating glass pill bar)
    ph_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "PhoneHomeKt.smali")
    ph = open(ph_p, "r", encoding="utf-8").read()
    m_pb = re.search(
        r"(\.method public static final PhoneBottomBar\(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I\)V.*?\.end method)",
        ph,
        re.S,
    )
    if not m_pb:
        raise RuntimeError("PhoneBottomBar not found in PhoneHomeKt.smali")
    new_pb = """.method public static final PhoneBottomBar(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
    .registers 6

    const v0, 0x56415593

    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;

    move-result-object v0

    invoke-static {p0, p1, v0}, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarHost;->render(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;)V

    invoke-interface {v0}, Landroidx/compose/runtime/Composer;->endRestartGroup()Landroidx/compose/runtime/ScopeUpdateScope;

    move-result-object v0

    if-eqz v0, :cond_end_pb

    new-instance v1, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;

    invoke-direct {v1, p0, p1, p3}, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;-><init>(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;I)V

    invoke-interface {v0, v1}, Landroidx/compose/runtime/ScopeUpdateScope;->updateScope(Lkotlin/jvm/functions/Function2;)V

    :cond_end_pb
    return-void
.end method"""
    ph = ph[:m_pb.start()] + new_pb + ph[m_pb.end():]
    open(ph_p, "w", encoding="utf-8").write(ph)

    vp_dir = os.path.join(smali4_dir, "net", "prototux", "aare", "vauplay")
    upd_smali = """.class public final Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function2;

.field private final tab:Lnet/prototux/aare/ui/PhoneTab;
.field private final onTab:Lkotlin/jvm/functions/Function1;
.field private final changed:I

.method public constructor <init>(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;I)V
    .registers 4
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->tab:Lnet/prototux/aare/ui/PhoneTab;
    iput-object p2, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->onTab:Lkotlin/jvm/functions/Function1;
    iput p3, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->changed:I
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 6
    check-cast p1, Landroidx/compose/runtime/Composer;
    check-cast p2, Ljava/lang/Integer;
    iget-object v0, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->tab:Lnet/prototux/aare/ui/PhoneTab;
    iget-object v1, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->onTab:Lkotlin/jvm/functions/Function1;
    iget v2, p0, Lnet/prototux/aare/vauplay/VauPlayShowroomNavBarUpdate;->changed:I
    or-int/lit8 v2, v2, 0x1
    invoke-static {v0, v1, p1, v2}, Lnet/prototux/aare/ui/PhoneHomeKt;->PhoneBottomBar(Lnet/prototux/aare/ui/PhoneTab;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method
"""
    open(os.path.join(vp_dir, "VauPlayShowroomNavBarUpdate.smali"), "w", encoding="utf-8").write(upd_smali)
    print("    * Patched PhoneHomeKt.PhoneBottomBar -> VauPlayShowroomNavBarHost (floating glass pill dock)")

    # 3) Render VauPlayShowroomHomeHost when PhoneTab == HOME in MainActivityKt.Home$lambda$24$1$0$1
    ma_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "MainActivityKt.smali")
    ma = open(ma_p, "r", encoding="utf-8").read()
    ma_anchor = """    .line 305
    :cond_54
    sget-object v3, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    ma_repl = """    .line 305
    :cond_54
    sget-object v3, Lnet/prototux/aare/ui/PhoneTab;->HOME:Lnet/prototux/aare/ui/PhoneTab;

    if-ne v1, v3, :cond_not_showroom_home

    invoke-static {p0, p1, v10}, Lnet/prototux/aare/vauplay/VauPlayShowroomHomeHost;->render(Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/State;Landroidx/compose/runtime/Composer;)V

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z

    move-result v3

    if-eqz v3, :cond_sr_done

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->traceEventEnd()V

    :cond_sr_done
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0

    :cond_not_showroom_home
    sget-object v3, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;"""
    ma = replace_once(ma, ma_anchor, ma_repl, "MainActivityKt showroom HOME branch")
    open(ma_p, "w", encoding="utf-8").write(ma)
    print("    * Patched MainActivityKt.Home -> VauPlayShowroomHomeHost on PhoneTab.HOME")
'''

asm_anchor = '    print("[*] Assembling & verifying classes4.dex...")'
assert src.count(asm_anchor) == 1, "asm_anchor"
src = src.replace(asm_anchor, "    patch_showroom_phone_ui(smali4_dir)\n" + asm_anchor, 1)

hero_copy_code = """
    hero_dst = os.path.join(dec_dir, "res", "drawable-nodpi", "vau_hero_car.jpg")
    os.makedirs(os.path.dirname(hero_dst), exist_ok=True)
    shutil.copy2(r\"""" + HERO_SRC + r"""", hero_dst)
    print("    * Bundled res/drawable-nodpi/vau_hero_car.jpg")
"""
apktool_b_anchor = '    res_apk = os.path.join(WORK_DIR, "res_updated.apk")'
assert src.count(apktool_b_anchor) == 1, "apktool_b_anchor"
src = src.replace(apktool_b_anchor, hero_copy_code + apktool_b_anchor, 1)

main_anchor = "def main():"
assert src.count(main_anchor) == 1, "main_anchor"
src = src.replace(main_anchor, patch_fn + "\n\n" + main_anchor, 1)

out_path = os.path.join(BASE, "make_v162.py")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(src)
print("Generated make_v162.py successfully!")
