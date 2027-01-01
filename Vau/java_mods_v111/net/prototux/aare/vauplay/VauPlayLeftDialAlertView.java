package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.Handler;
import android.os.Looper;
import android.view.View;

import java.lang.ref.WeakReference;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;

/**
 * Compact Waze Mod / Vietmap Alert Pill rendered at bottom-center INSIDE the Left Speedometer Dial.
 * Supports ALL Waze Mod alerts shown in "Cấu hình Waze":
 *   1 = Camera tốc độ (600m)
 *   2 = Camera đèn đỏ (600m)
 *   3 = Cảnh sát (600m)
 *   4 = Nguy hiểm trên đường (600m)
 *   5 = Tai nạn (1000m)
 *   6 = Kẹt xe (1000m)
 *   7 = Làn bị chặn (600m)
 *   8 = Vùng giám sát: đường phố (700m) / quốc lộ (1000m) / tốc độ TB
 *   9 = Quá tốc độ (overspeed)
 */
public final class VauPlayLeftDialAlertView extends View {

    public static final int ALERT_NONE = 0;
    public static final int ALERT_SPEED_CAM = 1;
    public static final int ALERT_RED_LIGHT = 2;
    public static final int ALERT_POLICE = 3;
    public static final int ALERT_HAZARD = 4;
    public static final int ALERT_ACCIDENT = 5;
    public static final int ALERT_JAM = 6;
    public static final int ALERT_LANE_CLOSED = 7;
    public static final int ALERT_AVG_ZONE = 8;
    public static final int ALERT_OVERSPEED = 9;

    public static final class AlertSnapshot {
        public final int type;
        public final String label;
        public final int distanceM;
        public final int speedVal;
        public final boolean urgent;
        public final long expiresAt;

        public AlertSnapshot(int type, String label, int distanceM, int speedVal, boolean urgent, long expiresAt) {
            this.type = type;
            this.label = label != null ? label : "";
            this.distanceM = distanceM;
            this.speedVal = speedVal;
            this.urgent = urgent;
            this.expiresAt = expiresAt;
        }
    }

    private static volatile AlertSnapshot sActiveAlert = null;
    private static volatile WeakReference<VauPlayLeftDialAlertView> sViewRef = null;
    private static final Handler UI = new Handler(Looper.getMainLooper());

