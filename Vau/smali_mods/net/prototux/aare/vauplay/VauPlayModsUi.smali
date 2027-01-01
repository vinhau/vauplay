.class public final Lnet/prototux/aare/vauplay/VauPlayModsUi;
.super Ljava/lang/Object;

.method private constructor <init>()V
    .registers 1
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    return-void
.end method

# ------------------------------------------------------------------------------
# QuickCarPaintBar(CarUiState, CarActions, Composer) -> < [● ColorName] > on Car VIP 1
# ------------------------------------------------------------------------------
.method public static final QuickCarPaintBar(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;Landroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x2a104c11
    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-virtual {p0}, Lnet/prototux/aare/ui/car/CarUiState;->getVipCarPaint()Ljava/lang/String;
    move-result-object v0
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->getCurrentPaintLabel(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->getCurrentPaintComposeColor(Ljava/lang/String;)J
    move-result-wide v2

    const/4 v0, -0x1
    invoke-static {p0, p1, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makeCarPaintAction(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;I)Lkotlin/jvm/functions/Function0;
    move-result-object v4

    const/4 v0, 0x1
    invoke-static {p0, p1, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makeCarPaintAction(Lnet/prototux/aare/ui/car/CarUiState;Lnet/prototux/aare/ui/car/CarActions;I)Lkotlin/jvm/functions/Function0;
    move-result-object v5

    move-object v6, p2
    invoke-static/range {v1 .. v6}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->renderQuickPaintRow(Ljava/lang/String;JLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

# ------------------------------------------------------------------------------
# QuickPhonePaintBar(MutableState<String>, Composer) -> < [● ColorName] > in Phone Customizer
# ------------------------------------------------------------------------------
.method public static final QuickPhonePaintBar(Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x2a104c22
    invoke-interface {p1, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-interface {p0}, Landroidx/compose/runtime/MutableState;->getValue()Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Ljava/lang/String;

    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->getCurrentPaintLabel(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-static {v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->getCurrentPaintComposeColor(Ljava/lang/String;)J
    move-result-wide v2

    const/4 v0, -0x1
    invoke-static {p0, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makePhonePaintAction(Landroidx/compose/runtime/MutableState;I)Lkotlin/jvm/functions/Function0;
    move-result-object v4

    const/4 v0, 0x1
    invoke-static {p0, v0}, Lnet/prototux/aare/vauplay/VauPlayMods;->makePhonePaintAction(Landroidx/compose/runtime/MutableState;I)Lkotlin/jvm/functions/Function0;
    move-result-object v5

    move-object v6, p1
    invoke-static/range {v1 .. v6}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->renderQuickPaintRow(Ljava/lang/String;JLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V

    invoke-interface {p1}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

# ------------------------------------------------------------------------------
# renderQuickPaintRow(String label, long swatch, Function0 prev, Function0 next, Composer c)
# Params: p0=label, p1..p2=swatch, p3=prev, p4=next, p5=composer
# ------------------------------------------------------------------------------
.method private static final renderQuickPaintRow(Ljava/lang/String;JLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    .registers 40

    move-object/from16 v10, p5

    const v0, 0x3b11a001
    invoke-interface {v10, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    # Row modifier = fillMaxWidth().padding(0.dp, 4.dp)
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/4 v1, 0x0
    const/4 v2, 0x1
    const/4 v3, 0x0
    invoke-static {v0, v1, v2, v3}, Landroidx/compose/foundation/layout/SizeKt;->fillMaxWidth$default(Landroidx/compose/ui/Modifier;FILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/high16 v1, 0x40800000    # 4.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    const/4 v2, 0x0
    invoke-static {v0, v2, v1}, Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4(Landroidx/compose/ui/Modifier;FF)Landroidx/compose/ui/Modifier;
    move-result-object v0

    # Row(horizontalArrangement = Arrangement.getCenter(), verticalAlignment = CenterVertically)
    sget-object v1, Landroidx/compose/foundation/layout/Arrangement;->INSTANCE:Landroidx/compose/foundation/layout/Arrangement;
    invoke-virtual {v1}, Landroidx/compose/foundation/layout/Arrangement;->getCenter()Landroidx/compose/foundation/layout/Arrangement$HorizontalOrVertical;
    move-result-object v1
    check-cast v1, Landroidx/compose/foundation/layout/Arrangement$Horizontal;
    sget-object v2, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;
    invoke-virtual {v2}, Landroidx/compose/ui/Alignment$Companion;->getCenterVertically()Landroidx/compose/ui/Alignment$Vertical;
    move-result-object v2
    const/16 v3, 0x36
    invoke-static {v1, v2, v10, v3}, Landroidx/compose/foundation/layout/RowKt;->rowMeasurePolicy(Landroidx/compose/foundation/layout/Arrangement$Horizontal;Landroidx/compose/ui/Alignment$Vertical;Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/layout/MeasurePolicy;
    move-result-object v1

    const/4 v11, 0x0
    invoke-static {v10, v11}, Landroidx/compose/runtime/ComposablesKt;->getCurrentCompositeKeyHashCode(Landroidx/compose/runtime/Composer;I)J
    move-result-wide v2
    invoke-static {v2, v3}, Ljava/lang/Long;->hashCode(J)I
    move-result v2
    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->getCurrentCompositionLocalMap()Landroidx/compose/runtime/CompositionLocalMap;
    move-result-object v3
    invoke-static {v10, v0}, Landroidx/compose/ui/ComposedModifierKt;->materializeModifier(Landroidx/compose/runtime/Composer;Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    sget-object v4, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v4}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getConstructor()Lkotlin/jvm/functions/Function0;
    move-result-object v4

    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->startReusableNode()V
    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->getInserting()Z
    move-result v5
    if-eqz v5, :cond_row_use
    invoke-interface {v10, v4}, Landroidx/compose/runtime/Composer;->createNode(Lkotlin/jvm/functions/Function0;)V
    goto :goto_row_upd
    :cond_row_use
    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->useNode()V
    :goto_row_upd
    invoke-static {v10}, Landroidx/compose/runtime/Updater;->constructor-impl(Landroidx/compose/runtime/Composer;)Landroidx/compose/runtime/Composer;
    move-result-object v4
    sget-object v5, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v5}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetMeasurePolicy()Lkotlin/jvm/functions/Function2;
    move-result-object v5
    invoke-static {v4, v1, v5}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetResolvedCompositionLocals()Lkotlin/jvm/functions/Function2;
    move-result-object v1
    invoke-static {v4, v3, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v1
    sget-object v2, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v2}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetCompositeKeyHash()Lkotlin/jvm/functions/Function2;
    move-result-object v2
    invoke-static {v4, v1, v2}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getApplyOnDeactivatedNodeAssertion()Lkotlin/jvm/functions/Function1;
    move-result-object v1
    invoke-static {v4, v1}, Landroidx/compose/runtime/Updater;->reconcile-impl(Landroidx/compose/runtime/Composer;Lkotlin/jvm/functions/Function1;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetModifier()Lkotlin/jvm/functions/Function2;
    move-result-object v1
    invoke-static {v4, v0, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    # --- Child 1: Left Arrow Button (<) ---
    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;
    invoke-static {v0}, Landroidx/compose/material/icons/rounded/ChevronLeftKt;->getChevronLeft(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;
    move-result-object v0
    move-object/from16 v1, p3
    invoke-static {v0, v1, v10}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->renderArrowButton(Landroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V

    # --- Spacer 8.dp ---
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41000000    # 8.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # --- Child 2: Swatch dot 10.dp ---
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41200000    # 10.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v12
    invoke-static {}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->getCircleShape()Landroidx/compose/foundation/shape/RoundedCornerShape;
    move-result-object v15
    check-cast v15, Landroidx/compose/ui/graphics/Shape;
    move-wide/from16 v13, p1
    const/16 v16, 0x0
    const/16 v17, 0x0
    invoke-static/range {v12 .. v17}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x0
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/BoxKt;->Box(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # --- Spacer 6.dp ---
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x40c00000    # 6.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # --- Child 3: Color Name Label ---
    move-object/from16 v0, p0
    const/4 v1, 0x0
    const-wide v2, 0xfff8fafcL
    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J
    move-result-wide v2
    const/4 v4, 0x0
    const/16 v5, 0xc
    invoke-static {v5}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J
    move-result-wide v5
    const/4 v7, 0x0
    sget-object v8, Landroidx/compose/ui/text/font/FontWeight;->Companion:Landroidx/compose/ui/text/font/FontWeight$Companion;
    invoke-virtual {v8}, Landroidx/compose/ui/text/font/FontWeight$Companion;->getSemiBold()Landroidx/compose/ui/text/font/FontWeight;
    move-result-object v8
    const/4 v9, 0x0
    move-object/from16 v27, v10
    const-wide/16 v10, 0x0
    const/4 v12, 0x0
    const/4 v13, 0x0
    const-wide/16 v14, 0x0
    const/16 v16, 0x0
    const/16 v17, 0x0
    const/16 v18, 0x0
    const/16 v19, 0x0
    const/16 v20, 0x0
    const/16 v21, 0x0
    move-object/from16 v22, v27
    const/16 v23, 0x180
    const/16 v24, 0x0
    const v25, 0x3ffaa
    invoke-static/range {v0 .. v25}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V
    move-object/from16 v10, v27

    # --- Spacer 8.dp ---
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41000000    # 8.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->width-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # --- Child 4: Right Arrow Button (>) ---
    sget-object v0, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;
    invoke-static {v0}, Landroidx/compose/material/icons/rounded/ChevronRightKt;->getChevronRight(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;
    move-result-object v0
    move-object/from16 v1, p4
    invoke-static {v0, v1, v10}, Lnet/prototux/aare/vauplay/VauPlayModsUi;->renderArrowButton(Landroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V

    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->endNode()V
    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

.method private static final renderArrowButton(Landroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    .registers 14

    const v0, 0x3b11a002
    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41e00000    # 28.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    invoke-static {}, Landroidx/compose/foundation/shape/RoundedCornerShapeKt;->getCircleShape()Landroidx/compose/foundation/shape/RoundedCornerShape;
    move-result-object v1
    check-cast v1, Landroidx/compose/ui/graphics/Shape;
    invoke-static {v0, v1}, Landroidx/compose/ui/draw/ClipKt;->clip(Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/Shape;)Landroidx/compose/ui/Modifier;
    move-result-object v0

    const-wide v1, 0x33ffffffL
    invoke-static {v1, v2}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J
    move-result-wide v1
    const/4 v3, 0x0
    const/4 v4, 0x2
    const/4 v5, 0x0
    invoke-static/range {v0 .. v5}, Landroidx/compose/foundation/BackgroundKt;->background-bw27NRU$default(Landroidx/compose/ui/Modifier;JLandroidx/compose/ui/graphics/Shape;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0

    const/4 v1, 0x0
    const/4 v2, 0x0
    const/4 v3, 0x0
    const/4 v4, 0x0
    const/16 v6, 0xf
    const/4 v7, 0x0
    move-object v5, p1
    invoke-static/range {v0 .. v7}, Landroidx/compose/foundation/ClickableKt;->clickable-oSLSa3U$default(Landroidx/compose/ui/Modifier;ZLjava/lang/String;Landroidx/compose/ui/semantics/Role;Landroidx/compose/foundation/interaction/MutableInteractionSource;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Landroidx/compose/ui/Modifier;
    move-result-object v0

    sget-object v1, Landroidx/compose/ui/Alignment;->Companion:Landroidx/compose/ui/Alignment$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/Alignment$Companion;->getCenter()Landroidx/compose/ui/Alignment;
    move-result-object v1
    const/4 v2, 0x0
    invoke-static {v1, v2}, Landroidx/compose/foundation/layout/BoxKt;->maybeCachedBoxMeasurePolicy(Landroidx/compose/ui/Alignment;Z)Landroidx/compose/ui/layout/MeasurePolicy;
    move-result-object v1

    invoke-static {p2, v2}, Landroidx/compose/runtime/ComposablesKt;->getCurrentCompositeKeyHashCode(Landroidx/compose/runtime/Composer;I)J
    move-result-wide v2
    invoke-static {v2, v3}, Ljava/lang/Long;->hashCode(J)I
    move-result v2
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->getCurrentCompositionLocalMap()Landroidx/compose/runtime/CompositionLocalMap;
    move-result-object v3
    invoke-static {p2, v0}, Landroidx/compose/ui/ComposedModifierKt;->materializeModifier(Landroidx/compose/runtime/Composer;Landroidx/compose/ui/Modifier;)Landroidx/compose/ui/Modifier;
    move-result-object v0
    sget-object v4, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v4}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getConstructor()Lkotlin/jvm/functions/Function0;
    move-result-object v4

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->startReusableNode()V
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->getInserting()Z
    move-result v5
    if-eqz v5, :cond_box_use
    invoke-interface {p2, v4}, Landroidx/compose/runtime/Composer;->createNode(Lkotlin/jvm/functions/Function0;)V
    goto :goto_box_upd
    :cond_box_use
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->useNode()V
    :goto_box_upd
    invoke-static {p2}, Landroidx/compose/runtime/Updater;->constructor-impl(Landroidx/compose/runtime/Composer;)Landroidx/compose/runtime/Composer;
    move-result-object v4
    sget-object v5, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v5}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetMeasurePolicy()Lkotlin/jvm/functions/Function2;
    move-result-object v5
    invoke-static {v4, v1, v5}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetResolvedCompositionLocals()Lkotlin/jvm/functions/Function2;
    move-result-object v1
    invoke-static {v4, v3, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v1
    sget-object v2, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v2}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetCompositeKeyHash()Lkotlin/jvm/functions/Function2;
    move-result-object v2
    invoke-static {v4, v1, v2}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getApplyOnDeactivatedNodeAssertion()Lkotlin/jvm/functions/Function1;
    move-result-object v1
    invoke-static {v4, v1}, Landroidx/compose/runtime/Updater;->reconcile-impl(Landroidx/compose/runtime/Composer;Lkotlin/jvm/functions/Function1;)V
    sget-object v1, Landroidx/compose/ui/node/ComposeUiNode;->Companion:Landroidx/compose/ui/node/ComposeUiNode$Companion;
    invoke-virtual {v1}, Landroidx/compose/ui/node/ComposeUiNode$Companion;->getSetModifier()Lkotlin/jvm/functions/Function2;
    move-result-object v1
    invoke-static {v4, v0, v1}, Landroidx/compose/runtime/Updater;->set-impl(Landroidx/compose/runtime/Composer;Ljava/lang/Object;Lkotlin/jvm/functions/Function2;)V

    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41900000    # 18.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->size-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v2

    sget-object v0, Landroidx/compose/ui/graphics/Color;->Companion:Landroidx/compose/ui/graphics/Color$Companion;
    invoke-virtual {v0}, Landroidx/compose/ui/graphics/Color$Companion;->getWhite-0d7_KjU()J
    move-result-wide v3

    const/4 v1, 0x0
    const/16 v6, 0x1b0
    const/4 v7, 0x0
    move-object v0, p0
    move-object v5, p2
    invoke-static/range {v0 .. v7}, Landroidx/compose/material3/IconKt;->Icon-ww6aTOc(Landroidx/compose/ui/graphics/vector/ImageVector;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/runtime/Composer;II)V

    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endNode()V
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

# ------------------------------------------------------------------------------
# WazeModPackageRow(Composer) -> Device package status + "Cài Waze Mod cho thiết bị"
# ------------------------------------------------------------------------------
.method public static final WazeModPackageRow(Landroidx/compose/runtime/Composer;)V
    .registers 30

    move-object/from16 v10, p0
    const v0, 0x2a104c33
    invoke-interface {v10, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;
    move-result-object v0
    check-cast v0, Landroidx/compose/runtime/CompositionLocal;
    invoke-interface {v10, v0}, Landroidx/compose/runtime/Composer;->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;
    move-result-object v0
    move-object/from16 v27, v0
    check-cast v27, Landroid/content/Context;

    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;
    move-result-object v0
    sget-object v1, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;
    invoke-virtual {v1}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;
    move-result-object v1
    if-ne v0, v1, :cond_has_waze_state
    invoke-static/range {v27 .. v27}, Lnet/prototux/aare/vauplay/VauPlayMods;->getWazeModStatusSummary(Landroid/content/Context;)Ljava/lang/String;
    move-result-object v0
    const/4 v1, 0x2
    const/4 v2, 0x0
    invoke-static {v0, v2, v1, v2}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;
    move-result-object v0
    invoke-interface {v10, v0}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V
    :cond_has_waze_state
    move-object/from16 v28, v0
    check-cast v28, Landroidx/compose/runtime/MutableState;

    invoke-static/range {v27 .. v27}, Lnet/prototux/aare/vauplay/VauPlayMods;->getWazeModStatusSummary(Landroid/content/Context;)Ljava/lang/String;
    move-result-object v0
    move-object/from16 v1, v28
    invoke-interface {v1, v0}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    # Spacer 8.dp
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x41000000    # 8.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # Text summary from MutableState: "App đang chọn: ..."
    invoke-interface/range {v28 .. v28}, Landroidx/compose/runtime/MutableState;->getValue()Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Ljava/lang/String;
    const/4 v1, 0x0
    const-wide v2, 0xff94a3b8L
    invoke-static {v2, v3}, Landroidx/compose/ui/graphics/ColorKt;->Color(J)J
    move-result-wide v2
    const/4 v4, 0x0
    const/16 v5, 0xc
    invoke-static {v5}, Landroidx/compose/ui/unit/TextUnitKt;->getSp(I)J
    move-result-wide v5
    const/4 v7, 0x0
    const/4 v8, 0x0
    const/4 v9, 0x0
    move-object/from16 v26, v10
    const-wide/16 v10, 0x0
    const/4 v12, 0x0
    const/4 v13, 0x0
    const-wide/16 v14, 0x0
    const/16 v16, 0x0
    const/16 v17, 0x0
    const/16 v18, 0x0
    const/16 v19, 0x0
    const/16 v20, 0x0
    const/16 v21, 0x0
    move-object/from16 v22, v26
    const/16 v23, 0x180
    const/16 v24, 0x0
    const v25, 0x3ffea
    invoke-static/range {v0 .. v25}, Landroidx/compose/material3/TextKt;->Text-Nvy7gAk(Ljava/lang/String;Landroidx/compose/ui/Modifier;JLandroidx/compose/foundation/text/TextAutoSize;JLandroidx/compose/ui/text/font/FontStyle;Landroidx/compose/ui/text/font/FontWeight;Landroidx/compose/ui/text/font/FontFamily;JLandroidx/compose/ui/text/style/TextDecoration;Landroidx/compose/ui/text/style/TextAlign;JIZIILkotlin/jvm/functions/Function1;Landroidx/compose/ui/text/TextStyle;Landroidx/compose/runtime/Composer;III)V
    move-object/from16 v10, v26

    # Spacer 6.dp
    sget-object v0, Landroidx/compose/ui/Modifier;->Companion:Landroidx/compose/ui/Modifier$Companion;
    check-cast v0, Landroidx/compose/ui/Modifier;
    const/high16 v1, 0x40c00000    # 6.0f
    invoke-static {v1}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F
    move-result v1
    invoke-static {v0, v1}, Landroidx/compose/foundation/layout/SizeKt;->height-3ABfNKs(Landroidx/compose/ui/Modifier;F)Landroidx/compose/ui/Modifier;
    move-result-object v0
    const/4 v1, 0x6
    invoke-static {v0, v10, v1}, Landroidx/compose/foundation/layout/SpacerKt;->Spacer(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)V

    # Pill("Chọn app cảnh báo tốc độ (Waze Mod / app khác)", Download, makeSpeedAppPickerAction(ctx, statusState))
    const-string v0, "Ch\u1ecdn app c\u1ea3nh b\u00e1o t\u1ed1c \u0111\u1ed9 (Waze Mod / app kh\u00e1c)"
    sget-object v1, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;
    invoke-static {v1}, Landroidx/compose/material/icons/rounded/DownloadKt;->getDownload(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;
    move-result-object v1
    move-object/from16 v2, v27
    move-object/from16 v3, v28
    invoke-static {v2, v3}, Lnet/prototux/aare/vauplay/VauPlayMods;->makeSpeedAppPickerAction(Landroid/content/Context;Landroidx/compose/runtime/MutableState;)Lkotlin/jvm/functions/Function0;
    move-result-object v2
    const/4 v3, 0x0
    invoke-static {v0, v1, v2, v10, v3}, Lnet/prototux/aare/ui/MainActivityKt;->Pill(Ljava/lang/String;Landroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V

    invoke-interface {v10}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method
