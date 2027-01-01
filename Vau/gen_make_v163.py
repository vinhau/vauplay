import os

BASE = r"C:\Users\Admin\.gemini\antigravity\scratch\vauplay_auto_clone"
with open(os.path.join(BASE, "make_v162.py"), "r", encoding="utf-8") as f:
    src = f.read()

# Bump version -> 1.6.3 / 10603 / 0x296b
src = src.replace("VauPlayAuto_v1.6.2_VIP.apk", "VauPlayAuto_v1.6.3_VIP.apk")
src = src.replace("build_v162_run", "build_v163_run")
src = src.replace('NEW_VER_NAME = "1.6.2"', 'NEW_VER_NAME = "1.6.3"')
src = src.replace("NEW_VER_CODE = 10602", "NEW_VER_CODE = 10603")
src = src.replace('NEW_VER_CODE_HEX = "0x296a"', 'NEW_VER_CODE_HEX = "0x296b"')
src = src.replace("v1.6.2", "v1.6.3")

# Remove assets/vau_hero_car.jpg packing and res copy so APK stays clean & light
old_res_copy = '''    hero_dst = os.path.join(dec_dir, "res", "drawable-nodpi", "vau_hero_car.jpg")
    os.makedirs(os.path.dirname(hero_dst), exist_ok=True)
    shutil.copy2(r"C:\\Users\\Admin\\.gemini\\antigravity\\brain\\9974ab39-c721-487a-9529-a0e9f764367c\\luxury_navy_coupe_showroom_v2_1798769712837.jpg", hero_dst)
    print("    * Bundled res/drawable-nodpi/vau_hero_car.jpg")'''
if old_res_copy in src:
    src = src.replace(old_res_copy, "")

old_asset_pack = '''        # Bundle luxury showroom hero coupe directly into assets/vau_hero_car.jpg (zero R.id dependency)
        hero_zi = zipfile.ZipInfo("assets/vau_hero_car.jpg")
        hero_zi.compress_type = zipfile.ZIP_STORED
        with open(r"C:\\Users\\Admin\\.gemini\\antigravity\\brain\\9974ab39-c721-487a-9529-a0e9f764367c\\luxury_navy_coupe_showroom_v2_1798769712837.jpg", "rb") as hf:
            zout.writestr(hero_zi, hf.read())
        print("    * Packed assets/vau_hero_car.jpg into APK")'''
if old_asset_pack in src:
    src = src.replace(old_asset_pack, "")

# Replace step 3 in patch_showroom_phone_ui:
# Instead of overriding PhoneTab.HOME with VauPlayShowroomHomeHost, keep 100% of original Compose Home UI
# and upgrade ONLY the HeroCard/Status gradients in PhoneHomeKt.smali to luxury obsidian-navy/emerald!
old_home_patch = '''    # 3) Render VauPlayShowroomHomeHost when PhoneTab == HOME in MainActivityKt.Home$lambda$24$1$0$1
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
    print("    * Patched MainActivityKt.Home -> VauPlayShowroomHomeHost on PhoneTab.HOME")'''

new_home_patch = '''    # 3) Keep 100% original Compose Home UI & features — only refine HeroCard gradients to luxury obsidian-blue
    ph2 = open(ph_p, "r", encoding="utf-8").read()
    hero_swaps = [
        ("0xff1d4ed8L", "0xff1a649eL"),   # waiting hero top: harsh royal blue -> luxury metallic ocean blue
        ("0xff4c1d95L", "0xff0b2240L"),   # waiting hero bottom: purple -> deep obsidian navy
        ("0xff0e7c57L", "0xff0b6e56L"),   # connected hero top: refined emerald
        ("0xff083d2dL", "0xff062620L"),   # connected hero bottom: deep obsidian emerald
        ("0xff14213dL", "0xff0e1b2eL"),   # card tint alignment
    ]
    hcnt = 0
    for old_c, new_c in hero_swaps:
        if old_c in ph2:
            ph2 = ph2.replace(old_c, new_c)
            hcnt += 1
    open(ph_p, "w", encoding="utf-8").write(ph2)
    print(f"    * Restored original Compose Home UI; upgraded {hcnt} HeroCard luxury gradient tokens")'''

assert src.count(old_home_patch) == 1, "old_home_patch not found"
src = src.replace(old_home_patch, new_home_patch, 1)

out_path = os.path.join(BASE, "make_v163.py")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(src)
print("Generated make_v163.py successfully!")