    private static final Runnable CLEAR_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            AlertSnapshot a = sActiveAlert;
            if (a != null && System.currentTimeMillis() >= a.expiresAt) {
                sActiveAlert = null;
                invalidateActive();
            }
        }
    };

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayLeftDialAlertView(ctx);
        }
    };

    private static final Function1<View, Unit> UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayLeftDialAlertView) {
                sViewRef = new WeakReference<>((VauPlayLeftDialAlertView) v);
                v.invalidate();
            }
            return Unit.INSTANCE;
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updater() {
        return UPDATER;
    }

    public static boolean isAttached() {
        WeakReference<VauPlayLeftDialAlertView> ref = sViewRef;
        VauPlayLeftDialAlertView v = ref != null ? ref.get() : null;
        return v != null && v.isAttachedToWindow() && v.getVisibility() == View.VISIBLE;
    }

    public static void showAlert(int type, String label, int distanceM, int speedVal, boolean urgent, long durationMs) {
        if (type == ALERT_NONE || label == null || label.isEmpty()) return;
        long now = System.currentTimeMillis();
        long exp = now + Math.max(2500L, durationMs);
        AlertSnapshot cur = sActiveAlert;
        // Keep higher-priority urgent alert (e.g. overspeed) from being masked by lower-priority jam while active
        if (cur != null && now < cur.expiresAt && cur.type == ALERT_OVERSPEED && type != ALERT_OVERSPEED) {
            return;
        }
        sActiveAlert = new AlertSnapshot(type, label, distanceM, speedVal, urgent, exp);
        UI.removeCallbacks(CLEAR_RUNNABLE);
        UI.postDelayed(CLEAR_RUNNABLE, Math.max(2500L, durationMs) + 80L);
        invalidateActive();
    }

    public static void clearAlert() {
        sActiveAlert = null;
        UI.removeCallbacks(CLEAR_RUNNABLE);
        invalidateActive();
    }

    private static void invalidateActive() {
        UI.post(new Runnable() {
            @Override
            public void run() {
                WeakReference<VauPlayLeftDialAlertView> ref = sViewRef;
                VauPlayLeftDialAlertView v = ref != null ? ref.get() : null;
                if (v != null) v.invalidate();
            }
        });
    }

    private final float mDensity;
    private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path mPath = new Path();
    private final RectF mRect = new RectF();
    private final Typeface mBoldTf = Typeface.create("sans-serif", Typeface.BOLD);

    public VauPlayLeftDialAlertView(Context ctx) {
        super(ctx);
        mDensity = ctx != null ? ctx.getResources().getDisplayMetrics().density : 2f;
        setClickable(false);
        setFocusable(false);
        setWillNotDraw(false);
        mStroke.setStyle(Paint.Style.STROKE);
        mText.setTypeface(mBoldTf);
        mText.setTextAlign(Paint.Align.LEFT);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        sViewRef = new WeakReference<>(this);
        invalidate();
    }

    @Override
    protected void onDetachedFromWindow() {
        WeakReference<VauPlayLeftDialAlertView> ref = sViewRef;
        if (ref != null && ref.get() == this) sViewRef = null;
        super.onDetachedFromWindow();
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        AlertSnapshot snap = sActiveAlert;
        if (snap == null) return;
        long now = System.currentTimeMillis();
        if (now >= snap.expiresAt) {
            sActiveAlert = null;
            return;
        }

        int w = getWidth();
        int h = getHeight();
        float d = Math.min(w, h);
        if (d < 54f) return;

        float cx = w * 0.5f;
        float cy = h * 0.5f;
        float R = d * 0.485f;

        // Positioned bottom-center INSIDE the Left Speedometer Dial (just under "• Dừng · max 0")
        float pillCy = cy + R * 0.72f;
        float pillH = Math.max(d * 0.138f, 18f * mDensity * Math.min(1f, d / 240f));
        float rSafe = R * 0.90f;
        float dyFromCenter = Math.abs(pillCy - cy);
        float maxChord = (dyFromCenter < rSafe)
                ? 2.0f * (float) Math.sqrt(rSafe * rSafe - dyFromCenter * dyFromCenter) * 0.96f
                : d * 0.52f;
        float maxPillW = Math.max(d * 0.36f, Math.min(maxChord, d * 0.68f));

        String displayTxt = snap.label;
        if (snap.distanceM > 0 && snap.type != ALERT_OVERSPEED && !displayTxt.matches(".*\\d\\s*m\\b.*")) {
            displayTxt = displayTxt + " · " + snap.distanceM + "m";
        }

        float iconSize = pillH * 0.76f;
        float padL = pillH * 0.24f;
        float gap = pillH * 0.22f;
        float padR = pillH * 0.36f;

        float idealText = pillH * 0.44f;
        mText.setTextSize(idealText);
        float tw = mText.measureText(displayTxt);
        float availTextW = Math.max(20f, maxPillW - (padL + iconSize + gap + padR));
        if (tw > availTextW && tw > 1f) {
            mText.setTextSize(Math.max(8f, idealText * (availTextW / tw)));
            tw = mText.measureText(displayTxt);
        }

        float pillW = Math.min(maxPillW, padL + iconSize + gap + tw + padR);
        float left = cx - pillW * 0.5f;
        float top = pillCy - pillH * 0.5f;
        float cr = pillH * 0.5f;
        mRect.set(left, top, left + pillW, top + pillH);

        // Theme colors matching alert severity
        int bgTop, bgBot, borderCol, textCol;
        switch (snap.type) {
            case ALERT_OVERSPEED:
                bgTop = 0xEEB91C1C; bgBot = 0xEE5C0A0A; borderCol = 0xFFFCA5A5; textCol = 0xFFFFFFFF;
                break;
            case ALERT_ACCIDENT:
            case ALERT_RED_LIGHT:
                bgTop = 0xE67F1D1D; bgBot = 0xEC3B0C0C; borderCol = 0xFFF87171; textCol = 0xFFFFF1F2;
                break;
            case ALERT_JAM:
            case ALERT_LANE_CLOSED:
                bgTop = 0xE67C2D12; bgBot = 0xEC3B1508; borderCol = 0xFFFB923C; textCol = 0xFFFFF7ED;
                break;
            case ALERT_HAZARD:
                bgTop = 0xE678350F; bgBot = 0xEC361A06; borderCol = 0xFFFACC15; textCol = 0xFFFEFCE8;
                break;
            case ALERT_POLICE:
                bgTop = 0xE61E3A8A; bgBot = 0xEC0B1B4A; borderCol = 0xFF60A5FA; textCol = 0xFFEFF6FF;
                break;
            case ALERT_SPEED_CAM:
            case ALERT_AVG_ZONE:
            default:
                bgTop = 0xE60C4A6E; bgBot = 0xEC08243A; borderCol = 0xFF38BDF8; textCol = 0xFFF0F9FF;
                break;
        }

        // Subtle pulse on urgent alerts
        boolean pulseBright = snap.urgent && ((now / 420L) % 2L == 0L);

        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setShader(new LinearGradient(left, top, left, top + pillH, bgTop, bgBot, Shader.TileMode.CLAMP));
        c.drawRoundRect(mRect, cr, cr, mPaint);
        mPaint.setShader(null);

        mStroke.setStrokeWidth(Math.max(1.2f, pillH * (pulseBright ? 0.085f : 0.055f)));
        mStroke.setColor(pulseBright ? Color.WHITE : borderCol);
        c.drawRoundRect(mRect, cr, cr, mStroke);

        // Crisp vector alert icon inside left circle badge
        float icCx = left + padL + iconSize * 0.5f;
        drawAlertIcon(c, snap.type, icCx, pillCy, iconSize * 0.5f);

        // Fitted Vietnamese label + distance
        mText.setColor(textCol);
        Paint.FontMetrics fm = mText.getFontMetrics();
        float textX = left + padL + iconSize + gap;
        c.drawText(displayTxt, textX, pillCy - (fm.ascent + fm.descent) * 0.5f, mText);

        if (snap.urgent && isAttachedToWindow()) {
            postInvalidateDelayed(380L);
        }
    }

    private void drawAlertIcon(Canvas c, int type, float cx, float cy, float r) {
        mPaint.setStyle(Paint.Style.FILL);
        switch (type) {
            case ALERT_HAZARD: {
                // Yellow warning triangle with exclamation mark
                mPath.reset();
                mPath.moveTo(cx, cy - r * 0.92f);
                mPath.lineTo(cx + r * 0.92f, cy + r * 0.78f);
                mPath.lineTo(cx - r * 0.92f, cy + r * 0.78f);
                mPath.close();
                mPaint.setColor(0xFFFACC15);
                c.drawPath(mPath, mPaint);
                mStroke.setColor(0xFF1F2937);
                mStroke.setStrokeWidth(Math.max(1.2f, r * 0.14f));
                mStroke.setStrokeJoin(Paint.Join.ROUND);
                c.drawPath(mPath, mStroke);
                mPaint.setColor(0xFF111827);
                c.drawRoundRect(cx - r * 0.11f, cy - r * 0.25f, cx + r * 0.11f, cy + r * 0.30f, r * 0.08f, r * 0.08f, mPaint);
                c.drawCircle(cx, cy + r * 0.52f, r * 0.11f, mPaint);
                break;
            }
            case ALERT_LANE_CLOSED: {
                // White circle + orange/white traffic cone
                mPaint.setColor(Color.WHITE);
                c.drawCircle(cx, cy, r * 0.92f, mPaint);
                mPath.reset();
                mPath.moveTo(cx - r * 0.16f, cy - r * 0.62f);
                mPath.lineTo(cx + r * 0.16f, cy - r * 0.62f);
                mPath.lineTo(cx + r * 0.56f, cy + r * 0.52f);
                mPath.lineTo(cx - r * 0.56f, cy + r * 0.52f);
                mPath.close();
                mPaint.setColor(0xFFF97316);
                c.drawPath(mPath, mPaint);
                mPaint.setColor(Color.WHITE);
                c.drawRect(cx - r * 0.36f, cy - r * 0.08f, cx + r * 0.36f, cy + r * 0.16f, mPaint);
                mPaint.setColor(0xFFEA580C);
                c.drawRoundRect(cx - r * 0.68f, cy + r * 0.44f, cx + r * 0.68f, cy + r * 0.66f, r * 0.08f, r * 0.08f, mPaint);
                break;
            }
            case ALERT_JAM: {
                // Red stacked traffic cars badge
                mPaint.setColor(0xFFFECACA);
                c.drawCircle(cx, cy, r * 0.92f, mPaint);
                mPaint.setColor(0xFFDC2626);
                c.drawRoundRect(cx - r * 0.56f, cy - r * 0.48f, cx + r * 0.18f, cy + r * 0.02f, r * 0.16f, r * 0.16f, mPaint);
                c.drawRoundRect(cx - r * 0.22f, cy - r * 0.10f, cx + r * 0.56f, cy + r * 0.44f, r * 0.16f, r * 0.16f, mPaint);
                mPaint.setColor(Color.WHITE);
                c.drawCircle(cx - r * 0.04f, cy + r * 0.24f, r * 0.10f, mPaint);
                c.drawCircle(cx + r * 0.38f, cy + r * 0.24f, r * 0.10f, mPaint);
                break;
            }
            case ALERT_ACCIDENT: {
                // White circle + crash starburst + two angled car dots
                mPaint.setColor(0xFFFFFFFF);
                c.drawCircle(cx, cy, r * 0.92f, mPaint);
                mPaint.setColor(0xFFEF4444);
                drawStar(c, cx, cy - r * 0.12f, r * 0.46f, r * 0.20f);
                mPaint.setColor(0xFF16A34A);
                c.drawRoundRect(cx - r * 0.68f, cy + r * 0.12f, cx - r * 0.12f, cy + r * 0.54f, r * 0.12f, r * 0.12f, mPaint);
                mPaint.setColor(0xFF2563EB);
                c.drawRoundRect(cx + r * 0.12f, cy + r * 0.12f, cx + r * 0.68f, cy + r * 0.54f, r * 0.12f, r * 0.12f, mPaint);
                break;
            }
            case ALERT_RED_LIGHT: {
                // Traffic light housing
                mPaint.setColor(0xFF111827);
                c.drawRoundRect(cx - r * 0.48f, cy - r * 0.88f, cx + r * 0.48f, cy + r * 0.88f, r * 0.24f, r * 0.24f, mPaint);
                mPaint.setColor(0xFFEF4444);
                c.drawCircle(cx, cy - r * 0.46f, r * 0.21f, mPaint);
                mPaint.setColor(0xFFFACC15);
                c.drawCircle(cx, cy, r * 0.20f, mPaint);
                mPaint.setColor(0xFF22C55E);
                c.drawCircle(cx, cy + r * 0.46f, r * 0.20f, mPaint);
                break;
            }
            case ALERT_POLICE: {
                // Blue police shield badge
                mPath.reset();
                mPath.moveTo(cx, cy - r * 0.88f);
                mPath.lineTo(cx + r * 0.72f, cy - r * 0.52f);
                mPath.lineTo(cx + r * 0.62f, cy + r * 0.18f);
                mPath.quadTo(cx + r * 0.48f, cy + r * 0.68f, cx, cy + r * 0.90f);
                mPath.quadTo(cx - r * 0.48f, cy + r * 0.68f, cx - r * 0.62f, cy + r * 0.18f);
                mPath.lineTo(cx - r * 0.72f, cy - r * 0.52f);
                mPath.close();
                mPaint.setColor(0xFF38BDF8);
                c.drawPath(mPath, mPaint);
                mPaint.setColor(Color.WHITE);
                drawStar(c, cx, cy, r * 0.34f, r * 0.15f);
                break;
            }
            case ALERT_OVERSPEED: {
                // Bold red circle + white "!"
                mPaint.setColor(Color.WHITE);
                c.drawCircle(cx, cy, r * 0.90f, mPaint);
                mPaint.setColor(0xFFDC2626);
                c.drawRoundRect(cx - r * 0.16f, cy - r * 0.56f, cx + r * 0.16f, cy + r * 0.16f, r * 0.10f, r * 0.10f, mPaint);
                c.drawCircle(cx, cy + r * 0.46f, r * 0.16f, mPaint);
                break;
            }
            case ALERT_SPEED_CAM:
            case ALERT_AVG_ZONE:
            default: {
                // Waze Mod blue camera icon with white lens
                mPaint.setColor(0xFF38BDF8);
                c.drawRoundRect(cx - r * 0.78f, cy - r * 0.52f, cx + r * 0.52f, cy + r * 0.42f, r * 0.22f, r * 0.22f, mPaint);
                mPath.reset();
                mPath.moveTo(cx + r * 0.48f, cy - r * 0.18f);
                mPath.lineTo(cx + r * 0.88f, cy - r * 0.42f);
                mPath.lineTo(cx + r * 0.88f, cy + r * 0.32f);
                mPath.lineTo(cx + r * 0.48f, cy + r * 0.08f);
                mPath.close();
                c.drawPath(mPath, mPaint);
                mPaint.setColor(Color.WHITE);
                c.drawCircle(cx - r * 0.14f, cy - r * 0.05f, r * 0.28f, mPaint);
                mPaint.setColor(0xFF0C4A6E);
                c.drawCircle(cx - r * 0.14f, cy - r * 0.05f, r * 0.14f, mPaint);
                mStroke.setColor(0xFF7DD3FC);
                mStroke.setStrokeWidth(Math.max(1.2f, r * 0.14f));
                c.drawLine(cx - r * 0.14f, cy + r * 0.42f, cx - r * 0.14f, cy + r * 0.80f, mStroke);
                break;
            }
        }
    }

    private void drawStar(Canvas c, float cx, float cy, float outerR, float innerR) {
        mPath.reset();
        for (int i = 0; i < 10; i++) {
            double ang = Math.toRadians(i * 36.0 - 90.0);
            float rad = (i % 2 == 0) ? outerR : innerR;
            float x = cx + (float) Math.cos(ang) * rad;
            float y = cy + (float) Math.sin(ang) * rad;
            if (i == 0) mPath.moveTo(x, y);
            else mPath.lineTo(x, y);
        }
        mPath.close();
        c.drawPath(mPath, mPaint);
    }
}
