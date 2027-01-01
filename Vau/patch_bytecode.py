import os
import re

# Deterministic bytecode patcher for smali_classes4 (net/prototux/aare/*):
# 0. Base clone patches: com.vauplay.auto, offline Lifetime VIP, strip Firebase/OTA/telemetry, rebrand strings & voice wake words.
# 1. Support -> "Ghi log & Xuất log": replaces SupportCard / AboutScreen support links / send-log with local LogCard & file export.
# 2. 15 Car Paint Colors (+7 including Green SM #00B5AD), offline HSV car recoloring, and < > quick color switchers everywhere.
# 3. Restricts dashboards strictly to the 3 VIP dashboards (vip_garage, vip_garage_2, vip_garage_3).
# 4. Replaces Vietmap Speed Alert with Waze Mod Speed Alert for com.chisadin.linhtinh and com.waze (live install/status + widget/broadcast/notification/GPS speed).

ONLY_3_VIP_DASHBOARDS = [
    "vip_garage",
    "vip_garage_3",
]


def replace_once(text: str, old: str, new: str, label: str = "") -> str:
    cnt = text.count(old)
    assert cnt == 1, f"Expected 1 occurrence for {label or old[:60]!r}, found {cnt}"
    return text.replace(old, new)


def replace_method(smali_text: str, method_header: str, new_body_lines: list[str]) -> str:
    """Replaces an exact `.method ...` block up to `.end method`, asserting exactly 1 match."""
    lines = smali_text.splitlines()
    out = []
    i = 0
    matched = 0
    while i < len(lines):
        if lines[i].strip() == method_header.strip():
            matched += 1
            out.append(lines[i])
            out.extend(new_body_lines)
            i += 1
            while i < len(lines) and lines[i].strip() != ".end method":
                i += 1
            assert i < len(lines), f"Missing .end method for {method_header}"
            out.append(".end method")
            i += 1
        else:
            out.append(lines[i])
            i += 1
    assert matched == 1, f"Expected 1 match for `{method_header}`, found {matched}"
    return "\n".join(out) + "\n"


def insert_before_end_of_methods(smali_text: str, extra_methods_block: str) -> str:
    return smali_text.rstrip() + "\n\n" + extra_methods_block.strip() + "\n"


def patch_build_config(aare_dir: str) -> None:
    p = os.path.join(aare_dir, "BuildConfig.smali")
    txt = open(p, "r", encoding="utf-8").read()
    replacements = {
        '.field public static final APPLICATION_ID:Ljava/lang/String; = "com.trungplay.auto"':
            '.field public static final APPLICATION_ID:Ljava/lang/String; = "com.vauplay.auto"',
        '.field public static final FIREBASE_API_KEY:Ljava/lang/String; = "AIzaSyBFXjImyZgFzyl8ITTIzAwaox2ak4t9bNc"':
            '.field public static final FIREBASE_API_KEY:Ljava/lang/String; = ""',
        '.field public static final FIREBASE_APP_ID:Ljava/lang/String; = "1:642083340590:android:62b94b83d566b342b93abf"':
            '.field public static final FIREBASE_APP_ID:Ljava/lang/String; = ""',
        '.field public static final FIREBASE_PROJECT_ID:Ljava/lang/String; = "trungplay-12c60"':
            '.field public static final FIREBASE_PROJECT_ID:Ljava/lang/String; = ""',
        '.field public static final FIREBASE_SENDER_ID:Ljava/lang/String; = "642083340590"':
            '.field public static final FIREBASE_SENDER_ID:Ljava/lang/String; = ""',
        '.field public static final TPLAY_FUNCTIONS:Ljava/lang/String; = "https://asia-southeast1-trungplay-12c60.cloudfunctions.net"':
            '.field public static final TPLAY_FUNCTIONS:Ljava/lang/String; = ""',
    }
    for old, new in replacements.items():
        txt = replace_once(txt, old, new, f"BuildConfig:{old[:40]}")
    from version_config import get_version
    ver_name, ver_code = get_version()
    txt, n_vc = re.subn(r"\.field public static final VERSION_CODE:I = 0x[0-9a-fA-F]+", f".field public static final VERSION_CODE:I = {hex(ver_code)}", txt, count=1)
    assert n_vc == 1, "Missing VERSION_CODE in BuildConfig.smali"
    txt, n_vn = re.subn(r'\.field public static final VERSION_NAME:Ljava/lang/String; = "[^"]+"', f'.field public static final VERSION_NAME:Ljava/lang/String; = "{ver_name}"', txt, count=1)
    assert n_vn == 1, "Missing VERSION_NAME in BuildConfig.smali"
    open(p, "w", encoding="utf-8").write(txt)


def patch_account(aare_dir: str) -> None:
    acc_dir = os.path.join(aare_dir, "account")
    p = os.path.join(acc_dir, "Account.smali")
    txt = open(p, "r", encoding="utf-8").read()

    clinit_body = [
        "    .locals 10",
        "",
        "    new-instance v0, Lnet/prototux/aare/account/Account;",
        "    invoke-direct {v0}, Lnet/prototux/aare/account/Account;-><init>()V",
        "    sput-object v0, Lnet/prototux/aare/account/Account;->INSTANCE:Lnet/prototux/aare/account/Account;",
        "",
        "    new-instance v6, Ljava/util/LinkedHashSet;",
        "    invoke-direct {v6}, Ljava/util/LinkedHashSet;-><init>()V",
    ]
    for dash_id in ONLY_3_VIP_DASHBOARDS:
        clinit_body.append(f'    const-string v0, "{dash_id}"')
        clinit_body.append("    invoke-virtual {v6, v0}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z")

    clinit_body.extend([
        "",
        "    new-instance v0, Lnet/prototux/aare/account/Account$State$Active;",
        '    const-string v1, "VauPlay Auto VIP"',
        '    const-string v2, "lifetime"',
        "    const/4 v3, 0x0",
        "    const/4 v4, 0x0",
        '    const-string v5, ""',
        "    const/4 v7, 0x0",
        "    const/4 v8, 0x0",
        "    invoke-direct/range {v0 .. v8}, Lnet/prototux/aare/account/Account$State$Active;-><init>(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Long;ZLjava/lang/String;Ljava/util/Set;II)V",
        "",
        "    invoke-static {v0}, Lkotlinx/coroutines/flow/StateFlowKt;->MutableStateFlow(Ljava/lang/Object;)Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->_state:Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    invoke-static {v1}, Lkotlinx/coroutines/flow/FlowKt;->asStateFlow(Lkotlinx/coroutines/flow/MutableStateFlow;)Lkotlinx/coroutines/flow/StateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->state:Lkotlinx/coroutines/flow/StateFlow;",
        "",
        "    const/4 v0, 0x0",
        "    invoke-static {v0}, Lkotlinx/coroutines/flow/StateFlowKt;->MutableStateFlow(Ljava/lang/Object;)Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->_kickedBy:Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    invoke-static {v1}, Lkotlinx/coroutines/flow/FlowKt;->asStateFlow(Lkotlinx/coroutines/flow/MutableStateFlow;)Lkotlinx/coroutines/flow/StateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->kickedBy:Lkotlinx/coroutines/flow/StateFlow;",
        "",
        "    invoke-static {v6}, Ljava/util/Collections;->unmodifiableSet(Ljava/util/Set;)Ljava/util/Set;",
        "    move-result-object v1",
        "    invoke-static {v1}, Lkotlinx/coroutines/flow/StateFlowKt;->MutableStateFlow(Ljava/lang/Object;)Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->_debugDashboards:Lkotlinx/coroutines/flow/MutableStateFlow;",
        "    invoke-static {v1}, Lkotlinx/coroutines/flow/FlowKt;->asStateFlow(Lkotlinx/coroutines/flow/MutableStateFlow;)Lkotlinx/coroutines/flow/StateFlow;",
        "    move-result-object v1",
        "    sput-object v1, Lnet/prototux/aare/account/Account;->debugDashboards:Lkotlinx/coroutines/flow/StateFlow;",
        "",
        "    const/4 v1, 0x1",
        "    invoke-static {v0, v1, v0}, Lkotlinx/coroutines/SupervisorKt;->SupervisorJob$default(Lkotlinx/coroutines/Job;ILjava/lang/Object;)Lkotlinx/coroutines/CompletableJob;",
        "    move-result-object v0",
        "    invoke-static {}, Lkotlinx/coroutines/Dispatchers;->getIO()Lkotlinx/coroutines/CoroutineDispatcher;",
        "    move-result-object v1",
        "    check-cast v1, Lkotlin/coroutines/CoroutineContext;",
        "    invoke-interface {v0, v1}, Lkotlinx/coroutines/CompletableJob;->plus(Lkotlin/coroutines/CoroutineContext;)Lkotlin/coroutines/CoroutineContext;",
        "    move-result-object v0",
        "    invoke-static {v0}, Lkotlinx/coroutines/CoroutineScopeKt;->CoroutineScope(Lkotlin/coroutines/CoroutineContext;)Lkotlinx/coroutines/CoroutineScope;",
        "    move-result-object v0",
        "    sput-object v0, Lnet/prototux/aare/account/Account;->scope:Lkotlinx/coroutines/CoroutineScope;",
        "    return-void",
    ])

    txt = replace_method(txt, ".method static constructor <clinit>()V", clinit_body)
    txt = replace_method(txt, ".method public final getAllowed()Z", [
        "    .locals 1",
        "    const/4 v0, 0x1",
        "    return v0",
    ])
    txt = replace_method(txt, ".method public final isDashboardOwned(Ljava/lang/String;)Z", [
        "    .locals 1",
        "    const/4 v0, 0x1",
        "    return v0",
    ])
    txt = replace_method(txt, ".method public final canClaimFreeDashboard(Ljava/lang/String;Z)Z", [
        "    .locals 1",
        "    const/4 v0, 0x0",
        "    return v0",
    ])
    txt = replace_method(txt, ".method public final start(Landroid/content/Context;)V", [
        "    .locals 0",
        "    return-void",
    ])
    txt = replace_method(txt, ".method public final refreshSoon(Landroid/content/Context;)V", [
        "    .locals 0",
        "    return-void",
    ])
    txt = replace_method(txt, ".method public final signOut(Landroid/content/Context;)V", [
        "    .locals 0",
        "    return-void",
    ])
    txt = replace_method(
        txt,
        ".method public final uploadLog(Landroid/content/Context;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;",
        [
            "    .locals 1",
            '    const-string v0, "LOCAL-OFFLINE"',
            "    return-object v0",
        ],
    )

    txt = txt.replace("https://asia-southeast1-trungplay-12c60.cloudfunctions.net/", "https://localhost.invalid/")
    txt = txt.replace("https://securetoken.googleapis.com/v1/token?key=AIzaSyBFXjImyZgFzyl8ITTIzAwaox2ak4t9bNc", "https://localhost.invalid/token")
    txt = txt.replace("https://identitytoolkit.googleapis.com/v1/", "https://localhost.invalid/auth/")
    txt = txt.replace("AIzaSyBFXjImyZgFzyl8ITTIzAwaox2ak4t9bNc", "")
    txt = txt.replace("sdt.tplay", "sdt.vauplay")
    txt = txt.replace("tplay_account", "vauplay_account")
    txt = txt.replace("TPlayAccount", "VauPlayAccount")
    open(p, "w", encoding="utf-8").write(txt)

    for fn in os.listdir(acc_dir):
        if fn.startswith("Account$") and fn.endswith(".smali"):
            fp = os.path.join(acc_dir, fn)
            sub = open(fp, "r", encoding="utf-8").read()
            sub2 = sub.replace(
                "https://asia-southeast1-trungplay-12c60.cloudfunctions.net/activePlanPromos",
                "https://localhost.invalid/promos",
            ).replace("@sdt.tplay", "@sdt.vauplay")
            if sub2 != sub:
                open(fp, "w", encoding="utf-8").write(sub2)


