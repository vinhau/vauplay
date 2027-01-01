import os
import re

BASE = r"C:\Users\Admin\.gemini\antigravity\scratch\vauplay_auto_clone"
with open(os.path.join(BASE, "make_v165.py"), "r", encoding="utf-8") as f:
    src = f.read()

# Bump version -> 1.6.6 / 10606 / 0x296e
src = src.replace("VauPlayAuto_v1.6.5_VIP.apk", "VauPlayAuto_v1.6.6_VIP.apk")
src = src.replace("build_v165_run", "build_v166_run")
src = src.replace('NEW_VER_NAME = "1.6.5"', 'NEW_VER_NAME = "1.6.6"')
src = src.replace("NEW_VER_CODE = 10605", "NEW_VER_CODE = 10606")
src = src.replace('NEW_VER_CODE_HEX = "0x296d"', 'NEW_VER_CODE_HEX = "0x296e"')
src = src.replace("v1.6.5", "v1.6.6")

# Add SendLogDialog VerifyError fix + tighter Home spacing (header closer to Chưa kết nối card)
anchor_hook = 'print("    * Hooked VauPlayAutoBugReporter.install(Context) into AareApp.onCreate()")'
extra = anchor_hook + r'''

    # 6) Fix AccountScreensKt$SendLogDialog$1$1$1$1 VerifyError (dangling move-result-object v1 after const-string)
    #    and wire it to VauPlayAutoBugReporter.sendManualReport(ctx, note) -> GitHub bug/<Device>_<Date>.log!
    sl_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "AccountScreensKt$SendLogDialog$1$1$1$1.smali")
    if os.path.exists(sl_p):
        sl_t = open(sl_p, "r", encoding="utf-8").read()
        old_sl = """    const-string v1, "DA_GO_GUI_LOG"

    move-result-object v1"""
        new_sl = """    invoke-static {v3, v4}, Lnet/prototux/aare/vauplay/VauPlayAutoBugReporter;->sendManualReport(Landroid/content/Context;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v1"""
        sl_t = replace_once(sl_t, old_sl, new_sl, "Fix SendLogDialog VerifyError -> VauPlayAutoBugReporter.sendManualReport")
        open(sl_p, "w", encoding="utf-8").write(sl_t)
        print("    * Fixed SendLogDialog VerifyError & wired to VauPlayAutoBugReporter.sendManualReport")

    # 7) Tighten Home LazyColumn vertical spacing slightly (16dp -> 10dp) so Greeting header sits snugly above Chưa kết nối
    ma_p = os.path.join(smali4_dir, "net", "prototux", "aare", "ui", "MainActivityKt.smali")
    ma_t = open(ma_p, "r", encoding="utf-8").read()
    old_sp = """    const/high16 v4, 0x41800000    # 16.0f

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v7

    .line 306
    invoke-static {v3, v7}, Landroidx/compose/foundation/layout/PaddingKt;->PaddingValues-YgX7TsA(FF)Landroidx/compose/foundation/layout/PaddingValues;

    move-result-object v11

    .line 307
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 4824
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    new_sp = """    const/high16 v4, 0x41200000    # 10.0f

    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F

    move-result v7

    .line 306
    invoke-static {v3, v7}, Landroidx/compose/foundation/layout/PaddingKt;->PaddingValues-YgX7TsA(FF)Landroidx/compose/foundation/layout/PaddingValues;

    move-result-object v11

    .line 307
    sget-object v3, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;

    .line 4824
    invoke-static {v4}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F"""
    ma_t = replace_once(ma_t, old_sp, new_sp, "Tighten Home header-to-HeroCard spacing (16dp -> 10dp)")
    open(ma_p, "w", encoding="utf-8").write(ma_t)
    print("    * Tightened Home spacing (16dp -> 10dp) so header sits snugly above HeroCard")'''

assert src.count(anchor_hook) == 1, "anchor_hook"
src = src.replace(anchor_hook, extra, 1)

out_path = os.path.join(BASE, "make_v166.py")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(src)
print("Generated make_v166.py successfully!")
