.class public final Lnet/prototux/aare/vauplay/VauPlayGainSection;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function2;


# static fields
.field public static final INSTANCE:Lnet/prototux/aare/vauplay/VauPlayGainSection;


# direct methods
.method static constructor <clinit>()V
    .registers 1

    new-instance v0, Lnet/prototux/aare/vauplay/VauPlayGainSection;

    invoke-direct {v0}, Lnet/prototux/aare/vauplay/VauPlayGainSection;-><init>()V

    sput-object v0, Lnet/prototux/aare/vauplay/VauPlayGainSection;->INSTANCE:Lnet/prototux/aare/vauplay/VauPlayGainSection;

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    check-cast p1, Landroidx/compose/runtime/Composer;

    check-cast p2, Ljava/lang/Number;

    invoke-virtual {p2}, Ljava/lang/Number;->intValue()I

    move-result p2

    invoke-virtual {p0, p1, p2}, Lnet/prototux/aare/vauplay/VauPlayGainSection;->invoke(Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;

    move-result-object p0

    return-object p0
.end method

.method public final invoke(Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;
    .registers 32

    move-object/from16 v4, p1

    # Remember MutableState<String> holding current gain key ("0", "3", "6")
    const v0, 0x3b8a1c42

    invoke-interface {v4, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v0

    sget-object v1, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual {v1}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v1

    if-ne v0, v1, :cond_has_state

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->getGainKey()Ljava/lang/String;

    move-result-object v0

    const/4 v1, 0x0

    const/4 v2, 0x2

    invoke-static {v0, v1, v2, v1}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v0

    invoke-interface {v4, v0}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    :cond_has_state
    move-object v6, v0

    check-cast v6, Landroidx/compose/runtime/MutableState;

    # Remember options list: ["0"->"Tắt", "3"->"+3 dB", "6"->"+6 dB"]
    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v1

    sget-object v2, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual {v2}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v2

    if-ne v1, v2, :cond_has_opts

    invoke-static {}, Lnet/prototux/aare/vauplay/VauPlayAudioGain;->buildOptions()Ljava/util/List;

    move-result-object v1

    invoke-interface {v4, v1}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    :cond_has_opts
    check-cast v1, Ljava/util/List;

    # Remember callback Function1<String, Unit>
    invoke-interface {v4}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v3

    sget-object v2, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual {v2}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v2

    if-ne v3, v2, :cond_has_cb

    new-instance v3, Lnet/prototux/aare/vauplay/VauPlayGainCallback;

    invoke-direct {v3, v6}, Lnet/prototux/aare/vauplay/VauPlayGainCallback;-><init>(Landroidx/compose/runtime/MutableState;)V

    invoke-interface {v4, v3}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    :cond_has_cb
    check-cast v3, Lkotlin/jvm/functions/Function1;

    invoke-interface {v6}, Landroidx/compose/runtime/MutableState;->getValue()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/String;

    const-string v0, "N\u1ebfu VauPlay nghe nh\u1ecf h\u01a1n ngu\u1ed3n kh\u00e1c tr\u00ean xe, th\u1eed +3 dB r\u1ed3i +6 dB"

    const/4 v5, 0x0

    invoke-static/range {v0 .. v5}, Lnet/prototux/aare/ui/MainActivityKt;->Choices(Ljava/lang/String;Ljava/util/List;Ljava/lang/String;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V

    # Helper caption explaining instant apply, no phone/call volume change, and auto-limiting
    const-string v0, "\u00c1p d\u1ee5ng ngay cho \u00e2m thanh VauPlay; kh\u00f4ng \u0111\u1ed5i \u00e2m l\u01b0\u1ee3ng \u0111i\u1ec7n tho\u1ea1i ho\u1eb7c cu\u1ed9c g\u1ecdi. T\u1ef1 gi\u1ea3m m\u1ee9c b\u00f9 khi t\u00edn hi\u1ec7u \u0111\u00e3 l\u1edbn \u0111\u1ec3 h\u1ea1n ch\u1ebf m\u00e9o ti\u1ebfng."

    const/4 v1, 0x0

    const-wide v2, 0xff9aa4b2L

    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J

    move-result-wide v2

    const/4 v4, 0x0

    const/16 v5, 0xc

    invoke-static {v5}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v5

    const/4 v7, 0x0

    const/4 v8, 0x0

    const/4 v9, 0x0

    const-wide/16 v10, 0x0

    const/4 v12, 0x0

    const/4 v13, 0x0

    const/16 v14, 0x11

    invoke-static {v14}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J

    move-result-wide v14

    const/16 v16, 0x0

    const/16 v17, 0x1

    const/16 v18, 0x0

    const/16 v19, 0x0

    const/16 v20, 0x0

    const/16 v21, 0x0

    move-object/from16 v22, p1

    const v23, 0x30186

    const/16 v24, 0x0

    const v25, 0x3dfaa

    invoke-static/range {v0 .. v25}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V

    invoke-interface/range {p1 .. p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method