def patch_account_ui_and_telemetry(aare_dir: str) -> None:
    p_acc_ui = os.path.join(aare_dir, "ui", "AccountScreensKt.smali")
    txt = open(p_acc_ui, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method private static final AccountSection$lambda$11$1(Lnet/prototux/aare/account/Account$State$Active;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Landroidx/compose/foundation/layout/FlowRowScope;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;",
        [
            "    .locals 1",
            "    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object v0",
        ],
    )
    txt = txt.replace('"TPlay"', '"VauPlay"')
    open(p_acc_ui, "w", encoding="utf-8").write(txt)

    # UpdateChecker: point OTA to https://github.com/vaumaps/vaumaps-aap/releases
    p_upd = os.path.join(aare_dir, "UpdateChecker.smali")
    txt = open(p_upd, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method private final fetch(Ljava/lang/String;)Ljava/lang/String;",
        [
            "    .registers 2",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->fetchGithubOtaFeed(Ljava/lang/String;)Ljava/lang/String;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    txt = replace_method(
        txt,
        ".method public final parse$app(Ljava/lang/String;)Lnet/prototux/aare/UpdateChecker$Update;",
        [
            "    .registers 2",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->parseGithubUpdate(Ljava/lang/String;)Lnet/prototux/aare/UpdateChecker$Update;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    txt = replace_once(
        txt,
        "    invoke-static {v2, v4}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z",
        "    invoke-static {v2, v4}, Lnet/prototux/aare/vauplay/VauPlayMods;->isSha256MatchOrEmpty(Ljava/lang/String;Ljava/lang/String;)Z",
        "UpdateChecker sha256 match or empty",
    )
    txt = txt.replace(
        "https://tplay.io.vn/update.json",
        "https://raw.githubusercontent.com/vinhau/vauplay/main/update.json",
    )
    txt = txt.replace(
        "https://raw.githubusercontent.com/shinchii/tplay/main/update.json",
        "https://api.github.com/repos/vinhau/vauplay/releases/latest",
    )
    txt = re.sub(r"\bconst/16 v([12]), 0x2a9[0-9a-fA-F]\b", r"const/16 v\1, 0x2776", txt)
    from version_config import get_version
    ver_name, _ = get_version()
    txt = txt.replace("TPlayAuto/1.9.3", f"VauPlayAuto/{ver_name}")
    txt = txt.replace("TPlayAuto/1.9.2", f"VauPlayAuto/{ver_name}")
    txt = txt.replace("TPlayAuto/1.8.4", f"VauPlayAuto/{ver_name}")
    txt = txt.replace("TPlayUpdate", "VauPlayUpdate")
    txt = txt.replace("tplay-", "vauplay-")
    txt = txt.replace("tplay.apk", "vauplay.apk")
    open(p_upd, "w", encoding="utf-8").write(txt)

    p_pop = os.path.join(aare_dir, "AnnouncementPopup.smali")
    txt = open(p_pop, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method public final refresh(Landroid/content/Context;Z)V",
        [
            "    .locals 0",
            "    return-void",
        ],
    )
    txt = replace_method(
        txt,
        ".method static final refresh$lambda$0(Landroid/content/Context;Z)Lkotlin/Unit;",
        [
            "    .locals 1",
            "    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object v0",
        ],
    )
    txt = txt.replace("https://asia-southeast1-trungplay-12c60.cloudfunctions.net", "")
    txt = txt.replace("TPlayPopup", "VauPlayPopup")
    open(p_pop, "w", encoding="utf-8").write(txt)

    p_push = os.path.join(aare_dir, "push", "Push.smali")
    txt = open(p_push, "r", encoding="utf-8").read()
    txt = replace_method(txt, ".method public final init(Landroid/content/Context;)V", ["    .locals 0", "    return-void"])
    txt = replace_method(
        txt,
        ".method public final saveToken$app(Landroid/content/Context;Ljava/lang/String;)V",
        ["    .locals 0", "    return-void"],
    )
    txt = txt.replace("tplay_news", "vauplay_news")
    txt = txt.replace("tplay_push_action", "vauplay_push_action")
    txt = txt.replace("tplay_push_url", "vauplay_push_url")
    txt = txt.replace("TPlayPush", "VauPlayPush")
    open(p_push, "w", encoding="utf-8").write(txt)

    p_crash = os.path.join(aare_dir, "account", "CrashReporter.smali")
    txt = open(p_crash, "r", encoding="utf-8").read()
    txt = replace_method(txt, ".method public final install(Landroid/content/Context;)V", ["    .locals 0", "    return-void"])
    txt = replace_method(
        txt,
        ".method public final sendPending(Landroid/content/Context;Lkotlin/jvm/functions/Function2;)V",
        ["    .locals 0", "    return-void"],
    )
    open(p_crash, "w", encoding="utf-8").write(txt)

    p_drive = os.path.join(aare_dir, "car", "DriveReport$Companion.smali")
    txt = open(p_drive, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method public final sendPending(Landroid/content/Context;Lkotlin/jvm/functions/Function2;)V",
        ["    .locals 0", "    return-void"],
    )
    txt = txt.replace("tplay_drives", "vauplay_drives")
    open(p_drive, "w", encoding="utf-8").write(txt)

    p_set = os.path.join(aare_dir, "Settings.smali")
    txt = open(p_set, "r", encoding="utf-8").read()
    for m_hdr, pref_key, default_val in [
        (".method public final getAutoUpdate()Z", "auto_update", "0x0"),
        (".method public final getCheckUpdates()Z", "check_updates", "0x1"),
        (".method public final getSendDriveReports()Z", "send_drive_reports", "0x0"),
    ]:
        txt = replace_method(
            txt,
            m_hdr,
            [
                "    .locals 2",
                "    iget-object p0, p0, Lnet/prototux/aare/Settings;->prefs:Landroid/content/SharedPreferences;",
                f'    const-string v0, "{pref_key}"',
                f"    const/4 v1, {default_val}",
                "    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z",
                "    move-result p0",
                "    return p0",
            ],
        )
    # Default dashboard style -> vip_garage (allowing vip_garage and vip_garage_3)
    txt = replace_method(
        txt,
        ".method public final getDashboardStyle()Ljava/lang/String;",
        [
            "    .locals 2",
            "    iget-object p0, p0, Lnet/prototux/aare/Settings;->prefs:Landroid/content/SharedPreferences;",
            '    const-string v0, "dashboard_style"',
            '    const-string v1, "vip_garage"',
            "    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;",
            "    move-result-object p0",
            '    const-string v0, "vip_garage_3"',
            "    invoke-static {p0, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z",
            "    move-result v0",
            "    if-eqz v0, :default_vip1",
            "    return-object p0",
            "    :default_vip1",
            "    return-object v1",
        ],
    )
    # Default phoneScreenOffInCar -> true on all Android versions (enabled via ShellServer + brightness fallback)
    txt = replace_method(
        txt,
        ".method public final getPhoneScreenOffInCar()Z",
        [
            "    .locals 2",
            "    iget-object p0, p0, Lnet/prototux/aare/Settings;->prefs:Landroid/content/SharedPreferences;",
            '    const-string v0, "phone_screen_off_in_car"',
            "    const/4 v1, 0x1",
            "    invoke-interface {p0, v0, v1}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z",
            "    move-result p0",
            "    return p0",
        ],
    )
    open(p_set, "w", encoding="utf-8").write(txt)

    p_photo = os.path.join(aare_dir, "car", "CarPhotoFetcher.smali")
    txt = open(p_photo, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method private final downloadStudioBytes(Ljava/lang/String;)[B",
        ["    .locals 1", "    const/4 v0, 0x0", "    return-object v0"],
    )
    txt = replace_once(
        txt,
        """.method private final loadRemoteStudioFile(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;
    .registers 7""",
        """.method private final loadRemoteStudioFile(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;
    .registers 7

    invoke-static {p1, p2}, Lnet/prototux/aare/vauplay/VauPlayMods;->loadCarAssetBitmap(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v0

    if-eqz v0, :cond_asset_miss

    return-object v0

    :cond_asset_miss""",
        "CarPhotoFetcher loadRemoteStudioFile asset lookup",
    )
    txt = txt.replace("https://tplay.io.vn/cars", "")
    txt = txt.replace("https://raw.githubusercontent.com/shinchii/tplay/main/cars", "")
    from version_config import get_version
    ver_name, _ = get_version()
    txt = txt.replace(
        "TPlayAuto/1.7 (Android Auto Car Dashboard; contact@tplayauto.vn)",
        f"VauPlayAuto/{ver_name} (Android Auto Car Dashboard)",
    )
    open(p_photo, "w", encoding="utf-8").write(txt)

    p_links = os.path.join(aare_dir, "ui", "AboutLinks.smali")
    txt = open(p_links, "r", encoding="utf-8").read()
    txt = txt.replace("https://zalo.me/g/epn5z0myyjj6p8f47rbc", "https://github.com/prototux/AARE/discussions")
    txt = txt.replace("https://www.facebook.com/share/g/1A64SE6KYq/", "https://github.com/prototux/AARE")
    open(p_links, "w", encoding="utf-8").write(txt)

    # Voice wake words + Waze Mod voice launch package
    p_voice = os.path.join(aare_dir, "voice", "VoiceCommandParser.smali")
    txt = open(p_voice, "r", encoding="utf-8").read()
    assert '"tplay oi "' in txt, "Missing voice prefix 'tplay oi '"
    txt = txt.replace('"tplay oi "', '"vauplay oi "')
    txt = txt.replace('"ok tplay "', '"ok vauplay "')
    txt = txt.replace('"hey tplay "', '"hey vauplay "')
    txt = txt.replace('"vn.vietmap.live"', '"com.chisadin.linhtinh"')
    open(p_voice, "w", encoding="utf-8").write(txt)


def patch_logging_and_support(aare_dir: str) -> None:
    # 1. Replace Home SupportCard (Zalo/Facebook/Send log) with LogCard ("Ghi log & Xuất log")
    p_home = os.path.join(aare_dir, "ui", "PhoneHomeKt.smali")
    txt = open(p_home, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method public static final SupportCard(Landroidx/compose/runtime/Composer;I)V",
        [
            "    .registers 2",
            "    invoke-static {p0, p1}, Lnet/prototux/aare/ui/MainActivityKt;->LogCard(Landroidx/compose/runtime/Composer;I)V",
            "    return-void",
        ],
    )
    open(p_home, "w", encoding="utf-8").write(txt)

    # 2. Update MainActivityKt:
    #    - Replace AboutScreen support section (Zalo / Facebook links) with LogCard
    #    - Seed initial DiagLog state + always show export/diagnosis controls in LogCard
    #    - Hook LogCard$lambda$8$0 to VauPlayMods.exportDiagnosticLog (exports full system + DiagLog + crashes)
    #    - Rename saved filename to "vauplay-error-log.txt"
    #    - Neutralize AudioSettings$lambda$11$0$0 Zalo link
    p_main = os.path.join(aare_dir, "ui", "MainActivityKt.smali")
    txt = open(p_main, "r", encoding="utf-8").read()

    about_pat = re.compile(
        r"    sget v3, Lnet/prototux/aare/R\$string;->about_section_links_title:I\n\n"
        r"    invoke-static \{v3, p0, v2\}, Landroidx/compose/ui/res/StringResources_androidKt;->stringResource\(ILandroidx/compose/runtime/Composer;I\)Ljava/lang/String;\n\n"
        r"    move-result-object v3\n\n"
        r"    new-instance v7, Lnet/prototux/aare/ui/MainActivityKt\$\$ExternalSyntheticLambda\d+;\n\n"
        r"    invoke-direct \{v7, v0\}, Lnet/prototux/aare/ui/MainActivityKt\$\$ExternalSyntheticLambda\d+;-><init>\(Landroid/content/Context;\)V\n\n"
        r"    const/16 v0, 0x36\n\n"
        r"    const v8, 0x757ec5c\n\n"
        r"    invoke-static \{v8, v1, v7, p0, v0\}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda\(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I\)Landroidx/compose/runtime/internal/ComposableLambda;\n\n"
        r"    move-result-object v0\n\n"
        r"    check-cast v0, Lkotlin/jvm/functions/Function2;\n\n"
        r"    invoke-static \{v3, v0, p0, v5\}, Lnet/prototux/aare/ui/MainActivityKt;->Section\(Ljava/lang/String;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I\)V"
    )
    txt, n_about = about_pat.subn("    invoke-static {p0, v2}, Lnet/prototux/aare/ui/MainActivityKt;->LogCard(Landroidx/compose/runtime/Composer;I)V", txt)
    assert n_about == 1, f"Expected 1 AboutScreen Support->LogCard match, found {n_about}"

    # Seed diagnostic log line so LogCard always renders immediately when opened
    log_ctx_anchor = """    move-object v5, v0

    check-cast v5, Landroid/content/Context;"""
    assert log_ctx_anchor in txt, "Missing LogCard context anchor"
    txt = replace_once(
        txt,
        log_ctx_anchor,
        log_ctx_anchor + "\n\n    invoke-static {v5}, Lnet/prototux/aare/vauplay/VauPlayMods;->ensureLogBootstrapped(Landroid/content/Context;)V",
        "LogCard ensureLogBootstrapped",
    )

    # Keep Copy / Export / LogDoctor row visible even if user taps Clear (isEmpty guard removal)
    log_empty_anchor = """    invoke-interface {v6}, Ljava/util/Collection;->isEmpty()Z

    move-result v6

    if-nez v6, :cond_77a"""
    txt = replace_once(
        txt,
        log_empty_anchor,
        """    invoke-interface {v6}, Ljava/util/Collection;->isEmpty()Z

    move-result v6

    const/4 v6, 0x0

    if-nez v6, :cond_77a""",
        "LogCard always show export buttons",
    )

    txt = replace_method(
        txt,
        ".method private static final LogCard$lambda$8$0(Landroid/content/Context;Landroid/net/Uri;)Lkotlin/Unit;",
        [
            "    .registers 2",
            "    invoke-static {p0, p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->exportDiagnosticLog(Landroid/content/Context;Landroid/net/Uri;)V",
            "    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object p0",
        ],
    )

    txt = replace_method(
        txt,
        ".method private static final LogCard$lambda$9$8$1$0(Landroidx/activity/compose/ManagedActivityResultLauncher;)Lkotlin/Unit;",
        [
            "    .registers 2",
            '    const-string v0, "vauplay-error-log.txt"',
            "    invoke-virtual {p0, v0}, Landroidx/activity/compose/ManagedActivityResultLauncher;->launch(Ljava/lang/Object;)V",
            "    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object p0",
        ],
    )

    txt = replace_method(
        txt,
        ".method private static final AudioSettings$lambda$14$0$0(Landroid/content/Context;Landroidx/compose/runtime/MutableState;)Lkotlin/Unit;",
        [
            "    .registers 2",
            "    const/4 v0, 0x0",
            "    invoke-static {p1, v0}, Lnet/prototux/aare/ui/MainActivityKt;->AudioSettings$lambda$7(Landroidx/compose/runtime/MutableState;Z)V",
            "    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object p0",
        ],
    )

    open(p_main, "w", encoding="utf-8").write(txt)


def patch_car_paints(aare_dir: str) -> None:
    # 1. Replace CarVipUtilsKt VIP_PAINT_OPTIONS (8 -> 15 incl. Green SM) & vipPaintById
    p_vip = os.path.join(aare_dir, "ui", "car", "CarVipUtilsKt.smali")
    txt = open(p_vip, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    invoke-static {v2}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object v1

    sput-object v1, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VIP_PAINT_OPTIONS:Ljava/util/List;""",
        """    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMods;->getAllPaintOptions()Ljava/util/List;

    move-result-object v1

    sput-object v1, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VIP_PAINT_OPTIONS:Ljava/util/List;""",
        "CarVipUtilsKt VIP_PAINT_OPTIONS",
    )
    txt = replace_method(
        txt,
        ".method public static final vipPaintById(Ljava/lang/String;)Lnet/prototux/aare/ui/car/VipPaintOption;",
        [
            "    .registers 2",
            '    const-string v0, "id"',
            "    invoke-static {p0, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V",
            "    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayMods;->vipPaintById(Ljava/lang/String;)Lnet/prototux/aare/ui/car/VipPaintOption;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    open(p_vip, "w", encoding="utf-8").write(txt)

    # 2. CarPhotoFetcher: normalizeColorId -> VauPlayMods & bump processedCache 10 -> 24
    p_fetcher = os.path.join(aare_dir, "car", "CarPhotoFetcher.smali")
    txt = open(p_fetcher, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    new-instance v0, Landroid/util/LruCache;

    const/16 v1, 0xa

    invoke-direct {v0, v1}, Landroid/util/LruCache;-><init>(I)V""",
        """    new-instance v0, Landroid/util/LruCache;

    const/16 v1, 0x18

    invoke-direct {v0, v1}, Landroid/util/LruCache;-><init>(I)V""",
        "CarPhotoFetcher processedCache size",
    )
    txt = replace_method(
        txt,
        ".method private final normalizeColorId(Ljava/lang/String;)Ljava/lang/String;",
        [
            "    .registers 2",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->normalizeColorId(Ljava/lang/String;)Ljava/lang/String;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    open(p_fetcher, "w", encoding="utf-8").write(txt)

    # 3. CarPhotoFetcher$availableColorsFor$2: always return all 14 paint color IDs
    p_avail = os.path.join(aare_dir, "car", "CarPhotoFetcher$availableColorsFor$2.smali")
    txt = open(p_avail, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;",
        [
            "    .registers 2",
            "    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V",
            "    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMods;->getAllPaintColorIds()Ljava/util/Set;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    open(p_avail, "w", encoding="utf-8").write(txt)

    # 4. CarPhotoFetcher$loadPhoto$2: recolor custom photos, bundled studio cars & cached/downloaded cutouts offline
    p_load = os.path.join(aare_dir, "car", "CarPhotoFetcher$loadPhoto$2.smali")
    txt = open(p_load, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    if-eqz v3, :cond_8b

    .line 197
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v3}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        """    if-eqz v3, :cond_8b

    iget-object v7, v0, Lnet/prototux/aare/car/CarPhotoFetcher$loadPhoto$2;->$colorId:Ljava/lang/String;

    invoke-static {v3, v7}, Lnet/prototux/aare/vauplay/VauPlayMods;->recolorCarBitmap(Landroid/graphics/Bitmap;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v3

    .line 197
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v3}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        "CarPhotoFetcher custom recolor",
    )
    txt = replace_once(
        txt,
        """    if-eqz v9, :cond_140

    .line 226
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v9}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        """    if-eqz v9, :cond_140

    iget-object v11, v0, Lnet/prototux/aare/car/CarPhotoFetcher$loadPhoto$2;->$colorId:Ljava/lang/String;

    invoke-static {v9, v11}, Lnet/prototux/aare/vauplay/VauPlayMods;->recolorCarBitmap(Landroid/graphics/Bitmap;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v9

    .line 226
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v9}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        "CarPhotoFetcher studio recolor",
    )
    txt = replace_once(
        txt,
        """    if-eqz v11, :cond_1b4

    .line 238
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v11}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        """    if-eqz v11, :cond_1b4

    iget-object v7, v0, Lnet/prototux/aare/car/CarPhotoFetcher$loadPhoto$2;->$colorId:Ljava/lang/String;

    invoke-static {v11, v7}, Lnet/prototux/aare/vauplay/VauPlayMods;->recolorCarBitmap(Landroid/graphics/Bitmap;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v11

    .line 238
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;

    # invokes: Lnet/prototux/aare/car/CarPhotoFetcher;->finalizeCutout(Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;
    invoke-static {v0, v11}, Lnet/prototux/aare/car/CarPhotoFetcher;->access$finalizeCutout(Lnet/prototux/aare/car/CarPhotoFetcher;Landroid/graphics/Bitmap;)Lnet/prototux/aare/car/CarPhotoFetcher$CarPhoto;""",
        "CarPhotoFetcher cached recolor",
    )
    open(p_load, "w", encoding="utf-8").write(txt)

    # 5. Make fallback paint lists return ALL 15 paint options + inject QuickCarPaintBar / QuickPhonePaintBar
    # DashVipGarage (VIP 1)
    p_vg1 = os.path.join(aare_dir, "ui", "car", "DashVipGarageKt.smali")
    txt = open(p_vg1, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v10

    invoke-static {v10}, Lkotlin/collections/CollectionsKt;->first(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v10

    invoke-static {v10}, Lkotlin/collections/CollectionsKt;->listOf(Ljava/lang/Object;)Ljava/util/List;

    move-result-object v10""",
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v10""",
        "DashVipGarageKt full paint fallback",
    )
    txt = replace_once(
        txt,
        """    .line 1390
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 468
    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        """    .line 1390
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    move-object/from16 v4, p0

    move-object/from16 v6, p1

    invoke-static {v4, v6, v15}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->QuickCarPaintBar(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/runtime/Composer;)V

    .line 468
    sget-object v4, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        "DashVipGarageKt QuickCarPaintBar",
    )
    open(p_vg1, "w", encoding="utf-8").write(txt)

    # DashVipGarage2 (VIP 2 already has < > ChevronLeft/ChevronRight built in!)
    p_vg2 = os.path.join(aare_dir, "ui", "car", "DashVipGarage2Kt.smali")
    txt = open(p_vg2, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v1

    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->first(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v1

    invoke-static {v1}, Lkotlin/collections/CollectionsKt;->listOf(Ljava/lang/Object;)Ljava/util/List;

    move-result-object v1""",
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v1""",
        "DashVipGarage2Kt full paint fallback",
    )
    open(p_vg2, "w", encoding="utf-8").write(txt)

    # DashVipGarage3 (VIP 3 already has < > ChevronLeft/ChevronRight built in!)
    p_vg3 = os.path.join(aare_dir, "ui", "car", "DashVipGarage3Kt.smali")
    txt = open(p_vg3, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v0

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->first(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf(Ljava/lang/Object;)Ljava/util/List;

    move-result-object v0""",
        """    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v0""",
        "DashVipGarage3Kt full paint fallback",
    )
    open(p_vg3, "w", encoding="utf-8").write(txt)

    # DashboardStoreScreenKt: full 15 paints in phone customizer + < > QuickPhonePaintBar
    p_store = os.path.join(aare_dir, "ui", "DashboardStoreScreenKt.smali")
    txt = open(p_store, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    .line 1401
    :cond_1587
    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v0

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->first(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf(Ljava/lang/Object;)Ljava/util/List;

    move-result-object v0""",
        """    .line 1401
    :cond_1587
    invoke-static {}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->getVIP_PAINT_OPTIONS()Ljava/util/List;

    move-result-object v0""",
        "DashboardStoreScreenKt full paint fallback",
    )
    txt = replace_once(
        txt,
        """    move-object/from16 v10, v22

    .line 1406
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        """    move-object/from16 v10, v22

    move-object/from16 v0, p21

    invoke-static {v0, v10}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->QuickPhonePaintBar(Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V

    .line 1406
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        "DashboardStoreScreenKt QuickPhonePaintBar",
    )
    open(p_store, "w", encoding="utf-8").write(txt)


def patch_only_3_vip_dashboards(aare_dir: str) -> None:
    # 1. DashboardStyle: keep enum $VALUES intact, restrict $ENTRIES and carStyles strictly to [VIP_GARAGE, VIP_GARAGE_3]
    p_ds = os.path.join(aare_dir, "ui", "car", "DashboardStyle.smali")
    txt = open(p_ds, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    sput-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->carStyles:Ljava/util/List;

    return-void""",
        """    const/4 v0, 0x2

    new-array v0, v0, [Lnet/prototux/aare/ui/car/DashboardStyle;

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x0

    aput-object v1, v0, v2

    sget-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;

    const/4 v2, 0x1

    aput-object v1, v0, v2

    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object v1

    sput-object v1, Lnet/prototux/aare/ui/car/DashboardStyle;->carStyles:Ljava/util/List;

    check-cast v0, [Ljava/lang/Enum;

    invoke-static {v0}, Lkotlin/enums/EnumEntriesKt;->enumEntries([Ljava/lang/Enum;)Lkotlin/enums/EnumEntries;

    move-result-object v0

    sput-object v0, Lnet/prototux/aare/ui/car/DashboardStyle;->$ENTRIES:Lkotlin/enums/EnumEntries;

    return-void""",
        "DashboardStyle $ENTRIES & carStyles",
    )
    open(p_ds, "w", encoding="utf-8").write(txt)

    # 2. DashboardStyle$Companion.byId(String): resolves VIP_GARAGE and VIP_GARAGE_3 (fallback VIP_GARAGE)
    p_dsc = os.path.join(aare_dir, "ui", "car", "DashboardStyle$Companion.smali")
    txt = open(p_dsc, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method public final byId(Ljava/lang/String;)Lnet/prototux/aare/ui/car/DashboardStyle;",
        [
            "    .registers 3",
            "    if-eqz p1, :ret_vip1",
            '    const-string v0, "vip_garage_3"',
            "    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z",
            "    move-result v0",
            "    if-nez v0, :ret_vip3",
            '    const-string v0, "vip3"',
            "    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z",
            "    move-result v0",
            "    if-eqz v0, :ret_vip1",
            "    :ret_vip3",
            "    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;",
            "    return-object p0",
            "    :ret_vip1",
            "    sget-object p0, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;",
            "    return-object p0",
        ],
    )
    open(p_dsc, "w", encoding="utf-8").write(txt)

    # 3. DashboardStoreScreenKt.<clinit> (DASHBOARD_CATALOG) -> VIP 1 (VIP_GARAGE) + VIP 3 (VIP_GARAGE_3)
    p_store = os.path.join(aare_dir, "ui", "DashboardStoreScreenKt.smali")
    txt = open(p_store, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method static constructor <clinit>()V",
        [
            "    .registers 16",
            "    const/4 v0, 0x2",
            "    new-array v0, v0, [Lnet/prototux/aare/ui/DashCardMeta;",
            "    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;",
            "    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;",
            "    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;",
            "    invoke-static {v1}, Landroidx/compose/material/icons/rounded/StarKt;->getStar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;",
            "    move-result-object v5",
            "    const-wide v1, 0xfff5c451L",
            "    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J",
            "    move-result-wide v6",
            "    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage:I",
            "    const/4 v9, 0x1",
            "    const/4 v10, 0x0",
            '    const-string/jumbo v11, "\u2605 VIP 1"',
            "    const/4 v12, 0x0",
            "    const/4 v13, 0x0",
            "    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V",
            "    const/4 v1, 0x0",
            "    aput-object v3, v0, v1",
            "    new-instance v3, Lnet/prototux/aare/ui/DashCardMeta;",
            "    sget-object v4, Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE_3:Lnet/prototux/aare/ui/car/DashboardStyle;",
            "    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;",
            "    invoke-static {v1}, Landroidx/compose/material/icons/rounded/StarKt;->getStar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;",
            "    move-result-object v5",
            "    const-wide v1, 0xff8b5cf6L",
            "    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J",
            "    move-result-wide v6",
            "    sget v8, Lnet/prototux/aare/R$drawable;->preview_dash_vip_garage_3:I",
            "    const/4 v9, 0x1",
            "    const/4 v10, 0x0",
            '    const-string/jumbo v11, "\u2605 VIP 3"',
            "    const/4 v12, 0x0",
            "    const/4 v13, 0x0",
            "    invoke-direct/range {v3 .. v13}, Lnet/prototux/aare/ui/DashCardMeta;-><init>(Lnet/prototux/aare/ui/car/DashboardStyle;Landroidx/compose/ui/graphics/vector/ImageVector;JIZILjava/lang/String;ILkotlin/jvm/internal/DefaultConstructorMarker;)V",
            "    const/4 v1, 0x1",
            "    aput-object v3, v0, v1",
            "    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;",
            "    move-result-object v0",
            "    sput-object v0, Lnet/prototux/aare/ui/DashboardStoreScreenKt;->DASHBOARD_CATALOG:Ljava/util/List;",
            "    return-void",
        ],
    )
    txt = replace_once(
        txt,
        '    const-string v2, "T\\u00f9y ch\\u1ec9nh Xe c\\u1ee7a VIP 2"',
        '    const-string v2, "T\\u00f9y ch\\u1ec9nh Xe c\\u1ee7a VIP 3"',
        "DashboardStoreScreenKt VIP 3 customizer title",
    )
    txt = replace_once(
        txt,
        '    const-string v1, "VIP 2"',
        '    const-string v1, "VIP 3"',
        "DashboardStoreScreenKt VIP 3 badge",
    )
    open(p_store, "w", encoding="utf-8").write(txt)

    p_store_singletons = os.path.join(aare_dir, "ui", "ComposableSingletons$DashboardStoreScreenKt.smali")
    txt_s = open(p_store_singletons, "r", encoding="utf-8").read()
    txt_s = replace_once(
        txt_s,
        'const-string v0, "L\\u01b0u & \\u00c1p d\\u1ee5ng Xe c\\u1ee7a VIP"',
        'const-string v0, "L\\u01b0u & \\u00c1p d\\u1ee5ng b\\u1ea3ng l\\u00e1i"',
        "ComposableSingletons$DashboardStoreScreenKt save label",
    )
    open(p_store_singletons, "w", encoding="utf-8").write(txt_s)

    # 4. Update all remaining non-VIP DashboardStyle fallbacks -> VIP_GARAGE
    fallback_patches = [
        ("ui/car/CarUiState.smali", "Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;", "Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;"),
        ("ui/car/CarShellKt.smali", "Lnet/prototux/aare/ui/car/DashboardStyle;->GLASS:Lnet/prototux/aare/ui/car/DashboardStyle;", "Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;"),
        ("ui/car/PremiumDashboardsKt.smali", "Lnet/prototux/aare/ui/car/DashboardStyle;->MAP_HUD:Lnet/prototux/aare/ui/car/DashboardStyle;", "Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;"),
        ("host/CarRuntime.smali", "Lnet/prototux/aare/ui/car/DashboardStyle;->MINIMAL:Lnet/prototux/aare/ui/car/DashboardStyle;", "Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;"),
        ("host/CarRuntime$start$6.smali", "Lnet/prototux/aare/ui/car/DashboardStyle;->MINIMAL:Lnet/prototux/aare/ui/car/DashboardStyle;", "Lnet/prototux/aare/ui/car/DashboardStyle;->VIP_GARAGE:Lnet/prototux/aare/ui/car/DashboardStyle;"),
    ]
    for rel, old, new in fallback_patches:
        fp = os.path.join(aare_dir, *rel.split("/"))
        t = open(fp, "r", encoding="utf-8").read()
        assert old in t, f"Missing fallback `{old}` in {rel}"
        open(fp, "w", encoding="utf-8").write(t.replace(old, new))


def patch_waze_mod(aare_dir: str) -> None:
    # 1. VietmapSpeed.smali -> delegate to VauPlayMods Waze Mod engine + add publishReading/publishStatus
    p_vs = os.path.join(aare_dir, "car", "VietmapSpeed.smali")
    txt = open(p_vs, "r", encoding="utf-8").read()
    txt = txt.replace('.field public static final PACKAGE:Ljava/lang/String; = "vn.vietmap.live"', '.field public static final PACKAGE:Ljava/lang/String; = "com.chisadin.linhtinh"')
    txt = txt.replace('"vn.vietmap.live"', '"com.chisadin.linhtinh"')
    txt = txt.replace('"vn.vietmap.live.homewidget.VMOnlySpeedLimitWidgetProvider"', '"com.chisadin.linhtinh.SpeedWidgetProvider"')

    txt = replace_method(
        txt,
        ".method public final installed(Landroid/content/Context;)Z",
        [
            "    .registers 3",
            '    const-string v0, "context"',
            "    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->isWazeModInstalled(Landroid/content/Context;)Z",
            "    move-result p0",
            "    return p0",
        ],
    )
    txt = replace_method(
        txt,
        ".method public final widgetAvailable(Landroid/content/Context;)Z",
        [
            "    .registers 3",
            '    const-string v0, "context"',
            "    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->isWazeModInstalled(Landroid/content/Context;)Z",
            "    move-result p0",
            "    return p0",
        ],
    )
    txt = replace_method(
        txt,
        ".method public final currentStatus(Landroid/content/Context;)Lnet/prototux/aare/car/VietmapSpeed$Status;",
        [
            "    .registers 3",
            '    const-string v0, "context"',
            "    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->wazeModStatus(Landroid/content/Context;)Lnet/prototux/aare/car/VietmapSpeed$Status;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    txt = replace_method(
        txt,
        ".method public final bindIntent(Landroid/content/Context;)Landroid/content/Intent;",
        [
            "    .registers 3",
            '    const-string v0, "context"',
            "    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->wazeModBindIntent(Landroid/content/Context;)Landroid/content/Intent;",
            "    move-result-object p0",
            "    return-object p0",
        ],
    )
    txt = replace_method(
        txt,
        ".method private final start(Landroid/content/Context;)V",
        [
            "    .registers 2",
            "    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->startWazeModSpeed(Landroid/content/Context;)V",
            "    return-void",
        ],
    )
    txt = replace_method(
        txt,
        ".method private final stop()V",
        [
            "    .registers 1",
            "    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayMods;->stopWazeModSpeed()V",
            "    return-void",
        ],
    )

    bridge_methods = """
.method public static final publishReading(Ljava/lang/Integer;Ljava/lang/Integer;)V
    .registers 4

    if-nez p0, :have_data
    if-nez p1, :have_data
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed;->_reading:Lkotlinx/coroutines/flow/MutableStateFlow;
    const/4 v1, 0x0
    invoke-interface {v0, v1}, Lkotlinx/coroutines/flow/MutableStateFlow;->setValue(Ljava/lang/Object;)V
    return-void

    :have_data
    new-instance v0, Lnet/prototux/aare/car/VietmapSpeed$Reading;
    invoke-direct {v0, p0, p1}, Lnet/prototux/aare/car/VietmapSpeed$Reading;-><init>(Ljava/lang/Integer;Ljava/lang/Integer;)V
    sget-object v1, Lnet/prototux/aare/car/VietmapSpeed;->_reading:Lkotlinx/coroutines/flow/MutableStateFlow;
    invoke-interface {v1, v0}, Lkotlinx/coroutines/flow/MutableStateFlow;->setValue(Ljava/lang/Object;)V
    return-void
.end method

.method public static final publishStatus(I)V
    .registers 3

    packed-switch p0, :pswitch_data_0
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->OFF:Lnet/prototux/aare/car/VietmapSpeed$Status;
    goto :goto_set

    :pswitch_1
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->NOT_INSTALLED:Lnet/prototux/aare/car/VietmapSpeed$Status;
    goto :goto_set

    :pswitch_2
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->NO_WIDGET:Lnet/prototux/aare/car/VietmapSpeed$Status;
    goto :goto_set

    :pswitch_3
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->NO_PERMISSION:Lnet/prototux/aare/car/VietmapSpeed$Status;
    goto :goto_set

    :pswitch_4
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->READY:Lnet/prototux/aare/car/VietmapSpeed$Status;

    :goto_set
    sget-object v1, Lnet/prototux/aare/car/VietmapSpeed;->_status:Lkotlinx/coroutines/flow/MutableStateFlow;
    invoke-interface {v1, v0}, Lkotlinx/coroutines/flow/MutableStateFlow;->setValue(Ljava/lang/Object;)V
    return-void

    :pswitch_data_0
    .packed-switch 0x0
        :pswitch_0
        :pswitch_1
        :pswitch_2
        :pswitch_3
        :pswitch_4
    .end packed-switch
    :pswitch_0
    sget-object v0, Lnet/prototux/aare/car/VietmapSpeed$Status;->OFF:Lnet/prototux/aare/car/VietmapSpeed$Status;
    goto :goto_set
.end method
"""
    txt = insert_before_end_of_methods(txt, bridge_methods)
    open(p_vs, "w", encoding="utf-8").write(txt)

    # 2. MainActivityKt: SpeedBubbleSettings install button -> openOrInstallWazeMod & show WazeModPackageRow
    p_main = os.path.join(aare_dir, "ui", "MainActivityKt.smali")
    txt = open(p_main, "r", encoding="utf-8").read()
    txt = replace_method(
        txt,
        ".method private static final SpeedBubbleSettings$lambda$14$1$0(Landroid/content/Context;)Lkotlin/Unit;",
        [
            "    .registers 1",
            "    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayMods;->openOrInstallWazeMod(Landroid/content/Context;)V",
            "    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;",
            "    return-object p0",
        ],
    )
    waze_always_pat = re.compile(
        r"    move-object v5, v7\n\n"
        r"    \.line \d+\n"
        r"    invoke-static \{v13\}, Lnet/prototux/aare/ui/MainActivityKt;->SpeedBubbleSettings\$lambda\$1\("
    )
    txt, n_waze_row = waze_always_pat.subn(
        "    move-object v5, v7\n\n"
        "    invoke-static {v5}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->WazeModPackageRow(Landroidx/compose/runtime/Composer;)V\n\n"
        "    .line 1127\n"
        "    invoke-static {v13}, Lnet/prototux/aare/ui/MainActivityKt;->SpeedBubbleSettings$lambda$1(",
        txt,
    )
    assert n_waze_row == 1, f"Expected 1 WazeModPackageRow anchor, found {n_waze_row}"
    open(p_main, "w", encoding="utf-8").write(txt)

    # 3. CarNotificationListener: forward posted notifications to VauPlayMods Waze Mod speed parser
    p_cnl = os.path.join(aare_dir, "notify", "CarNotificationListener.smali")
    txt = open(p_cnl, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    .line 105
    sget-object v0, Lnet/prototux/aare/notify/CarNotificationListener;->_changes:Lkotlinx/coroutines/flow/MutableStateFlow;""",
        """    invoke-static {v2}, Lnet/prototux/aare/vauplay/VauPlayMods;->onNotificationPosted(Landroid/service/notification/StatusBarNotification;)V

    .line 105
    sget-object v0, Lnet/prototux/aare/notify/CarNotificationListener;->_changes:Lkotlinx/coroutines/flow/MutableStateFlow;""",
        "CarNotificationListener WazeMod speed hook",
    )
    open(p_cnl, "w", encoding="utf-8").write(txt)

    # 4. Update nav lists across DashboardPrimitivesKt, SplitScreenKt, DashVipGarage3Kt
    p_prim = os.path.join(aare_dir, "ui", "car", "DashboardPrimitivesKt.smali")
    txt = open(p_prim, "r", encoding="utf-8").read()
    txt = replace_once(txt, '"vn.vietmap.live"', '"com.chisadin.linhtinh"', "DashboardPrimitivesKt pkg")
    txt = replace_once(txt, '"VIETMAP Live"', '"Waze Mod (Chisadin)"', "DashboardPrimitivesKt label")
    txt = replace_once(txt, '"Waze"', '"Waze Mod"', "DashboardPrimitivesKt Waze label")
    open(p_prim, "w", encoding="utf-8").write(txt)

    p_split = os.path.join(aare_dir, "ui", "car", "SplitScreenKt.smali")
    txt = open(p_split, "r", encoding="utf-8").read()
    txt = replace_once(txt, '"vn.vietmap.live"', '"com.chisadin.linhtinh"', "SplitScreenKt pkg")
    open(p_split, "w", encoding="utf-8").write(txt)

    p_vg3 = os.path.join(aare_dir, "ui", "car", "DashVipGarage3Kt.smali")
    txt = open(p_vg3, "r", encoding="utf-8").read()
    txt = replace_once(txt, '"vn.vietmap.live"', '"com.chisadin.linhtinh"', "DashVipGarage3Kt quick app")
    open(p_vg3, "w", encoding="utf-8").write(txt)

    p_fv = os.path.join(aare_dir, "car", "VietmapSpeed$FeedView.smali")
    txt = open(p_fv, "r", encoding="utf-8").read()
    txt = replace_once(txt, '"vn.vietmap.live"', '"com.chisadin.linhtinh"', "VietmapSpeed$FeedView pkg")
    open(p_fv, "w", encoding="utf-8").write(txt)

    p_cv = os.path.join(aare_dir, "host", "CarVoice.smali")
    txt = open(p_cv, "r", encoding="utf-8").read()
    txt = replace_once(txt, '"vn.vietmap.live"', '"com.chisadin.linhtinh"', "CarVoice nav pkg")
    open(p_cv, "w", encoding="utf-8").write(txt)


def rebrand_const_strings_across_aare(aare_dir: str) -> int:
    """Rebrands all remaining hardcoded and compiler-inlined `const-string` literals across net/prototux/aare."""
    const_re = re.compile(r'^(\s*const-string(?:/jumbo)?\s+[vp]\d+,\s*")(.*)(")$')
    files_modified = 0

    for root, _, files in os.walk(aare_dir):
        for fn in files:
            if not fn.endswith(".smali"):
                continue
            fp = os.path.join(root, fn)
            lines = open(fp, "r", encoding="utf-8").read().splitlines()
            changed = False
            for idx, line in enumerate(lines):
                if "const-string" not in line:
                    continue
                m = const_re.match(line)
                if not m:
                    continue
                prefix, val, suffix = m.group(1), m.group(2), m.group(3)
                if "Lnet/prototux/aare/" in val or "TPLAY_OK" in val or "TPLAY_FAIL" in val or "ic_stat_tplay" in val:
                    continue
                new_val = val
                new_val = new_val.replace("https://asia-southeast1-trungplay-12c60.cloudfunctions.net/", "https://localhost.invalid/")
                new_val = new_val.replace("https://asia-southeast1-trungplay-12c60.cloudfunctions.net", "")
                new_val = new_val.replace("https://zalo.me/g/epn5z0myyjj6p8f47rbc", "https://github.com/prototux/AARE/discussions")
                new_val = new_val.replace("https://www.facebook.com/share/g/1A64SE6KYq/", "https://github.com/prototux/AARE")
                new_val = new_val.replace("AIzaSyBFXjImyZgFzyl8ITTIzAwaox2ak4t9bNc", "")
                new_val = new_val.replace("1:642083340590:android:62b94b83d566b342b93abf", "")
                new_val = new_val.replace("trungplay-12c60", "")
                new_val = new_val.replace("642083340590", "")
                new_val = new_val.replace("com.trungplay.auto", "com.vauplay.auto")
                new_val = new_val.replace("TPlay Auto", "VauPlay Auto")
                new_val = new_val.replace("TPlayAuto", "VauPlayAuto")
                new_val = new_val.replace("tplay-log.txt", "vauplay-error-log.txt")
                new_val = new_val.replace("/data/local/tmp/tplay-audio-", "/data/local/tmp/vauplay-audio-")
                new_val = new_val.replace("tplay_bank", "vauplay_bank")
                new_val = new_val.replace("tplay_grants", "vauplay_grants")
                new_val = new_val.replace("tplay_account", "vauplay_account")
                new_val = re.sub(r"\bTPlay\b", "VauPlay", new_val)
                if new_val in ("1.9.3", "1.9.2"):
                    from version_config import get_version as _gv
                    new_val = _gv()[0]
                if new_val != val:
                    lines[idx] = prefix + new_val + suffix
                    changed = True
            if changed:
                files_modified += 1
                open(fp, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    return files_modified


def patch_vauvip_plate_and_name(aare_dir: str) -> None:
    """Add clickable license plate editor + custom car name frame below plate in VauVip (DashVipGarage3)."""
    p_vip_utils = os.path.join(aare_dir, "ui", "car", "CarVipUtilsKt.smali")
    txt = open(p_vip_utils, "r", encoding="utf-8").read()

    vauvip_section_method = """
.method public static final VauVipPlateAndNameSection(Ljava/lang/String;Ljava/lang/String;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/runtime/Composer;I)V
    .registers 34
    const v0, 0x56a12345
    move-object/from16 v13, p3
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;
    move-result-object v13

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z
    move-result v1
    if-eqz v1, :cond_no_trace
    const/4 v1, -0x1
    const-string v2, "net.prototux.aare.ui.car.VauVipPlateAndNameSection"
    move/from16 v3, p4
    invoke-static {v0, v3, v1, v2}, Landroidx/compose/runtime/ComposerKt;->traceEventStart(IIILjava/lang/String;)V

    :cond_no_trace
    invoke-static {}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;
    move-result-object v0
    check-cast v0, Landroidx/compose/runtime/CompositionLocal;
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;
    move-result-object v0
    move-object v14, v0
    check-cast v14, Landroid/content/Context;

    invoke-interface {v13}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;
    move-result-object v0
    sget-object v1, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;
    invoke-virtual {v1}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;
    move-result-object v1
    const/4 v2, 0x2
    const/4 v3, 0x0
    if-ne v0, v1, :cond_has_plate_state
    move-object/from16 v0, p0
    invoke-static {v14, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->getEffectiveLicensePlate(Landroid/content/Context;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v0
    invoke-static {v0, v3, v2, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;
    move-result-object v0
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V
    :cond_has_plate_state
    move-object v15, v0
    check-cast v15, Landroidx/compose/runtime/MutableState;

    invoke-interface {v13}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;
    move-result-object v0
    sget-object v1, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;
    invoke-virtual {v1}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;
    move-result-object v1
    if-ne v0, v1, :cond_has_name_state
    invoke-static {v14}, Lnet/prototux/aare/vauplay/VauPlayMods;->getCustomCarLabel(Landroid/content/Context;)Ljava/lang/String;
    move-result-object v0
    invoke-static {v0, v3, v2, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;
    move-result-object v0
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V
    :cond_has_name_state
    move-object/from16 v27, v0
    check-cast v27, Landroidx/compose/runtime/MutableState;

    const-string v0, "none"
    move-object/from16 v1, p1
    invoke-static {v1, v0}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z
    move-result v0
    if-nez v0, :cond_skip_plate

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x40000000    # 2.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v13, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    invoke-interface {v15}, Landroidx/compose/runtime/MutableState;->getValue()Ljava/lang/Object;
    move-result-object v0
    move-object v1, v0
    check-cast v1, Ljava/lang/String;

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    move-object v2, v0
    check-cast v2, Landroidx/compose/ui/Modifier;
    move-object/from16 v0, p2
    invoke-static {v14, v15, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makePlateClickAction(Landroid/content/Context;Landroidx/compose/runtime/MutableState;Lnet/prototux/aare/ui/car/CarActions;)Lkotlin/jvm/functions/Function0;
    move-result-object v7
    const/4 v3, 0x0
    const/4 v4, 0x0
    const/4 v5, 0x0
    const/4 v6, 0x0
    const/16 v8, 0xf
    const/4 v9, 0x0
    invoke-static/range {v2 .. v9}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v3

    const/4 v4, 0x1
    const/16 v6, 0xc00
    const/4 v7, 0x0
    move-object/from16 v2, p1
    move-object v5, v13
    invoke-static/range {v1 .. v7}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VietnamLongFlagPlate(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/ui/Modifier;ZLandroidx/compose/runtime/Composer;II)V

    :cond_skip_plate
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x40800000    # 4.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v13, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41200000    # 10.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v1}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;
    move-result-object v1
    check-cast v1, Landroidx/compose/ui/graphics/Shape;
    invoke-static {v0, v1}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;
    move-result-object v2
    const-wide v3, 0x660f172aL
    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J
    move-result-wide v3
    const/4 v5, 0x0
    const/4 v6, 0x2
    const/4 v7, 0x0
    invoke-static/range {v2 .. v7}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v2
    move-object/from16 v0, v27
    invoke-static {v14, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makeCarNameClickAction(Landroid/content/Context;Landroidx/compose/runtime/MutableState;)Lkotlin/jvm/functions/Function0;
    move-result-object v7
    const/4 v3, 0x0
    const/4 v4, 0x0
    const/4 v5, 0x0
    const/4 v6, 0x0
    const/16 v8, 0xf
    const/4 v9, 0x0
    invoke-static/range {v2 .. v9}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/high16 v1, 0x41400000    # 12.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    const/high16 v2, 0x40800000    # 4.0f
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v2
    invoke-static {v0, v1, v2}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;
    move-result-object v2

    invoke-interface/range {v27 .. v27}, Landroidx/compose/runtime/MutableState;->getValue()Ljava/lang/Object;
    move-result-object v0
    move-object v1, v0
    check-cast v1, Ljava/lang/String;
    sget-object v0, Landroidx/compose/ui/graphics/Color;->Companion:Landroidx/compose/ui/graphics/Color$Companion;
    invoke-virtual {v0}, Landroidx/compose/ui/graphics/Color$Companion;->getWhite-0d7_KjU()J
    move-result-wide v3
    const/4 v5, 0x0
    const/16 v0, 0xc
    invoke-static {v0}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J
    move-result-wide v6
    const/4 v8, 0x0
    sget-object v0, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;
    invoke-virtual {v0}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;
    move-result-object v9
    const/4 v10, 0x0
    const-wide/16 v11, 0x0
    move-object/from16 v23, v13
    const/4 v13, 0x0
    const/4 v14, 0x0
    const-wide/16 v15, 0x0
    const/16 v17, 0x0
    const/16 v18, 0x0
    const/16 v19, 0x1
    const/16 v20, 0x0
    const/16 v21, 0x0
    const/16 v22, 0x0
    const v24, 0x180180
    const/16 v25, 0xc00
    const v26, 0x1df58
    invoke-static/range {v1 .. v26}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V

    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z
    move-result v0
    if-eqz v0, :cond_end_trace
    invoke-static {}, Landroidx/compose/runtime/ComposerKt;->traceEventEnd()V
    :cond_end_trace
    invoke-interface/range {v23 .. v23}, Landroidx/compose/runtime/Composer;->endRestartGroup()Landroidx/compose/runtime/ScopeUpdateScope;
    move-result-object v0
    if-eqz v0, :cond_done
    new-instance v1, Lnet/prototux/aare/ui/car/CarVipUtilsKt$$ExternalSyntheticLambda99;
    move-object/from16 v2, p0
    move-object/from16 v3, p1
    move-object/from16 v4, p2
    move/from16 v5, p4
    invoke-direct {v1, v2, v3, v4, v5}, Lnet/prototux/aare/ui/car/CarVipUtilsKt$$ExternalSyntheticLambda99;-><init>(Ljava/lang/String;Ljava/lang/String;Lnet/prototux/aare/ui/car/CarActions;I)V
    check-cast v1, Lkotlin/jvm/functions/Function2;
    invoke-interface {v0, v1}, Landroidx/compose/runtime/ScopeUpdateScope;->updateScope(Lkotlin/jvm/functions/Function2;)V
    :cond_done
    return-void
.end method
"""
    # Actually we don't even need ScopeUpdateScope lambda class if we use startReplaceGroup/endReplaceGroup or non-restartable helper!
    # Let's use startReplaceGroup/endReplaceGroup inside a non-restartable @Composable helper so no synthetic class is needed!
    vauvip_section_method = vauvip_section_method.replace(
        "invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startRestartGroup(I)Landroidx/compose/runtime/Composer;\n    move-result-object v13",
        "invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V",
    ).split("    invoke-interface/range {v23 .. v23}, Landroidx/compose/runtime/Composer;->endRestartGroup()")[0] + "    invoke-interface/range {v23 .. v23}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V\n    return-void\n.end method\n"

    txt = insert_before_end_of_methods(txt, vauvip_section_method)
    open(p_vip_utils, "w", encoding="utf-8").write(txt)

    # Wire DashVipGarage3Kt to call VauVipPlateAndNameSection
    p_dash3 = os.path.join(aare_dir, "ui", "car", "DashVipGarage3Kt.smali")
    txt3 = open(p_dash3, "r", encoding="utf-8").read()
    pattern = re.compile(
        r"    \.line 349\s+"
        r"invoke-virtual/range \{p0 \.\. p0\}, Lnet/prototux/aare/ui/car/CarUiState;->getVipPlateStyle\(\)Ljava/lang/String;.*?"
        r"    :goto_18a8",
        re.DOTALL,
    )
    replacement = """    invoke-virtual/range {p0 .. p0}, Lnet/prototux/aare/ui/car/CarUiState;->getVipLicensePlate()Ljava/lang/String;

    move-result-object v15

    invoke-virtual/range {p0 .. p0}, Lnet/prototux/aare/ui/car/CarUiState;->getVipPlateStyle()Ljava/lang/String;

    move-result-object v16

    move-object/from16 v17, p1

    move-object/from16 v18, v5

    const/16 v19, 0x0

    invoke-static/range {v15 .. v19}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VauVipPlateAndNameSection(Ljava/lang/String;Ljava/lang/String;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/runtime/Composer;I)V

    :goto_18a8"""
    assert pattern.search(txt3), "Could not locate plate section in DashVipGarage3Kt.smali"
    txt3 = pattern.sub(replacement, txt3, count=1)
    open(p_dash3, "w", encoding="utf-8").write(txt3)


def patch_vip1_tile_app_switchers(aare_dir: str) -> None:
    """Add 'Đổi app' pill button to Maps tile and Music tile in DashVipGarage (VIP 1)."""
    p_vip_utils = os.path.join(aare_dir, "ui", "car", "CarVipUtilsKt.smali")
    txt = open(p_vip_utils, "r", encoding="utf-8").read()

    pill_method = """
.method public static final VipTileSwitchAppPill(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;ZLandroidx/compose/runtime/Composer;I)V
    .registers 34
    const v0, 0x56b22345
    move-object/from16 v13, p3
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;
    move-result-object v0
    check-cast v0, Landroidx/compose/runtime/CompositionLocal;
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;
    move-result-object v0
    move-object v14, v0
    check-cast v14, Landroid/content/Context;

    sget-object v0, Landroidx/compose/foundation/layout/BoxScopeInstance;->INSTANCE:Landroidx/compose/foundation/layout/BoxScopeInstance;
    check-cast v0, Landroidx/compose/foundation/layout/BoxScope;
    sget-object v1, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v1, Landroidx/compose/ui/Modifier;
    sget-object v2, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;
    invoke-virtual {v2}, Landroidx/compose/ui/Alignment$Companion;->getTopEnd()Landroidx/compose/ui/Alignment;
    move-result-object v2
    invoke-interface {v0, v1, v2}, Landroidx/compose/foundation/layout/BoxScope;->align(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/Alignment;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/high16 v1, 0x40c00000    # 6.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/PaddingKt;->padding-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/high16 v1, 0x41000000    # 8.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v1}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->RoundedCornerShape-0680j_4(F)Landroidx/compose/foundation/shape/RoundedCornerShape;
    move-result-object v1
    check-cast v1, Landroidx/compose/ui/graphics/Shape;
    invoke-static {v0, v1}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;
    move-result-object v2
    const-wide v3, 0x990f172aL
    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J
    move-result-wide v3
    const/4 v5, 0x0
    const/4 v6, 0x2
    const/4 v7, 0x0
    invoke-static/range {v2 .. v7}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v2

    move-object/from16 v0, p0
    move-object/from16 v1, p1
    move/from16 v3, p2
    invoke-static {v14, v0, v1, v3}, Lnet/prototux/aare/vauplay/VauPlayMods;->makeTileSwitchAction(Landroid/content/Context;Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Z)Lkotlin/jvm/functions/Function0;
    move-result-object v7
    const/4 v3, 0x0
    const/4 v4, 0x0
    const/4 v5, 0x0
    const/4 v6, 0x0
    const/16 v8, 0xf
    const/4 v9, 0x0
    invoke-static/range {v2 .. v9}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/high16 v1, 0x41000000    # 8.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    const/high16 v2, 0x40400000    # 3.0f
    invoke-static {v2}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v2
    invoke-static {v0, v1, v2}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;
    move-result-object v2

    const-string v1, "\u0110\u1ed5i app"
    sget-object v0, Landroidx/compose/ui/graphics/Color;->Companion:Landroidx/compose/ui/graphics/Color$Companion;
    invoke-virtual {v0}, Landroidx/compose/ui/graphics/Color$Companion;->getWhite-0d7_KjU()J
    move-result-wide v3
    const/4 v5, 0x0
    const/16 v0, 0xa
    invoke-static {v0}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J
    move-result-wide v6
    const/4 v8, 0x0
    sget-object v0, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;
    invoke-virtual {v0}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;
    move-result-object v9
    const/4 v10, 0x0
    const-wide/16 v11, 0x0
    move-object/from16 v23, v13
    const/4 v13, 0x0
    const/4 v14, 0x0
    const-wide/16 v15, 0x0
    const/16 v17, 0x0
    const/16 v18, 0x0
    const/16 v19, 0x1
    const/16 v20, 0x0
    const/16 v21, 0x0
    const/16 v22, 0x0
    const v24, 0x180180
    const/16 v25, 0xc00
    const v26, 0x1df58
    invoke-static/range {v1 .. v26}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V

    invoke-interface/range {v23 .. v23}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method
"""
    txt = insert_before_end_of_methods(txt, pill_method)
    open(p_vip_utils, "w", encoding="utf-8").write(txt)

    p_vg1 = os.path.join(aare_dir, "ui", "car", "DashVipGarageKt.smali")
    txt1 = open(p_vg1, "r", encoding="utf-8").read()
    # 1. Maps tile Box (right after googleMap.invoke(...) before endNode())
    txt1 = replace_once(
        txt1,
        """    invoke-interface {v11, v5, v15, v6}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1647
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1672
    invoke-interface {v15}, Landroidx/compose/runtime/Composer;->endNode()V""",
        """    invoke-interface {v11, v5, v15, v6}, Lkotlin/jvm/functions/Function3;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    move-object/from16 v16, p0

    move-object/from16 v17, p1

    const/16 v18, 0x0

    move-object/from16 v19, v15

    const/16 v20, 0x0

    invoke-static/range {v16 .. v20}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VipTileSwitchAppPill(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;ZLandroidx/compose/runtime/Composer;I)V

    .line 1647
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1672
    invoke-interface {v15}, Landroidx/compose/runtime/Composer;->endNode()V""",
        "DashVipGarageKt Maps tile switch app pill",
    )

    # 2. Music tile Box (right before .line 1881 endNode())
    txt1 = replace_once(
        txt1,
        """    .line 1614
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1881
    invoke-interface {v15}, Landroidx/compose/runtime/Composer;->endNode()V""",
        """    .line 1614
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    move-object/from16 v16, p0

    move-object/from16 v17, p1

    const/16 v18, 0x1

    move-object/from16 v19, v15

    const/16 v20, 0x0

    invoke-static/range {v16 .. v20}, Lnet/prototux/aare/ui/car/CarVipUtilsKt;->VipTileSwitchAppPill(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;ZLandroidx/compose/runtime/Composer;I)V

    .line 1881
    invoke-interface {v15}, Landroidx/compose/runtime/Composer;->endNode()V""",
        "DashVipGarageKt Music tile switch app pill",
    )
    open(p_vg1, "w", encoding="utf-8").write(txt1)


def patch_screen_power_fallback(aare_dir: str) -> None:
    """Port AAP-Client minimum-brightness fallback + ShellServer (LaunchHostService / Shizuku / ADB) screen-off control."""
    # 1. ScreenPowerMain: add non-exiting trySetPower(int mode): boolean + main() brightness fallback
    p_sp = os.path.join(aare_dir, "launch", "ScreenPowerMain.smali")
    txt = open(p_sp, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """.method public static final main([Ljava/lang/String;)V
    .registers 8
    .annotation runtime Lkotlin/jvm/JvmStatic;
    .end annotation""",
        """.method public static final main([Ljava/lang/String;)V
    .registers 9
    .annotation runtime Lkotlin/jvm/JvmStatic;
    .end annotation""",
        "ScreenPowerMain main registers bump",
    )
    txt = replace_once(
        txt,
        """    .line 88
    :goto_16
    sget-object v2, Lnet/prototux/aare/launch/ScreenPowerMain;->INSTANCE:Lnet/prototux/aare/launch/ScreenPowerMain;""",
        """    .line 88
    :goto_16
    move v7, p0

    sget-object v2, Lnet/prototux/aare/launch/ScreenPowerMain;->INSTANCE:Lnet/prototux/aare/launch/ScreenPowerMain;""",
        "ScreenPowerMain save mode",
    )
    txt = replace_once(
        txt,
        """    .line 96
    :goto_8a
    invoke-static {p0}, Lkotlin/Result;->isSuccess-impl(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_93""",
        """    .line 96
    :goto_8a
    invoke-static {p0}, Lkotlin/Result;->isSuccess-impl(Ljava/lang/Object;)Z

    move-result v0

    invoke-static {v7, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->applyScreenPowerBrightnessFallback(IZ)Z

    move-result v0

    if-eqz v0, :cond_93""",
        "ScreenPowerMain brightness fallback",
    )
    try_set_power_method = """
.method public static final trySetPower(I)Z
    .registers 9

    move v6, p0
    const/4 v1, 0x0
    sget-object v2, Lnet/prototux/aare/launch/ScreenPowerMain;->INSTANCE:Lnet/prototux/aare/launch/ScreenPowerMain;

    :try_start_18
    sget-object v3, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;
    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I
    const/16 v4, 0x1c
    const/4 v5, 0x1
    const/4 v0, 0x2
    if-lt v3, v4, :cond_2a
    new-array v3, v5, [Ljava/lang/String;
    const-string v4, "L"
    aput-object v4, v3, v1
    invoke-static {v3}, Lorg/lsposed/hiddenapibypass/HiddenApiBypass;->addHiddenApiExemptions([Ljava/lang/String;)Z

    :cond_2a
    invoke-direct {v2}, Lnet/prototux/aare/launch/ScreenPowerMain;->displayTokens()Ljava/util/List;
    move-result-object v2
    move-object v3, v2
    check-cast v3, Ljava/util/Collection;
    invoke-interface {v3}, Ljava/util/Collection;->isEmpty()Z
    move-result v3
    if-nez v3, :cond_73
    const-string v3, "android.view.SurfaceControl"
    invoke-static {v3}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;
    move-result-object v3
    const-string v4, "setDisplayPowerMode"
    new-array v0, v0, [Ljava/lang/Class;
    const-class v7, Landroid/os/IBinder;
    aput-object v7, v0, v1
    sget-object v7, Ljava/lang/Integer;->TYPE:Ljava/lang/Class;
    aput-object v7, v0, v5
    invoke-virtual {v3, v4, v0}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;
    move-result-object v0
    check-cast v2, Ljava/lang/Iterable;
    invoke-interface {v2}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;
    move-result-object v2

    :goto_53
    invoke-interface {v2}, Ljava/util/Iterator;->hasNext()Z
    move-result v3
    if-eqz v3, :cond_6c
    invoke-interface {v2}, Ljava/util/Iterator;->next()Ljava/lang/Object;
    move-result-object v3
    check-cast v3, Landroid/os/IBinder;
    invoke-static {v6}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v4
    filled-new-array {v3, v4}, [Ljava/lang/Object;
    move-result-object v3
    const/4 v4, 0x0
    invoke-virtual {v0, v4, v3}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;
    goto :goto_53

    :cond_6c
    sget-object v7, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    invoke-static {v7}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    move-result-object v7
    goto :goto_8a

    :cond_73
    const-string v7, "no physical display"
    new-instance v0, Ljava/lang/IllegalStateException;
    invoke-virtual {v7}, Ljava/lang/Object;->toString()Ljava/lang/String;
    move-result-object v7
    invoke-direct {v0, v7}, Ljava/lang/IllegalStateException;-><init>(Ljava/lang/String;)V
    throw v0
    :try_end_7f
    .catchall {:try_start_18 .. :try_end_7f} :catchall_7f

    :catchall_7f
    move-exception v7
    sget-object v0, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;
    invoke-static {v7}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;
    move-result-object v7
    invoke-static {v7}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    move-result-object v7

    :goto_8a
    invoke-static {v7}, Lkotlin/Result;->isSuccess-impl(Ljava/lang/Object;)Z
    move-result v0
    invoke-static {v6, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->applyScreenPowerBrightnessFallback(IZ)Z
    move-result v0
    return v0
.end method
"""
    txt = insert_before_end_of_methods(txt, try_set_power_method)
    open(p_sp, "w", encoding="utf-8").write(txt)

    # 2. LaunchHostService (ShellServer running via Shizuku or ADB with FLAG_TRUSTED=0x400): handle __VAU_SCREEN_OFF__ / __VAU_SCREEN_ON__
    p_lhs = os.path.join(aare_dir, "launch", "LaunchHostService.smali")
    txt = open(p_lhs, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    .line 191""",
        """    invoke-static {p1, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V

    const-string v0, "__VAU_SCREEN_OFF__"

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_chk_vau_on

    const/4 v0, 0x0

    invoke-static {v0}, Lnet/prototux/aare/launch/ScreenPowerMain;->trySetPower(I)Z

    return-void

    :cond_chk_vau_on
    const-string v0, "__VAU_SCREEN_ON__"

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_vau_norm

    const/4 v0, 0x2

    invoke-static {v0}, Lnet/prototux/aare/launch/ScreenPowerMain;->trySetPower(I)Z

    return-void

    :cond_vau_norm
    .line 191""",
        "LaunchHostService forceStop screen power hook",
    )
    txt = replace_once(
        txt,
        """    :cond_vau_norm
    .line 191""",
        """    :cond_vau_norm
    .line 191""",
        "LaunchHostService sanity check",
    )
    txt = replace_once(
        txt,
        """    .line 372
    const-class v0, Landroid/hardware/display/DisplayManager;

    invoke-virtual {p1, v0}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object p1

    move-object v1, p1

    check-cast v1, Landroid/hardware/display/DisplayManager;""",
        """    .line 372
    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->getShellDisplayManager(Landroid/content/Context;)Landroid/hardware/display/DisplayManager;

    move-result-object v1""",
        "LaunchHostService createDisplay ShellDisplayManager",
    )
    txt = replace_once(
        txt,
        """    :cond_9d
    check-cast v0, Landroid/content/Context;

    return-object v0""",
        """    :cond_9d
    check-cast v0, Landroid/content/Context;

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->wrapShellContext(Landroid/content/Context;)Landroid/content/Context;

    move-result-object v0

    return-object v0""",
        "LaunchHostService systemContext wrapShellContext",
    )
    open(p_lhs, "w", encoding="utf-8").write(txt)

    # 3. PhoneScreen: also allow ShellServer (Shizuku/AppLauncher) + WRITE_SETTINGS fallback when ADB isn't paired
    p_ps = os.path.join(aare_dir, "launch", "PhoneScreen.smali")
    txt = open(p_ps, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    :cond_1f
    const/4 p0, 0x0

    return p0""",
        """    :cond_1f
    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->isShellServerScreenAvailable(Landroid/content/Context;)Z

    move-result p0

    return p0""",
        "PhoneScreen available ShellServer check",
    )
    txt = replace_once(
        txt,
        """    .line 35
    const-string v0, "off"

    invoke-direct {p0, p1, v0}, Lnet/prototux/aare/launch/PhoneScreen;->run(Landroid/content/Context;Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_f

    const/4 p0, 0x0

    return p0""",
        """    .line 35
    const-string v0, "off"

    invoke-direct {p0, p1, v0}, Lnet/prototux/aare/launch/PhoneScreen;->run(Landroid/content/Context;Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_f

    const-string v0, "off"

    invoke-static {p1, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->runShellServerScreenPower(Landroid/content/Context;Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_f

    const/4 p0, 0x0

    return p0""",
        "PhoneScreen blank ShellServer fallback",
    )
    txt = replace_once(
        txt,
        """    .line 46
    const-string v0, "on"

    invoke-direct {p0, p1, v0}, Lnet/prototux/aare/launch/PhoneScreen;->run(Landroid/content/Context;Ljava/lang/String;)Z""",
        """    .line 46
    const-string v0, "on"

    invoke-direct {p0, p1, v0}, Lnet/prototux/aare/launch/PhoneScreen;->run(Landroid/content/Context;Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_vau_restored

    const-string v0, "on"

    invoke-static {p1, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->runShellServerScreenPower(Landroid/content/Context;Ljava/lang/String;)Z

    :cond_vau_restored""",
        "PhoneScreen restore ShellServer fallback",
    )
    open(p_ps, "w", encoding="utf-8").write(txt)

    # 4. AppLauncher: register connected ShellServer launcher instance for live PhoneScreen use
    p_al = os.path.join(aare_dir, "launch", "AppLauncher.smali")
    txt = open(p_al, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    iput-object v1, p0, Lnet/prototux/aare/launch/AppLauncher;->lastError:Ljava/lang/String;

    invoke-direct {p0}, Lnet/prototux/aare/launch/AppLauncher;->watch()V""",
        """    iput-object v1, p0, Lnet/prototux/aare/launch/AppLauncher;->lastError:Ljava/lang/String;

    invoke-direct {p0}, Lnet/prototux/aare/launch/AppLauncher;->watch()V

    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayMods;->registerActiveLauncher(Lnet/prototux/aare/launch/AppLauncher;)V""",
        "AppLauncher connect registerActiveLauncher",
    )
    open(p_al, "w", encoding="utf-8").write(txt)

    # 5. LaunchMain: when started as uid=0 root, drop to uid=2000 and re-exec app_process BEFORE /dev/binder opens so Binder.getCallingUid()==2000 matches com.android.shell
    p_lm = os.path.join(aare_dir, "launch", "LaunchMain.smali")
    txt = open(p_lm, "r", encoding="utf-8").read()
    txt = replace_once(
        txt,
        """    .line 28
    :cond_34
    :goto_34
    invoke-static {}, Landroid/os/Looper;->prepareMainLooper()V""",
        """    .line 28
    :cond_34
    :goto_34
    invoke-static {p0}, Lnet/prototux/aare/vauplay/VauPlayMods;->reexecLaunchMainAsShellIfRoot([Ljava/lang/String;)V

    invoke-static {}, Landroid/os/Looper;->prepareMainLooper()V""",
        "LaunchMain reexecLaunchMainAsShellIfRoot",
    )
    open(p_lm, "w", encoding="utf-8").write(txt)


def patch_car_performance_and_colors(aare_dir: str) -> None:
    """
    1. Bumps CarPhotoFetcher.processedCache LruCache capacity 10 -> 24 for zero-stutter garage switching.
    2. Short-circuits CarPhotoFetcher.loadStudioCatalog remote HTTP stall when bundled 40-car catalog loaded.
    3. Wires VauPlayMods.recolorCarBitmap fallback in CarPhotoFetcher.loadPhoto for dynamic in-memory tinting.
    """
    p_cpf = os.path.join(aare_dir, "car", "CarPhotoFetcher.smali")
    txt_cpf = open(p_cpf, "r", encoding="utf-8").read()
    txt_cpf = replace_once(
        txt_cpf,
        """    .line 55
    new-instance v0, Landroid/util/LruCache;

    const/16 v1, 0xa""",
        """    .line 55
    new-instance v0, Landroid/util/LruCache;

    const/16 v1, 0x18""",
        "CarPhotoFetcher LruCache 10->24",
    )
    open(p_cpf, "w", encoding="utf-8").write(txt_cpf)

    p_cat = os.path.join(aare_dir, "car", "CarPhotoFetcher$loadStudioCatalog$2.smali")
    txt_cat = open(p_cat, "r", encoding="utf-8").read()
    txt_cat = replace_once(
        txt_cat,
        """    .line 89
    :cond_b5
    new-instance p1, Ljava/io/File;""",
        """    .line 89
    :cond_b5
    invoke-virtual {v4}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result p1

    if-eqz p1, :cond_163

    new-instance p1, Ljava/io/File;""",
        "CarPhotoFetcher skip blocking remote catalog when local 40 cars loaded",
    )
    open(p_cat, "w", encoding="utf-8").write(txt_cat)

    p_lp = os.path.join(aare_dir, "car", "CarPhotoFetcher$loadPhoto$2.smali")
    txt_lp = open(p_lp, "r", encoding="utf-8").read()
    txt_lp = replace_once(
        txt_lp,
        """    if-eqz v9, :cond_140

    .line 226
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;""",
        """    if-eqz v9, :cond_140

    iget-object v11, v0, Lnet/prototux/aare/car/CarPhotoFetcher$loadPhoto$2;->$colorId:Ljava/lang/String;

    invoke-static {v9, v11}, Lnet/prototux/aare/vauplay/VauPlayMods;->recolorCarBitmap(Landroid/graphics/Bitmap;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v9

    .line 226
    sget-object v0, Lnet/prototux/aare/car/CarPhotoFetcher;->INSTANCE:Lnet/prototux/aare/car/CarPhotoFetcher;""",
        "CarPhotoFetcher dynamic recolorCarBitmap hook",
    )
    open(p_lp, "w", encoding="utf-8").write(txt_lp)


def patch_bridge_and_cloned_apps(aare_dir: str) -> None:
    """
    1. BridgeGrants Android 15 + Vivo OriginOS permissions (SYSTEM_ALERT_WINDOW, RECEIVE_SENSITIVE_NOTIFICATIONS).
    2. Support cloned/modded navigation & media packages (maps1, Morphe YouTube / YT Music, Waze Mod).
    """
    # A. BridgeGrants extra Android 15 + OriginOS grants
    p_bg = os.path.join(aare_dir, "launch", "BridgeGrants.smali")
    txt_bg = open(p_bg, "r", encoding="utf-8").read()
    txt_bg = replace_once(
        txt_bg,
        """    invoke-interface {v2, v3}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    .line 86
    move-object v2, v0""",
        """    invoke-interface {v2, v3}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    invoke-static {v1, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->appendExtraBridgeGrants(Landroid/content/Context;Ljava/util/List;)V

    .line 86
    move-object v2, v0""",
        "BridgeGrants Android 15 RECEIVE_SENSITIVE_NOTIFICATIONS + overlay",
    )
    open(p_bg, "w", encoding="utf-8").write(txt_bg)

    # B. DashboardPrimitivesKt.KNOWN_NAV_APPS: add maps1 + com.chisadin.wazemod
    p_dp = os.path.join(aare_dir, "ui", "car", "DashboardPrimitivesKt.smali")
    txt_dp = open(p_dp, "r", encoding="utf-8").read()
    txt_dp = replace_once(
        txt_dp,
        """    sput-object v0, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->HexagonShape:Landroidx/compose/ui/graphics/Shape;

    const/16 v0, 0xa

    .line 208
    new-array v0, v0, [Lkotlin/Pair;""",
        """    sput-object v0, Lnet/prototux/aare/ui/car/DashboardPrimitivesKt;->HexagonShape:Landroidx/compose/ui/graphics/Shape;

    const/16 v0, 0xc

    .line 208
    new-array v0, v0, [Lkotlin/Pair;""",
        "DashboardPrimitivesKt KNOWN_NAV_APPS size 10->12",
    )
    txt_dp = replace_once(
        txt_dp,
        """    const/16 v2, 0x9

    aput-object v1, v0, v2

    .line 207
    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const/16 v2, 0x9

    aput-object v1, v0, v2

    const-string v1, "com.google.android.apps.maps1"

    const-string v2, "Google Maps"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xa

    aput-object v1, v0, v2

    const-string/jumbo v1, "com.chisadin.wazemod"

    const-string v2, "Waze Mod"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    const/16 v2, 0xb

    aput-object v1, v0, v2

    .line 207
    invoke-static {v0}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "DashboardPrimitivesKt append maps1 + wazemod",
    )
    open(p_dp, "w", encoding="utf-8").write(txt_dp)

    # C. SplitScreenKt.NAV_APPS: add maps1 + com.chisadin.wazemod
    p_ss = os.path.join(aare_dir, "ui", "car", "SplitScreenKt.smali")
    txt_ss = open(p_ss, "r", encoding="utf-8").read()
    txt_ss = replace_once(
        txt_ss,
        """    const/4 v0, 0x7

    .line 987
    new-array v0, v0, [Ljava/lang/String;""",
        """    const/16 v0, 0x9

    .line 987
    new-array v0, v0, [Ljava/lang/String;""",
        "SplitScreenKt NAV_APPS size 7->9",
    )
    txt_ss = replace_once(
        txt_ss,
        """    const/4 v1, 0x6

    const-string v2, "com.sygic.aura"

    aput-object v2, v0, v1

    .line 986
    invoke-static {v0}, Lkotlin/collections/SetsKt;->setOf([Ljava/lang/Object;)Ljava/util/Set;""",
        """    const/4 v1, 0x6

    const-string v2, "com.sygic.aura"

    aput-object v2, v0, v1

    const/4 v1, 0x7

    const-string v2, "com.google.android.apps.maps1"

    aput-object v2, v0, v1

    const/16 v1, 0x8

    const-string/jumbo v2, "com.chisadin.wazemod"

    aput-object v2, v0, v1

    .line 986
    invoke-static {v0}, Lkotlin/collections/SetsKt;->setOf([Ljava/lang/Object;)Ljava/util/Set;""",
        "SplitScreenKt NAV_APPS add maps1 + wazemod",
    )
    open(p_ss, "w", encoding="utf-8").write(txt_ss)

    # D. DashVipGarage3Kt quick dock packages: add Morphe YouTube, Morphe YT Music, Google Maps1
    p_v3 = os.path.join(aare_dir, "ui", "car", "DashVipGarage3Kt.smali")
    txt_v3 = open(p_v3, "r", encoding="utf-8").read()
    txt_v3 = replace_once(
        txt_v3,
        """    const/16 v7, 0x8

    .line 724
    new-array v7, v7, [Ljava/lang/String;""",
        """    const/16 v7, 0xb

    .line 724
    new-array v7, v7, [Ljava/lang/String;""",
        "DashVipGarage3Kt quick dock size 8->11",
    )
    txt_v3 = replace_once(
        txt_v3,
        """    const/4 v10, 0x7

    .line 731
    const-string v14, "com.zing.zalo"

    aput-object v14, v7, v10

    .line 723
    invoke-static {v7}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        """    const/4 v10, 0x7

    .line 731
    const-string v14, "com.zing.zalo"

    aput-object v14, v7, v10

    const/16 v10, 0x8

    const-string v14, "app.morphe.android.youtube"

    aput-object v14, v7, v10

    const/16 v10, 0x9

    const-string v14, "com.google.android.apps.maps1"

    aput-object v14, v7, v10

    const/16 v10, 0xa

    const-string v14, "app.morphe.android.apps.youtube.music"

    aput-object v14, v7, v10

    .line 723
    invoke-static {v7}, Lkotlin/collections/CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;""",
        "DashVipGarage3Kt add Morphe YT/YTM + maps1",
    )
    open(p_v3, "w", encoding="utf-8").write(txt_v3)

    # E. CarRuntime.smali: resolve blank nav -> maps1 fallback + resolveYouTubePackage (supports Morphe)
    p_cr = os.path.join(aare_dir, "host", "CarRuntime.smali")
    txt_cr = open(p_cr, "r", encoding="utf-8").read()
    txt_cr = replace_once(
        txt_cr,
        """    if-eqz v1, :cond_68

    const-string v0, "com.google.android.apps.maps"

    :cond_68
    check-cast v0, Ljava/lang/String;""",
        """    if-eqz v1, :cond_68

    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->resolveNavPackage(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v0

    :cond_68
    check-cast v0, Ljava/lang/String;""",
        "CarRuntime resolveNavPackage fallback",
    )
    m_yt = re.search(
        r"    if-ne v0, v4, :cond_c1\r?\n\r?\n    \.line 1044.*?    :goto_be\r?\n",
        txt_cr,
        re.DOTALL,
    )
    assert m_yt is not None, "CarRuntime YouTube resolver block not found"
    txt_cr = (
        txt_cr[: m_yt.start()]
        + """    if-ne v0, v4, :cond_c1

    .line 1044
    iget-object v0, p0, Lnet/prototux/aare/host/CarRuntime;->context:Landroid/content/Context;

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->resolveYouTubePackage(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v0

    .line 1271
    :goto_be
"""
        + txt_cr[m_yt.end() :]
    )
    open(p_cr, "w", encoding="utf-8").write(txt_cr)

    # F. CarRuntime$actions$1.prefersPhoneApp: recognize Morphe YouTube / YT Music
    p_cra = os.path.join(aare_dir, "host", "CarRuntime$actions$1.smali")
    txt_cra = open(p_cra, "r", encoding="utf-8").read()
    txt_cra = replace_once(
        txt_cra,
        """    if-nez p0, :cond_4c

    return v2

    :cond_4c
    const/4 p0, 0x1

    return p0
.end method


# virtual methods
.method public answerCall()V""",
        """    if-nez p0, :cond_4c

    invoke-static {p1}, Lnet/prototux/aare/vauplay/VauPlayMods;->isExtraPhonePreferredApp(Ljava/lang/String;)Z

    move-result p0

    if-nez p0, :cond_4c

    return v2

    :cond_4c
    const/4 p0, 0x1

    return p0
.end method


# virtual methods
.method public answerCall()V""",
        "CarRuntime$actions$1 prefersPhoneApp Morphe support",
    )
    open(p_cra, "w", encoding="utf-8").write(txt_cra)


def patch_audio_volume_and_vip3_layout(aare_dir: str) -> None:
    # 1. CarAudioOut.loop: boost non-silent PCM16 samples via digital AGC + soft-knee limiter
    p_audio = os.path.join(aare_dir, "audio", "CarAudioOut.smali")
    txt_audio = open(p_audio, "r", encoding="utf-8").read()
    txt_audio = replace_once(
        txt_audio,
        """    invoke-virtual {v6, v11, v7, v8}, Lnet/prototux/aare/audio/CarAudioOut$Companion;->isSilent([BII)Z

    move-result v6

    if-nez v6, :cond_8a

    move-wide/from16 v20, v4""",
        """    invoke-virtual {v6, v11, v7, v8}, Lnet/prototux/aare/audio/CarAudioOut$Companion;->isSilent([BII)Z

    move-result v6

    if-nez v6, :cond_8a

    invoke-static {v11, v7, v8}, Lnet/prototux/aare/vauplay/VauPlayMods;->boostPcm16([BII)V

    move-wide/from16 v20, v4""",
        "CarAudioOut.loop digital PCM16 loudness boost",
    )
    open(p_audio, "w", encoding="utf-8").write(txt_audio)

    # 1b. Expand CaptureMethods.MEDIA_USAGES to send ALL audio (media, game, unknown, accessibility, sonification,
    #     alarm, notifications, ringtone, comms, events) to the car without overlapping GUIDANCE_USAGES [12, 16]
    p_cm = os.path.join(aare_dir, "audio", "CaptureMethods.smali")
    txt_cm = open(p_cm, "r", encoding="utf-8").read()
    txt_cm = replace_once(
        txt_cm,
        """    const/16 v0, 0xe

    const/4 v1, 0x0

    const/4 v2, 0x1

    .line 58
    filled-new-array {v2, v0, v1}, [I

    move-result-object v0

    sput-object v0, Lnet/prototux/aare/audio/CaptureMethods;->MEDIA_USAGES:[I""",
        """    const/16 v0, 0xc

    new-array v0, v0, [I

    fill-array-data v0, :vau_all_media_usages

    sput-object v0, Lnet/prototux/aare/audio/CaptureMethods;->MEDIA_USAGES:[I""",
        "CaptureMethods.MEDIA_USAGES expand to all 12 audio usages",
    )
    txt_cm = replace_once(
        txt_cm,
        """    sput-object v0, Lnet/prototux/aare/audio/CaptureMethods;->GUIDANCE_USAGES:[I

    return-void
.end method""",
        """    sput-object v0, Lnet/prototux/aare/audio/CaptureMethods;->GUIDANCE_USAGES:[I

    return-void

    :vau_all_media_usages
    .array-data 4
        0x1
        0xe
        0x0
        0xb
        0xd
        0x4
        0x5
        0x6
        0x7
        0x8
        0x9
        0xa
    .end array-data
.end method""",
        "CaptureMethods array-data for all 12 audio usages",
    )
    open(p_cm, "w", encoding="utf-8").write(txt_cm)

    # 1c. PlaybackCaptureSource (MediaProjection fallback): also capture GUIDANCE (12) & ASSISTANT (16)
    p_pcs = os.path.join(aare_dir, "audio", "PlaybackCaptureSource.smali")
    txt_pcs = open(p_pcs, "r", encoding="utf-8").read()
    txt_pcs = replace_once(
        txt_pcs,
        """    :cond_21
    invoke-virtual {v0}, Landroid/media/AudioPlaybackCaptureConfiguration$Builder;->build()Landroid/media/AudioPlaybackCaptureConfiguration;""",
        """    :cond_21
    const/16 v5, 0xc

    invoke-virtual {v0, v5}, Landroid/media/AudioPlaybackCaptureConfiguration$Builder;->addMatchingUsage(I)Landroid/media/AudioPlaybackCaptureConfiguration$Builder;

    const/16 v5, 0x10

    invoke-virtual {v0, v5}, Landroid/media/AudioPlaybackCaptureConfiguration$Builder;->addMatchingUsage(I)Landroid/media/AudioPlaybackCaptureConfiguration$Builder;

    invoke-virtual {v0}, Landroid/media/AudioPlaybackCaptureConfiguration$Builder;->build()Landroid/media/AudioPlaybackCaptureConfiguration;""",
        "PlaybackCaptureSource include GUIDANCE (12) and ASSISTANT (16) usages",
    )
    open(p_pcs, "w", encoding="utf-8").write(txt_pcs)

    # 2. DashVipGarage3Kt: RESTORE VIP 3 to original 3-column layout, expose Vip3DockBtn-sW7UJKQ as public,
    #    and add LacViet greeting/arrival singleton buttons to dock
    p_vip3 = os.path.join(aare_dir, "ui", "car", "DashVipGarage3Kt.smali")
    txt_vip3 = open(p_vip3, "r", encoding="utf-8").read()

    # 2a. Expose Vip3DockBtn-sW7UJKQ as public so all launchers/docks can share it
    txt_vip3 = replace_once(
        txt_vip3,
        ".method private static final Vip3DockBtn-sW7UJKQ(",
        ".method public static final Vip3DockBtn-sW7UJKQ(",
        "DashVipGarage3 make Vip3DockBtn-sW7UJKQ public",
    )

    # 2a2. Make VIP 3 cleanly 2 frames only: Car frame (0.34f) + 1 large frame (0.66f), remove col3
    #      Keep col2 header/body untouched so ALL original Kotlin registers (v41,v48,v51,v63,v77/v78,v11/v12) stay 100% intact.
    txt_vip3 = replace_once(
        txt_vip3,
        "    const v17, 0x3e9eb852    # 0.31f",
        "    const v17, 0x3f28f5c3    # 0.66f",
        "DashVipGarage3 expand frame 2 weight 0.31 -> 0.66",
    )
    col3_start = """    .line 1696
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 454"""
    col3_end = """    .line 241
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 1125
    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 2152
    invoke-interface {v5}, Landroidx/compose/runtime/Composer;->endNode()V"""
    c3_s = txt_vip3.find(col3_start)
    c3_e = txt_vip3.find(col3_end, c3_s if c3_s != -1 else 0)
    assert c3_s != -1 and c3_e != -1, "Could not locate 3rd column block in DashVipGarage3Kt.smali"
    txt_vip3 = (
        txt_vip3[: c3_s + len("    .line 1696\n    invoke-static {v5}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V\n\n")]
        + txt_vip3[c3_e:]
    )

    # 2b. Add Greeting (DirectionsCar, teal) & Arrival (VauPlayIcons CarDoorOpen, amber) singleton buttons in VIP 3 dock
    dock_anchor = """    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 549"""
    dock_replacement = """    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    # LacViet: Greeting on board button (Chao len xe)
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v2, 0xff14b8a6L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    sget-object v2, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    move-object/from16 v19, v2

    check-cast v19, Lkotlin/jvm/functions/Function0;

    const/16 v21, 0xc30

    const/16 v22, 0x4

    const/16 v18, 0x0

    move-object/from16 v20, v5

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    # LacViet: Goodbye on arrival button (Chao xuong xe - custom car-open-door icon)
    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v2, 0xfff59e0bL

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    sget-object v2, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    move-object/from16 v19, v2

    check-cast v19, Lkotlin/jvm/functions/Function0;

    const/16 v21, 0xc30

    const/16 v22, 0x4

    const/16 v18, 0x0

    move-object/from16 v20, v5

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 549"""
    txt_vip3 = replace_once(
        txt_vip3,
        dock_anchor,
        dock_replacement,
        "DashVipGarage3 dock LacViet greeting & arrival buttons",
    )
    open(p_vip3, "w", encoding="utf-8").write(txt_vip3)

    # 3. DashVipGarageKt (VIP 1): add LacViet buttons right after Mic icon button
    p_vip1 = os.path.join(aare_dir, "ui", "car", "DashVipGarageKt.smali")
    txt_vip1 = open(p_vip1, "r", encoding="utf-8").read()
    vip1_anchor = """    .line 2104
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    .line 611"""
    vip1_rep = """    .line 2104
    invoke-static {v15}, Landroidx/compose/runtime/ComposerKt;->sourceInformationMarkerEnd(Landroidx/compose/runtime/Composer;)V

    # LacViet: Greeting & Arrival buttons on VIP 1 dock (save/restore v15 Composer via v20)
    move-object/from16 v20, v15

    sget-object v10, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v10}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v11, 0xff14b8a6L

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    sget-object v19, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v19, Lkotlin/jvm/functions/Function0;

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v15

    const-wide v11, 0xfff59e0bL

    invoke-static {v11, v12}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v16

    const/16 v18, 0x0

    sget-object v19, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v19, Lkotlin/jvm/functions/Function0;

    const/16 v21, 0xc30

    const/16 v22, 0x4

    invoke-static/range {v15 .. v22}, Lnet/prototux/aare/ui/car/DashVipGarage3Kt;->Vip3DockBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    move-object/from16 v15, v20

    .line 611"""
    txt_vip1 = replace_once(txt_vip1, vip1_anchor, vip1_rep, "DashVipGarage (VIP 1) dock LacViet buttons")
    open(p_vip1, "w", encoding="utf-8").write(txt_vip1)

    # 4. PremiumDashboardsKt (CompactCarBottomBar): add LacViet buttons after Mic
    p_prem = os.path.join(aare_dir, "ui", "car", "PremiumDashboardsKt.smali")
    txt_prem = open(p_prem, "r", encoding="utf-8").read()
    prem_anchor = """    invoke-static/range {v2 .. v9}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 213"""
    prem_rep = """    invoke-static/range {v2 .. v9}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    # LacViet: Greeting & Arrival buttons on CompactCarBottomBar
    sget-object v2, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;

    invoke-static {v2}, Landroidx/compose/material/icons/rounded/DirectionsCarKt;->getDirectionsCar(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v2

    const-wide v3, 0xff14b8a6L

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v3

    const/4 v5, 0x0

    sget-object v6, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->GREETING:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v6, Lkotlin/jvm/functions/Function0;

    const/16 v8, 0xc30

    const/4 v9, 0x4

    invoke-static/range {v2 .. v9}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayIcons;->getCarDoorOpen()Landroidx/compose/ui/graphics/vector/ImageVector;

    move-result-object v2

    const-wide v3, 0xfff59e0bL

    invoke-static {v3, v4}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v3

    const/4 v5, 0x0

    sget-object v6, Lnet/prototux/aare/vauplay/VauPlayPassengerAction;->ARRIVAL:Lnet/prototux/aare/vauplay/VauPlayPassengerAction;

    check-cast v6, Lkotlin/jvm/functions/Function0;

    const/16 v8, 0xc30

    const/4 v9, 0x4

    invoke-static/range {v2 .. v9}, Lnet/prototux/aare/ui/car/PremiumDashboardsKt;->CompactBarBtn-sW7UJKQ(Landroidx/compose/ui/graphics/vector/ImageVector;JZLkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V

    .line 213"""
    txt_prem = replace_once(txt_prem, prem_anchor, prem_rep, "PremiumDashboardsKt CompactCarBottomBar LacViet buttons")
    open(p_prem, "w", encoding="utf-8").write(txt_prem)

    # 5. DesktopDockKt (global car dock across desktop, apps & split-screen): add buttons next to DockClock
    p_dd = os.path.join(aare_dir, "ui", "car", "DesktopDockKt.smali")
    txt_dd = open(p_dd, "r", encoding="utf-8").read()
    dd_anchor = """    invoke-static/range {v10 .. v16}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockClock-DxzAY5Q(JZFLandroidx/compose/runtime/Composer;II)V

    invoke-interface {v14}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V"""
    dd_rep = """    invoke-static/range {v10 .. v16}, Lnet/prototux/aare/ui/car/DesktopDockKt;->DockClock-DxzAY5Q(JZFLandroidx/compose/runtime/Composer;II)V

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
    txt_dd = replace_once(txt_dd, dd_anchor, dd_rep, "DesktopDockKt LacViet buttons")
    open(p_dd, "w", encoding="utf-8").write(txt_dd)

    # 3. DashboardStoreScreenKt: remove section "5. Chọn ứng dụng 2 khung (VIP 3)"
    p_store = os.path.join(aare_dir, "ui", "DashboardStoreScreenKt.smali")
    txt_store = open(p_store, "r", encoding="utf-8").read()
    txt_store = replace_once(
        txt_store,
        """    .line 1495
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        """    const-string v116, ""

    const-string v118, ""

    const-string v119, ""

    const-string v120, ""

    goto :goto_264f

    .line 1495
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;""",
        "DashboardStoreScreenKt skip section 5 (VIP 3 2-frame app picker)",
    )
    open(p_store, "w", encoding="utf-8").write(txt_store)


def patch_all_bytecode(smali_classes4_dir: str) -> dict:
    aare_dir = os.path.join(smali_classes4_dir, "net", "prototux", "aare")
    assert os.path.isdir(aare_dir), f"Missing directory: {aare_dir}"

    patch_build_config(aare_dir)
    patch_account(aare_dir)
    patch_account_ui_and_telemetry(aare_dir)
    patch_logging_and_support(aare_dir)
    patch_only_3_vip_dashboards(aare_dir)
    patch_car_performance_and_colors(aare_dir)
    patch_bridge_and_cloned_apps(aare_dir)
    patch_audio_volume_and_vip3_layout(aare_dir)
    patch_screen_power_fallback(aare_dir)
    patch_waze_mod(aare_dir)
    rebranded_files = rebrand_const_strings_across_aare(aare_dir)

    return {
        "unlocked_dashboards": len(ONLY_3_VIP_DASHBOARDS),
        "rebranded_smali_files": rebranded_files,
        "paint_colors": 15,
    }
