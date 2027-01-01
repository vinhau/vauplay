package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.Handler;
import android.os.Looper;
import android.text.Layout;
import android.text.StaticLayout;
import android.text.TextPaint;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.widget.Toast;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Right Navigation Gauge ("• DẪN ĐƯỜNG") for DashMapDualDial:
 * - Renders segmented blue perimeter ticks, rounded blue turn badge + distance,
 *   2-line wrapped road/instruction text, 3-column metrics (phút | km còn lại | đến lúc),
 *   and interactive Speaker Mute + Red Cancel buttons.
 * - Scales proportionally for smooth shrink/grow animation between Map and YouTube modes.
 * - Supports horizontal swipe to switch between Maps/Waze and YouTube/YT Morphe.
 */
public final class VauPlayNavGaugeView extends View {

    private static final String[] MAP_PRIORITY = {
            "com.google.android.apps.maps",
            "org.ungoogled.android.apps.maps.microg1",
            "com.chisadin.linhtinh",
            "com.chisadin.wazemod",
            "com.waze",
            "vn.vietmap.live",
            "com.vietmap.s2",
            "vn.vietmap.s1"
    };

    private static final String[] YT_PRIORITY = {
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube",
            "com.google.android.youtube"
    };

    private static volatile String sLastNavPkgBeforeYt = "com.google.android.apps.maps";
    private static volatile java.lang.ref.WeakReference<View> sLastAnchorRef = new java.lang.ref.WeakReference<>(null);
    private static final Handler UI = new Handler(Looper.getMainLooper());

    public static View getLastAnchorView() {
        java.lang.ref.WeakReference<View> ref = sLastAnchorRef;
        return ref != null ? ref.get() : null;
    }

    private CarUiState mState;
    private boolean mNight = true;
    private VauPlayNavDataStore.NavSnapshot mSnap = new VauPlayNavDataStore.NavSnapshot();

    private final float mDensity;
    private final float mTouchSlop;
    private float mDownX;
    private float mDownY;
    private boolean mDraggingX;
    private boolean mSwiped;

    private float mSpkCx, mSpkCy, mCancelCx, mCancelCy, mBtnHitR;
    private boolean mButtonsInteractive;

    private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mTickPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mArrowPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final TextPaint mStreetPaint = new TextPaint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mTextPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path mPath = new Path();
    private final RectF mOval = new RectF();
    private final Matrix mMat = new Matrix();
    private final RectF mBoxRect = new RectF();

    private int mCachedDim = -1;
    private boolean mCachedNight = true;
    private RadialGradient mBgGrad;
    private LinearGradient mIconGrad;
    private LinearGradient mCancelGrad;

    private final Typeface mBoldTf = Typeface.create("sans-serif", Typeface.BOLD);
    private final Typeface mMedTf = Typeface.create("sans-serif-medium", Typeface.NORMAL);
    private final Typeface mNormTf = Typeface.create("sans-serif", Typeface.NORMAL);

