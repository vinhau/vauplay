package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.view.View;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;

/**
 * Compact Speed Limit Sign embedded INSIDE the km/h dial of DashMapDualDial
 * (replacing the P, R, N, D, S gear strip).
 * Automatically refreshes from VauPlayWazeSpeedBridge live speed & limit.
 */
public final class VauPlayDualDialSpeedBadgeView extends View {
    private int mDialSpeed;
    private float mLastScale = 1.0f;
    private static volatile float sDialScale = 1.0f;
    private static volatile java.lang.ref.WeakReference<VauPlayDualDialSpeedBadgeView> sActiveRef = null;

    public static void setDialScale(float scale) {
        if (scale < 0.45f) scale = 0.45f;
        if (scale > 1.2f) scale = 1.2f;
        boolean changed = Math.abs(sDialScale - scale) > 0.004f;
        sDialScale = scale;
        if (changed) {
            java.lang.ref.WeakReference<VauPlayDualDialSpeedBadgeView> ref = sActiveRef;
            VauPlayDualDialSpeedBadgeView v = ref != null ? ref.get() : null;
            if (v != null) {
                v.requestLayout();
                v.invalidate();
            }
        }
    }

    public static float getDialScale() {
        return sDialScale;
    }
    private final int mDp;
    private final Paint mFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mShader = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF mRect = new RectF();
    private final Typeface mCondensedBold = Typeface.create("sans-serif-condensed", Typeface.BOLD);

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayDualDialSpeedBadgeView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(final int dialSpeed) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlayDualDialSpeedBadgeView) {
                    ((VauPlayDualDialSpeedBadgeView) view).updateSpeed(dialSpeed);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayDualDialSpeedBadgeView(Context context) {
        super(context);
        mDp = Math.max(1, Math.round(context.getResources().getDisplayMetrics().density));
        setClickable(false);
        setFocusable(false);
        mStroke.setStyle(Paint.Style.STROKE);
        mText.setTextAlign(Paint.Align.CENTER);
    }

    public void updateSpeed(int speed) {
        sActiveRef = new java.lang.ref.WeakReference<>(this);
        boolean scaleChanged = Math.abs(mLastScale - sDialScale) > 0.004f;
        if (scaleChanged) {
            mLastScale = sDialScale;
            requestLayout();
            invalidate();
        } else if (mDialSpeed != speed) {
            mDialSpeed = speed;
            invalidate();
            return;
        }
        mDialSpeed = speed;
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        sActiveRef = new java.lang.ref.WeakReference<>(this);
        postInvalidateDelayed(500);
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        float sc = sDialScale;
        int w = Math.max(1, Math.round(108 * mDp * sc));
        int h = Math.max(1, Math.round(40 * mDp * sc));
        setMeasuredDimension(resolveSize(w, widthMeasureSpec), resolveSize(h, heightMeasureSpec));
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float w = getWidth();
        float h = getHeight();
        if (w <= 2f || h <= 2f) return;

        Integer limit = null;
        Integer bridgeSpd = null;
        boolean over = false;
        try {
            limit = VauPlayWazeSpeedBridge.getLastLimitKmh();
            bridgeSpd = VauPlayWazeSpeedBridge.getLastSpeedKmh();
            over = VauPlayWazeSpeedBridge.isLastOverspeed();
        } catch (Throwable ignored) {
        }
        int curSpd = bridgeSpd != null ? bridgeSpd : mDialSpeed;
        if (limit != null && curSpd > limit) {
            over = true;
        }

        // Sleek obsidian pill container
        float pad = h * 0.05f;
        mRect.set(pad, pad, w - pad, h - pad);
        float cr = mRect.height() * 0.5f;
        mShader.setShader(new LinearGradient(
                mRect.left, mRect.top, mRect.left, mRect.bottom,
                over ? 0xE6591318 : 0xD8151E2E,
                over ? 0xE62E090C : 0xD80B101A,
                Shader.TileMode.CLAMP));
        c.drawRoundRect(mRect, cr, cr, mShader);
        mShader.setShader(null);

        mStroke.setStrokeWidth(Math.max(1f, h * 0.045f));
        mStroke.setColor(over ? 0xFFFF453A : (limit != null ? 0x99F2B32B : 0x55475563));
        c.drawRoundRect(mRect, cr, cr, mStroke);

        // Large red EU/VN circular speed limit sign on left side of pill
        float r = h * 0.41f;
        float cxSign = mRect.left + r + h * 0.11f;
        float cy = h * 0.5f;

        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(over ? 0xFFFFECEA : Color.WHITE);
        c.drawCircle(cxSign, cy, r, mFill);

        float rw = Math.max(2.5f, r * 0.23f);
        mStroke.setStrokeWidth(rw);
        mStroke.setColor(limit != null ? (over ? 0xFFFF1F1A : 0xFFE11D23) : 0xFF94A3B8);
        c.drawCircle(cxSign, cy, r - rw * 0.62f, mStroke);

        String limStr = limit != null ? String.valueOf(limit) : "--";
        mText.setTypeface(mCondensedBold);
        mText.setColor(0xFF0F172A);
        mText.setTextSize(limStr.length() >= 3 ? r * 0.78f : r * 1.02f);
        Paint.FontMetrics fm = mText.getFontMetrics();
        c.drawText(limStr, cxSign, cy - (fm.ascent + fm.descent) * 0.5f, mText);

        // Bold status label on right side of pill
        float cxTxt = (cxSign + r + mRect.right) * 0.5f;
        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(over ? 0xFFFF8A80 : (limit != null ? 0xFFFBBF24 : 0xFF94A3B8));
        mText.setTextSize(h * 0.34f);
        Paint.FontMetrics fm2 = mText.getFontMetrics();
        String label = over ? "QUÁ!" : "TỐI ĐA";
        c.drawText(label, cxTxt, cy - (fm2.ascent + fm2.descent) * 0.5f, mText);

        if (isAttachedToWindow()) {
            postInvalidateDelayed(500);
        }
    }
}
