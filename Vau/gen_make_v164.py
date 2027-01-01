import os
import re

BASE = r"C:\Users\Admin\.gemini\antigravity\scratch\vauplay_auto_clone"
with open(os.path.join(BASE, "make_v163.py"), "r", encoding="utf-8") as f:
    src = f.read()

# Bump version -> 1.6.4 / 10604 / 0x296c
src = src.replace("VauPlayAuto_v1.6.3_VIP.apk", "VauPlayAuto_v1.6.4_VIP.apk")
src = src.replace("build_v163_run", "build_v164_run")
src = src.replace('NEW_VER_NAME = "1.6.3"', 'NEW_VER_NAME = "1.6.4"')
src = src.replace("NEW_VER_CODE = 10603", "NEW_VER_CODE = 10604")
src = src.replace('NEW_VER_CODE_HEX = "0x296b"', 'NEW_VER_CODE_HEX = "0x296c"')
src = src.replace("v1.6.3", "v1.6.4")

# Add new Java files
anchor_java = 'os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayShowroomHomeBridge.java"),'
add_java = anchor_java + """
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayGreetingHeaderView.java"),
        os.path.join(MODS_V111_SRC, "net", "prototux", "aare", "vauplay", "VauPlayAutoBugReporter.java"),"""
assert src.count(anchor_java) == 1, "anchor_java"
src = src.replace(anchor_java, add_java, 1)

# Cleanup prefixes
anchor_pref = '"VauPlayShowroom",'
add_pref = anchor_pref + '\n        "VauPlayGreetingHeader",\n        "VauPlayAutoBugReporter",'
assert src.count(anchor_pref) == 1, "anchor_pref"
src = src.replace(anchor_pref, add_pref, 1)

# Add greeting header patch + AareApp.onCreate bug reporter hook inside patch_showroom_phone_ui
anchor_end_patch = 'print(f"    * Restored original Compose Home UI; upgraded {hcnt} HeroCard luxury gradient tokens")'
extra_patch = anchor_end_patch + r'''

    # 4) Replace PhoneHomeKt.HomeHeader -> VauPlayGreetingHeaderHost (Sun/Moon icon + Chào buổi sáng/chiều/tối)
    ph3 = open(ph_p, "r", encoding="utf-8").read()
    m_hh = re.search(
        r"(\.method public static final HomeHeader\(Landroidx/compose/runtime/Composer;I\)V.*?\.end method)",
        ph3,
        re.S,
    )
    if not m_hh:
        raise RuntimeError("HomeHeader not found in PhoneHomeKt.smali")
    new_hh = """.method public static final HomeHeader(Landroidx/compose/runtime/Composer;I)V
    .registers 4

    const v0, 0x56415595

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;

    move-result-object v0

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderHost;->render(Landroidx/compose/runtime/Composer;)V

    invoke-interface {v0}, Landroidx/compose/runtime/Composer;->endRestartGroup()Landroidx/compose/runtime/ScopeUpdateScope;

    move-result-object v0

    if-eqz v0, :cond_end_hh

    new-instance v1, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;

    invoke-direct {v1, p1}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;-><init>(I)V

    invoke-interface {v0, v1}, Landroidx/compose/runtime/ScopeUpdateScope;->updateScope(Lkotlin/jvm/functions/Function2;)V

    :cond_end_hh
    return-void
.end method"""
    ph3 = ph3[:m_hh.start()] + new_hh + ph3[m_hh.end():]
    open(ph_p, "w", encoding="utf-8").write(ph3)

    hh_host = """.class public final Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderHost;
.super Ljava/lang/Object;

.method public static final render(Landroidx/compose/runtime/Composer;)V
    .registers 7

    const v0, 0x56415596

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderView;->factory()Lkotlin/jvm/functions/Function1;

    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;

    check-cast v1, Landroidx/compose/ui/Modifier;

    const/4 v2, 0x0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-static {v1, v2, v3, v4}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;

    move-result-object v1

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderView;->updater()Lkotlin/jvm/functions/Function1;

    move-result-object v2

    const/16 v4, 0x30

    const/4 v5, 0x0

    move-object v3, p0

    invoke-static/range {v0 .. v5}, Landroidx/compose/ui/viewinterop/AndroidView_androidKt;->AndroidView(Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method
"""
    open(os.path.join(vp_dir, "VauPlayGreetingHeaderHost.smali"), "w", encoding="utf-8").write(hh_host)

    hh_upd = """.class public final Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function2;

.field private final changed:I

.method public constructor <init>(I)V
    .registers 2
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput p1, p0, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;->changed:I
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 4
    check-cast p1, Landroidx/compose/runtime/Composer;
    check-cast p2, Ljava/lang/Integer;
    iget v0, p0, Lnet/prototux/aare/vauplay/VauPlayGreetingHeaderUpdate;->changed:I
    or-int/lit8 v0, v0, 0x1
    invoke-static {p1, v0}, Lnet/prototux/aare/ui/PhoneHomeKt;->HomeHeader(Landroidx/compose/runtime/Composer;I)V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method
"""
    open(os.path.join(vp_dir, "VauPlayGreetingHeaderUpdate.smali"), "w", encoding="utf-8").write(hh_upd)
    print("    * Patched PhoneHomeKt.HomeHeader -> VauPlayGreetingHeaderHost (Sun/Moon greeting)")

    # 5) Hook VauPlayAutoBugReporter.install(this) in AareApp.onCreate()
    app_p = os.path.join(smali4_dir, "net", "prototux", "aare", "AareApp.smali")
    app_t = open(app_p, "r", encoding="utf-8").read()
    hook_anchor = "invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayGlobalKeyboard;->install(Landroid/app/Application;)V"
    hook_repl = hook_anchor + "\n\n    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayAutoBugReporter;->install(Landroid/content/Context;)V"
    app_t = replace_once(app_t, hook_anchor, hook_repl, "AareApp bug reporter install hook")
    open(app_p, "w", encoding="utf-8").write(app_t)
    print("    * Hooked VauPlayAutoBugReporter.install(Context) into AareApp.onCreate()")'''

assert src.count(anchor_end_patch) == 1, "anchor_end_patch"
src = src.replace(anchor_end_patch, extra_patch, 1)

out_path = os.path.join(BASE, "make_v164.py")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(src)
print("Generated make_v164.py successfully!")