    private final Runnable mStoreListener = new Runnable() {
        @Override
        public void run() {
            refreshData();
        }
    };

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayNavGaugeView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(final CarUiState state, final boolean night) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlayNavGaugeView) {
                    ((VauPlayNavGaugeView) view).bind(state, night);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayNavGaugeView(Context ctx) {
        super(ctx);
        mDensity = ctx != null ? ctx.getResources().getDisplayMetrics().density : 2.0f;
        mTouchSlop = ctx != null ? ViewConfiguration.get(ctx).getScaledTouchSlop() : 16f;
        setClickable(true);
        setFocusable(false);
        mTickPaint.setStyle(Paint.Style.STROKE);
        mTickPaint.setStrokeCap(Paint.Cap.ROUND);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        sLastAnchorRef = new java.lang.ref.WeakReference<View>(this);
        VauPlayNavDataStore.addListener(mStoreListener);
        refreshData();
    }

    @Override
    protected void onDetachedFromWindow() {
        VauPlayNavDataStore.removeListener(mStoreListener);
        super.onDetachedFromWindow();
    }

    public void bind(CarUiState state, boolean night) {
        mState = state;
        mNight = night;
        refreshData();
    }

    private void refreshData() {
        mSnap = VauPlayNavDataStore.extract(getContext(), mState);
        invalidate();
    }

    @Override
    public boolean onTouchEvent(MotionEvent ev) {
        int act = ev.getActionMasked();
        if (act == MotionEvent.ACTION_DOWN) {
            if (getParent() != null) {
                getParent().requestDisallowInterceptTouchEvent(true);
            }
            mDownX = ev.getX();
            mDownY = ev.getY();
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        if (act == MotionEvent.ACTION_MOVE) {
            float dx = ev.getX() - mDownX;
            float dy = ev.getY() - mDownY;
            if (!mDraggingX && Math.abs(dx) > mTouchSlop * 0.75f && Math.abs(dx) > Math.abs(dy)) {
                mDraggingX = true;
                if (getParent() != null) {
                    getParent().requestDisallowInterceptTouchEvent(true);
                }
            }
            if (!mSwiped && Math.abs(dx) >= 18f * mDensity && Math.abs(dx) > Math.abs(dy)) {
                mSwiped = true;
                onSwipeDial();
            }
            return true;
        }
        if (act == MotionEvent.ACTION_UP) {
            float dx = ev.getX() - mDownX;
            float dy = ev.getY() - mDownY;
            if (!mSwiped && Math.abs(dx) >= 18f * mDensity && Math.abs(dx) > Math.abs(dy)) {
                mSwiped = true;
                onSwipeDial();
            } else if (!mDraggingX && !mSwiped && Math.hypot(dx, dy) < mTouchSlop * 1.4f) {
                handleTap(ev.getX(), ev.getY());
            }
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        if (act == MotionEvent.ACTION_CANCEL) {
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        return super.onTouchEvent(ev);
    }

    private void handleTap(float x, float y) {
        Context ctx = getContext();
        if (ctx == null) return;
        if (mButtonsInteractive) {
            if (Math.hypot(x - mSpkCx, y - mSpkCy) <= mBtnHitR) {
                VauPlayNavDataStore.toggleVoiceMuted(ctx);
                invalidate();
                return;
            }
            if (Math.hypot(x - mCancelCx, y - mCancelCy) <= mBtnHitR) {
                android.util.Log.i("VauPlayNavGauge", "tap X cancel active=" + mSnap.active + " app=" + mSnap.navAppLabel);
                VauPlayNavDataStore.cancelNavigation(ctx);
                refreshData();
                return;
            }
        }
        if (!mSnap.active) {
            sLastAnchorRef = new java.lang.ref.WeakReference<View>(this);
            VauPlayDestSearchOverlay.show(this, ctx, false);
        }
    }

    private void onSwipeDial() {
        Context ctx = getContext();
        if (ctx == null) return;
        PackageManager pm = ctx.getPackageManager();
        String curMain = resolveMainPkg();
        android.util.Log.i("VauPlayNavGauge", "onSwipeDial curMain=" + curMain);

        if (VauPlayVip3State.isYoutubePkg(curMain)) {
            String mapPkg = resolvePrimaryMap(pm);
            if (sLastNavPkgBeforeYt != null && !VauPlayVip3State.isYoutubePkg(sLastNavPkgBeforeYt) && isInstalled(pm, sLastNavPkgBeforeYt)) {
                mapPkg = sLastNavPkgBeforeYt;
            }
            switchMainCanvas(mapPkg);
            return;
        }

        String ytPkg = resolvePrimaryYt(pm);
        if (ytPkg == null) {
            android.util.Log.w("VauPlayNavGauge", "onSwipeDial no YouTube package installed");
            Toast.makeText(ctx, "Chưa cài YouTube / YT Morphe", Toast.LENGTH_SHORT).show();
            return;
        }
        sLastNavPkgBeforeYt = curMain;
        switchMainCanvas(ytPkg);
    }

    private void switchMainCanvas(final String pkg) {
        try {
            if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
            }
            VauPlayVip3State.closeMapHudYoutube();
            UI.post(new Runnable() {
                @Override
                public void run() {
                    try {
                        Object rt = VauPlayVip3State.getCarRuntime();
                        android.util.Log.i("VauPlayNavGauge", "switchMainCanvas pkg=" + pkg + " rt=" + (rt != null));
                        if (rt != null) {
                            Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                            if (actions != null) {
                                actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, pkg);
                            }
                        }
                    } catch (Throwable t) {
                        android.util.Log.w("VauPlayNavGauge", "switchMainCanvas err: " + t.getMessage());
                    }
                }
            });
        } catch (Throwable ignored) {
        }
    }

    private String resolveMainPkg() {
        if (mState != null) {
            try {
                String p = mState.getDashboardNavPkg();
                if (p != null && !p.isEmpty()) return p;
            } catch (Throwable ignored) {
            }
        }
        return "com.google.android.apps.maps";
    }

    private static String resolvePrimaryMap(PackageManager pm) {
        for (String p : MAP_PRIORITY) {
            if (isInstalled(pm, p)) return p;
        }
        return "com.google.android.apps.maps";
    }

    private static String resolvePrimaryYt(PackageManager pm) {
        for (String p : YT_PRIORITY) {
            if (isInstalled(pm, p)) return p;
        }
        return null;
    }

    private static boolean isInstalled(PackageManager pm, String pkg) {
        if (pm == null || pkg == null || pkg.isEmpty()) return false;
        try {
            if (pm.getLaunchIntentForPackage(pkg) != null) return true;
        } catch (Throwable ignored) {
        }
        try {
            pm.getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        int w = getWidth();
        int h = getHeight();
        float d = Math.min(w, h);
        if (d <= 8f) return;

        float cx = w * 0.5f;
        float cy = h * 0.5f;
        float R = d * 0.485f;

        if (mCachedDim != (int) d || mCachedNight != mNight || mBgGrad == null) {
            mCachedDim = (int) d;
            mCachedNight = mNight;
            int[] bgColors = mNight
                    ? new int[]{0xEB0F172A, 0xCC0A101E, 0x99060912}
                    : new int[]{0xF6FFFFFF, 0xE8F1F5F9, 0xCCF8FAFC};
            mBgGrad = new RadialGradient(
                    cx, cy, R,
                    bgColors,
                    new float[]{0f, 0.72f, 1f},
                    Shader.TileMode.CLAMP
            );
            float boxHalf = d * 0.11f;
            mIconGrad = new LinearGradient(0, -boxHalf, 0, boxHalf, 0xFF38BDF8, 0xFF0284C7, Shader.TileMode.CLAMP);
            mCancelGrad = new LinearGradient(0, -d * 0.06f, 0, d * 0.06f, 0xFFF87171, 0xFFDC2626, Shader.TileMode.CLAMP);
        }

        final int fgPrimary = mNight ? Color.WHITE : 0xFF0F172A;
        final int fgSecondary = mNight ? 0xA6FFFFFF : 0xFF475569;
        final float rSafe = R * 0.83f;

        // 1. Classic DualNavDial Circle + 1.5dp Cyan Ring (matching Left SpeedDial)
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setShader(mBgGrad);
        c.drawCircle(cx, cy, R, mPaint);
        mPaint.setShader(null);

        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(Math.max(1.4f, 1.5f * mDensity * (d / Math.max(1f, 180f * mDensity))));
        mPaint.setColor(0x8006B6D4);
        c.drawCircle(cx, cy, R - mPaint.getStrokeWidth() * 0.5f, mPaint);

        // 2. Classic 24-Tick Perimeter Ring (every 15 deg, matching DualNavDial y cu)
        float rOuter = R * 0.90f - Math.max(1.5f, d * 0.01f);
        float majorLen = R * 0.088f;
        float minorLen = R * 0.045f;
        for (int i = 0; i < 24; i++) {
            double rad = Math.toRadians(i * 15.0);
            boolean major = (i % 3 == 0);
            float rInner = rOuter - (major ? majorLen : minorLen);
            mTickPaint.setStrokeWidth(major ? Math.max(1.6f, d * 0.010f) : Math.max(1.0f, d * 0.006f));
            mTickPaint.setColor(major
                    ? (mNight ? 0x8CFFFFFF : 0x8C0F172A)
                    : (mNight ? 0x33FFFFFF : 0x330F172A));
            float cos = (float) Math.cos(rad);
            float sin = (float) Math.sin(rad);
            c.drawLine(cx + rOuter * cos, cy + rOuter * sin, cx + rInner * cos, cy + rInner * sin, mTickPaint);
        }

        // 3. Top "• DẪN ĐƯỜNG" Header (auto-fitted to top chord)
        float topY = cy - R * 0.54f;
        mTextPaint.setTypeface(mBoldTf);
        mTextPaint.setTextAlign(Paint.Align.LEFT);
        mTextPaint.setTextSize(d * 0.042f);
        mTextPaint.setColor(fgSecondary);
        String headerTxt = "DẪN ĐƯỜNG";
        float txtW = mTextPaint.measureText(headerTxt);
        float dotR = Math.max(2.0f, d * 0.012f);
        float gapDot = d * 0.016f;
        float totalHeaderW = dotR * 2f + gapDot + txtW;
        float startX = cx - totalHeaderW * 0.5f;

        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(mSnap.active ? 0xFF22C55E : 0xFF06B6D4);
        c.drawCircle(startX + dotR, topY - d * 0.013f, dotR, mPaint);
        c.drawText(headerTxt, startX + dotR * 2f + gapDot, topY, mTextPaint);

        if (!mSnap.active) {
            drawIdleBody(c, cx, cy, R, d, fgPrimary, fgSecondary);
            mButtonsInteractive = false;
            return;
        }

        // 4. Main Row: Rounded Turn Box + Bold Distance, auto-fitted inside circular chord
        float mainCenterY = cy - R * 0.24f;
        float chordMain = safeChordW(mainCenterY - cy, rSafe) * 0.90f;
        float boxSize = d * 0.178f;
        mTextPaint.setTypeface(mBoldTf);
        mTextPaint.setTextSize(d * 0.132f);
        String valStr = (mSnap.distVal == null || mSnap.distVal.isEmpty()) ? "--" : mSnap.distVal;
        String unitStr = mSnap.distUnit != null ? mSnap.distUnit : "";
        float valW = mTextPaint.measureText(valStr);

        Paint unitPaint = mArrowPaint;
        unitPaint.reset();
        unitPaint.setAntiAlias(true);
        unitPaint.setTypeface(mMedTf);
        unitPaint.setTextSize(d * 0.066f);
        unitPaint.setColor(fgSecondary);
        float unitW = unitStr.isEmpty() ? 0f : unitPaint.measureText(" " + unitStr);

        float gapBoxTxt = d * 0.036f;
        float totalMainW = boxSize + gapBoxTxt + valW + unitW;
        float rowScale = totalMainW > chordMain ? (chordMain / Math.max(1f, totalMainW)) : 1.0f;

        float finalBox = boxSize * rowScale;
        float finalGap = gapBoxTxt * rowScale;
        mTextPaint.setTextSize(d * 0.132f * rowScale);
        unitPaint.setTextSize(d * 0.066f * rowScale);
        valW = mTextPaint.measureText(valStr);
        unitW = unitStr.isEmpty() ? 0f : unitPaint.measureText(" " + unitStr);
        totalMainW = finalBox + finalGap + valW + unitW;

        float boxLeft = cx - totalMainW * 0.5f;
        float boxTop = mainCenterY - finalBox * 0.5f;
        mBoxRect.set(boxLeft, boxTop, boxLeft + finalBox, boxTop + finalBox);

        c.save();
        c.translate(boxLeft + finalBox * 0.5f, mainCenterY);
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setShader(mIconGrad);
        float rx = finalBox * 0.28f;
        RectF localBox = new RectF(-finalBox * 0.5f, -finalBox * 0.5f, finalBox * 0.5f, finalBox * 0.5f);
        c.drawRoundRect(localBox, rx, rx, mPaint);
        mPaint.setShader(null);
        c.restore();

        float padArrow = finalBox * 0.17f;
        VauPlayNavArrowView.drawDirectionGlyph(
                c,
                boxLeft + padArrow,
                boxTop + padArrow,
                finalBox - 2f * padArrow,
                finalBox - 2f * padArrow,
                mSnap.dir,
                mSnap.arrowBmp,
                Color.WHITE,
                Color.WHITE,
                mPaint,
                mPath,
                mOval,
                mMat
        );

        float textBaseY = mainCenterY + mTextPaint.getTextSize() * 0.35f;
        float numX = boxLeft + finalBox + finalGap;
        mTextPaint.setColor(fgPrimary);
        mTextPaint.setTextAlign(Paint.Align.LEFT);
        c.drawText(valStr, numX, textBaseY, mTextPaint);
        if (!unitStr.isEmpty()) {
            c.drawText(" " + unitStr, numX + valW, textBaseY, unitPaint);
        }

        // 5. Road / Instruction Line (wrapped strictly to inner circular chord)
        String street = mSnap.street != null ? mSnap.street : "";
        float streetTop = cy + R * 0.00f;
        float chordStreet = safeChordW((streetTop + d * 0.055f) - cy, rSafe) * 0.92f;
        mStreetPaint.setColor(fgPrimary);
        mStreetPaint.setTypeface(mMedTf);
        float streetSize = street.length() > 26 ? (d * 0.044f) : (d * 0.051f);
        mStreetPaint.setTextSize(streetSize);
        int wrapW = Math.max(36, Math.round(chordStreet));
        StaticLayout sl = StaticLayout.Builder
                .obtain(street, 0, street.length(), mStreetPaint, wrapW)
                .setAlignment(Layout.Alignment.ALIGN_CENTER)
                .setMaxLines(2)
                .setEllipsize(android.text.TextUtils.TruncateAt.END)
                .build();
        c.save();
        float slOffset = sl.getLineCount() == 1 ? (d * 0.022f) : 0f;
        c.translate(cx - wrapW * 0.5f, streetTop + slOffset);
        sl.draw(c);
        c.restore();

        // 6. Three-Column Metrics Row constrained inside lower chord: [phút] | [km] | [đến]
        float metValY = cy + R * 0.335f;
        float metLblY = metValY + Math.max(d * 0.048f, 9f * mDensity);
        float chordMet = safeChordW(metLblY - cy, rSafe) * 0.92f;
        float colDx = Math.min(R * 0.37f, chordMet * 0.31f);
        float maxColW = colDx * 0.88f;

        drawMetricCol(c, cx - colDx, metValY, metLblY, d, maxColW, mSnap.minutesVal, "phút", fgPrimary, fgSecondary);
        drawMetricCol(c, cx, metValY, metLblY, d, maxColW, mSnap.kmVal, "km", fgPrimary, fgSecondary);
        drawMetricCol(c, cx + colDx, metValY, metLblY, d, maxColW, mSnap.etaClock, "đến", fgPrimary, fgSecondary);

        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(Math.max(1f, d * 0.004f));
        mPaint.setColor(mNight ? 0x26FFFFFF : 0x260F172A);
        float divTop = metValY - d * 0.050f;
        float divBot = metLblY + d * 0.008f;
        c.drawLine(cx - colDx * 0.5f, divTop, cx - colDx * 0.5f, divBot, mPaint);
        c.drawLine(cx + colDx * 0.5f, divTop, cx + colDx * 0.5f, divBot, mPaint);

        // 7. Bottom Circular Buttons: Speaker Mute Toggle + Red Cancel X
        float btnY = cy + R * 0.625f;
        float btnR = d * 0.066f;
        float chordBtns = safeChordW(btnY - cy, rSafe) * 0.88f;
        float btnDx = Math.min(R * 0.22f, chordBtns * 0.28f);
        mSpkCx = cx - btnDx;
        mSpkCy = btnY;
        mCancelCx = cx + btnDx;
        mCancelCy = btnY;
        mBtnHitR = btnR * 1.55f;
        mButtonsInteractive = true;

        // Speaker button
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(mSnap.voiceMuted ? 0x557F1D1D : (mNight ? 0x3894A3B8 : 0x260F172A));
        c.drawCircle(mSpkCx, mSpkCy, btnR, mPaint);
        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(Math.max(1f, d * 0.006f));
        mPaint.setColor(mSnap.voiceMuted ? 0xAAEF4444 : (mNight ? 0x44FFFFFF : 0x330F172A));
        c.drawCircle(mSpkCx, mSpkCy, btnR, mPaint);
        drawSpeakerGlyph(c, mSpkCx, mSpkCy, btnR * 0.56f, mSnap.voiceMuted, fgPrimary);

        // Cancel Red X button
        c.save();
        c.translate(mCancelCx, mCancelCy);
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setShader(mCancelGrad);
        c.drawCircle(0f, 0f, btnR, mPaint);
        mPaint.setShader(null);
        c.restore();
        drawCancelXGlyph(c, mCancelCx, mCancelCy, btnR * 0.42f);
    }

    private static float safeChordW(float dyFromCenter, float rSafe) {
        float ady = Math.abs(dyFromCenter);
        if (ady >= rSafe * 0.96f) return rSafe * 0.35f;
        return 2.0f * (float) Math.sqrt(Math.max(1.0f, rSafe * rSafe - ady * ady));
    }

    private void drawIdleBody(Canvas c, float cx, float cy, float R, float d, int fgPrimary, int fgSecondary) {
        float rSafe = R * 0.83f;
        // Classic DualNavDial circular translucent cyan arrow badge
        float badgeR = d * 0.115f;
        float badgeCy = cy - R * 0.14f;
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(0x2E06B6D4);
        c.drawCircle(cx, badgeCy, badgeR, mPaint);

        float pad = badgeR * 0.44f;
        VauPlayNavArrowView.drawDirectionGlyph(
                c,
                cx - badgeR + pad,
                badgeCy - badgeR + pad,
                (badgeR - pad) * 2f,
                (badgeR - pad) * 2f,
                VauPlayNavArrowView.DIR_STRAIGHT,
                null,
                0xFF06B6D4,
                0xFF06B6D4,
                mPaint,
                mPath,
                mOval,
                mMat
        );

        float yTitle = cy + R * 0.21f;
        float wTitle = safeChordW(yTitle - cy, rSafe) * 0.90f;
        drawFittedSingleLine(c, "Chưa dẫn đường", cx, yTitle, d * 0.058f, wTitle, mBoldTf, fgPrimary);

        String sub = "Chỉ đường từ " + (mSnap.navAppLabel != null && !mSnap.navAppLabel.isEmpty() ? mSnap.navAppLabel : "bản đồ");
        float ySub = cy + R * 0.39f;
        float wSub = safeChordW(ySub - cy, rSafe) * 0.88f;
        drawFittedSingleLine(c, sub, cx, ySub, d * 0.042f, wSub, mNormTf, fgSecondary);
    }

    private void drawFittedSingleLine(Canvas c, String text, float cx, float y,
                                      float idealSize, float maxW, Typeface tf, int color) {
        if (text == null) text = "";
        mTextPaint.setTextAlign(Paint.Align.CENTER);
        mTextPaint.setTypeface(tf);
        mTextPaint.setColor(color);
        mTextPaint.setTextSize(idealSize);
        float w = mTextPaint.measureText(text);
        if (w > maxW && w > 1f) {
            mTextPaint.setTextSize(Math.max(8f, idealSize * (maxW / w)));
        }
        c.drawText(text, cx, y, mTextPaint);
    }

    private void drawMetricCol(Canvas c, float x, float valY, float lblY, float d, float maxColW,
                               String val, String lbl, int fgPrimary, int fgSecondary) {
        String vStr = (val != null && !val.isEmpty()) ? val : "--";
        drawFittedSingleLine(c, vStr, x, valY, d * 0.058f, maxColW, mBoldTf, fgPrimary);

        String lStr = lbl != null ? lbl : "";
        float lblSize = Math.max(d * 0.036f, 7.2f * mDensity);
        drawFittedSingleLine(c, lStr, x, lblY, Math.min(lblSize, d * 0.044f), maxColW, mNormTf, fgSecondary);
    }

    private void drawSpeakerGlyph(Canvas c, float cx, float cy, float r, boolean muted, int fgPrimary) {
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(muted ? 0xFFFCA5A5 : fgPrimary);
        mPath.reset();
        mPath.moveTo(cx - r * 0.85f, cy - r * 0.35f);
        mPath.lineTo(cx - r * 0.35f, cy - r * 0.35f);
        mPath.lineTo(cx + r * 0.20f, cy - r * 0.85f);
        mPath.lineTo(cx + r * 0.20f, cy + r * 0.85f);
        mPath.lineTo(cx - r * 0.35f, cy + r * 0.35f);
        mPath.lineTo(cx - r * 0.85f, cy + r * 0.35f);
        mPath.close();
        c.drawPath(mPath, mPaint);

        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeCap(Paint.Cap.ROUND);
        mPaint.setStrokeWidth(Math.max(1.5f, r * 0.22f));
        if (!muted) {
            mOval.set(cx + r * 0.05f, cy - r * 0.45f, cx + r * 0.65f, cy + r * 0.45f);
            c.drawArc(mOval, -50f, 100f, false, mPaint);
            mOval.set(cx - r * 0.05f, cy - r * 0.78f, cx + r * 0.95f, cy + r * 0.78f);
            c.drawArc(mOval, -50f, 100f, false, mPaint);
        } else {
            mPaint.setColor(0xFFEF4444);
            c.drawLine(cx - r * 0.85f, cy - r * 0.85f, cx + r * 0.85f, cy + r * 0.85f, mPaint);
        }
    }

    private void drawCancelXGlyph(Canvas c, float cx, float cy, float r) {
        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeCap(Paint.Cap.ROUND);
        mPaint.setColor(Color.WHITE);
        mPaint.setStrokeWidth(Math.max(1.8f, r * 0.32f));
        c.drawLine(cx - r, cy - r, cx + r, cy + r, mPaint);
        c.drawLine(cx + r, cy - r, cx - r, cy + r, mPaint);
    }
}
