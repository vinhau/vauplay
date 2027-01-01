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
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;

import java.lang.reflect.Method;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;

/**
 * Floating frosted-glass 4-tab bottom navigation bar matching the luxury obsidian-blue showroom UI:
 *   [ Trang chủ ]  [ Giao diện ]  [ Màn hình xe ]  [ Cài đặt ]
 */
public final class VauPlayShowroomNavBar extends View {

    private static final String[] LABELS = {"Trang chủ", "Giao diện", "Màn hình xe", "Cài đặt"};
    private static final int TAB_COUNT = 4;

    private final float mDensity;
    private int mSelected = 0;
    private Function1<Object, Unit> mOnTab;
    private Object[] mTabEnumValues;

    private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mStrokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mTextPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path mPath = new Path();
    private final RectF mBarRect = new RectF();
    private final RectF mPillRect = new RectF();
    private final Typeface mMedTf = Typeface.create("sans-serif-medium", Typeface.NORMAL);
    private final Typeface mBoldTf = Typeface.create("sans-serif", Typeface.BOLD);

    private float mCachedW = -1f;
    private float mCachedH = -1f;
    private LinearGradient mBarBgGrad;
    private LinearGradient mBarBorderGrad;
    private LinearGradient mPillGrad;
    private LinearGradient mPillBorderGrad;

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            VauPlayShowroomNavBar v = new VauPlayShowroomNavBar(ctx);
            v.setLayoutParams(new ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    Math.round(80f * ctx.getResources().getDisplayMetrics().density)));
            return v;
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(final Object tabEnum, final Function1<Object, Unit> onTab) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View v) {
                if (v instanceof VauPlayShowroomNavBar) {
                    ((VauPlayShowroomNavBar) v).bind(tabEnum, onTab);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayShowroomNavBar(Context ctx) {
        super(ctx);
        mDensity = ctx != null ? ctx.getResources().getDisplayMetrics().density : 2.5f;
        setClickable(true);
        setBackgroundColor(0xFF060B14);
        loadTabEnumValues();
        mStrokePaint.setStyle(Paint.Style.STROKE);
        mTextPaint.setTextAlign(Paint.Align.CENTER);
    }

    private void loadTabEnumValues() {
        try {
            Class<?> cls = Class.forName("net.prototux.aare.ui.PhoneTab");
            Method m = cls.getMethod("values");
            mTabEnumValues = (Object[]) m.invoke(null);
        } catch (Throwable ignored) {
        }
    }

    public void bind(Object tabEnum, Function1<Object, Unit> onTab) {
        mOnTab = onTab;
        if (tabEnum instanceof Enum) {
            mSelected = Math.max(0, Math.min(TAB_COUNT - 1, ((Enum<?>) tabEnum).ordinal()));
        }
        invalidate();
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int h = Math.round(78f * mDensity);
        int w = MeasureSpec.getSize(widthMeasureSpec);
        setMeasuredDimension(w, h);
    }

    @Override
    public boolean onTouchEvent(MotionEvent ev) {
        if (ev.getActionMasked() == MotionEvent.ACTION_UP) {
            float barLeft = mBarRect.left;
            float barW = mBarRect.width();
            if (barW > 1f) {
                int idx = (int) (((ev.getX() - barLeft) / barW) * TAB_COUNT);
                idx = Math.max(0, Math.min(TAB_COUNT - 1, idx));
                if (mOnTab != null && mTabEnumValues != null && idx < mTabEnumValues.length) {
                    mSelected = idx;
                    invalidate();
                    try {
                        mOnTab.invoke(mTabEnumValues[idx]);
                    } catch (Throwable ignored) {
                    }
                }
            }
            return true;
        }
        if (ev.getActionMasked() == MotionEvent.ACTION_DOWN) {
            return true;
        }
        return super.onTouchEvent(ev);
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) return;

        float padH = 14f * mDensity;
        float padTop = 6f * mDensity;
        float padBot = 10f * mDensity;
        mBarRect.set(padH, padTop, w - padH, h - padBot);
        float barR = mBarRect.height() * 0.5f;

        if (mCachedW != w || mCachedH != h || mBarBgGrad == null) {
            mCachedW = w;
            mCachedH = h;
            mBarBgGrad = new LinearGradient(
                    0, mBarRect.top, 0, mBarRect.bottom,
                    0xE0132236, 0xEC091321, Shader.TileMode.CLAMP);
            mBarBorderGrad = new LinearGradient(
                    0, mBarRect.top, 0, mBarRect.bottom,
                    0x668BC8FF, 0x224A7CA8, Shader.TileMode.CLAMP);
            mPillGrad = new LinearGradient(
                    0, mBarRect.top + 4f * mDensity, 0, mBarRect.bottom - 4f * mDensity,
                    0x9930659A, 0x66122B4A, Shader.TileMode.CLAMP);
            mPillBorderGrad = new LinearGradient(
                    0, mBarRect.top + 4f * mDensity, 0, mBarRect.bottom - 4f * mDensity,
                    0x998FD3FF, 0x2A38BDF8, Shader.TileMode.CLAMP);
        }

        // Top subtle separator glow line blending into screen above
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setShader(new LinearGradient(0, 0, 0, padTop + 10f * mDensity, 0x00060B14, 0xFF060B14, Shader.TileMode.CLAMP));
        c.drawRect(0, 0, w, padTop + 10f * mDensity, mPaint);
        mPaint.setShader(null);

        // Floating glass bar background
        mPaint.setShader(mBarBgGrad);
        c.drawRoundRect(mBarRect, barR, barR, mPaint);
        mPaint.setShader(null);

        // Crisp top-lit cyan glass rim
        mStrokePaint.setStrokeWidth(Math.max(1f, 1.0f * mDensity));
        mStrokePaint.setShader(mBarBorderGrad);
        c.drawRoundRect(mBarRect, barR, barR, mStrokePaint);
        mStrokePaint.setShader(null);

        float slotW = mBarRect.width() / TAB_COUNT;

        // Active glowing frosted pill behind selected tab
        float pillInset = 4f * mDensity;
        float px0 = mBarRect.left + mSelected * slotW + pillInset;
        float px1 = mBarRect.left + (mSelected + 1) * slotW - pillInset;
        mPillRect.set(px0, mBarRect.top + pillInset, px1, mBarRect.bottom - pillInset);
        float pillR = mPillRect.height() * 0.5f;

        mPaint.setShader(mPillGrad);
        c.drawRoundRect(mPillRect, pillR, pillR, mPaint);
        mPaint.setShader(null);

        mStrokePaint.setStrokeWidth(Math.max(1f, 0.95f * mDensity));
        mStrokePaint.setShader(mPillBorderGrad);
        c.drawRoundRect(mPillRect, pillR, pillR, mStrokePaint);
        mStrokePaint.setShader(null);

        // Tabs: icon + crisp label
        float iconCy = mBarRect.top + mBarRect.height() * 0.37f;
        float iconR = 10.2f * mDensity;
        float labelY = mBarRect.top + mBarRect.height() * 0.77f;
        mTextPaint.setTextSize(10.8f * mDensity);

        for (int i = 0; i < TAB_COUNT; i++) {
            float cx = mBarRect.left + (i + 0.5f) * slotW;
            boolean active = (i == mSelected);
            int iconColor = active ? 0xFF4CC3FF : 0xFF8EA3BC;
            int textColor = active ? 0xFF4CC3FF : 0xFF9AB0C8;

            drawTabIcon(c, i, cx, iconCy, iconR, iconColor, active);
            mTextPaint.setTypeface(active ? mBoldTf : mMedTf);
            mTextPaint.setColor(textColor);
            c.drawText(LABELS[i], cx, labelY, mTextPaint);
        }
    }

    private void drawTabIcon(Canvas c, int idx, float cx, float cy, float r, int color, boolean active) {
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(color);
        mStrokePaint.setStyle(Paint.Style.STROKE);
        mStrokePaint.setColor(color);
        mStrokePaint.setStrokeCap(Paint.Cap.ROUND);
        mStrokePaint.setStrokeJoin(Paint.Join.ROUND);
        mStrokePaint.setStrokeWidth(Math.max(1.5f, 1.75f * mDensity));

        if (idx == 0) {
            // Home house
            mPath.reset();
            mPath.moveTo(cx, cy - r * 0.88f);
            mPath.lineTo(cx + r * 0.92f, cy - r * 0.06f);
            mPath.lineTo(cx + r * 0.66f, cy - r * 0.06f);
            mPath.lineTo(cx + r * 0.66f, cy + r * 0.82f);
            mPath.lineTo(cx + r * 0.22f, cy + r * 0.82f);
            mPath.lineTo(cx + r * 0.22f, cy + r * 0.28f);
            mPath.lineTo(cx - r * 0.22f, cy + r * 0.28f);
            mPath.lineTo(cx - r * 0.22f, cy + r * 0.82f);
            mPath.lineTo(cx - r * 0.66f, cy + r * 0.82f);
            mPath.lineTo(cx - r * 0.66f, cy - r * 0.06f);
            mPath.lineTo(cx - r * 0.92f, cy - r * 0.06f);
            mPath.close();
            if (active) {
                c.drawPath(mPath, mPaint);
            } else {
                c.drawPath(mPath, mStrokePaint);
            }
        } else if (idx == 1) {
            // Palette (Giao diện)
            c.drawCircle(cx, cy, r * 0.84f, active ? mPaint : mStrokePaint);
            int dotCol = active ? 0xFF0E223A : color;
            mPaint.setColor(dotCol);
            c.drawCircle(cx - r * 0.34f, cy - r * 0.14f, r * 0.16f, mPaint);
            c.drawCircle(cx - r * 0.02f, cy - r * 0.40f, r * 0.16f, mPaint);
            c.drawCircle(cx + r * 0.34f, cy - r * 0.16f, r * 0.16f, mPaint);
            c.drawCircle(cx + r * 0.22f, cy + r * 0.30f, r * 0.22f, mPaint);
            mPaint.setColor(color);
        } else if (idx == 2) {
            // Car front (Màn hình xe)
            RectF body = new RectF(cx - r * 0.82f, cy - r * 0.16f, cx + r * 0.82f, cy + r * 0.56f);
            if (active) {
                c.drawRoundRect(body, r * 0.25f, r * 0.25f, mPaint);
            } else {
                c.drawRoundRect(body, r * 0.25f, r * 0.25f, mStrokePaint);
            }
            mPath.reset();
            mPath.moveTo(cx - r * 0.62f, cy - r * 0.14f);
            mPath.lineTo(cx - r * 0.40f, cy - r * 0.68f);
            mPath.lineTo(cx + r * 0.40f, cy - r * 0.68f);
            mPath.lineTo(cx + r * 0.62f, cy - r * 0.14f);
            c.drawPath(mPath, mStrokePaint);
            // Headlights
            mPaint.setColor(active ? 0xFF0E223A : color);
            c.drawCircle(cx - r * 0.46f, cy + r * 0.20f, r * 0.15f, mPaint);
            c.drawCircle(cx + r * 0.46f, cy + r * 0.20f, r * 0.15f, mPaint);
            mPaint.setColor(color);
            // Wheels
            c.drawRoundRect(new RectF(cx - r * 0.70f, cy + r * 0.54f, cx - r * 0.40f, cy + r * 0.84f), r * 0.10f, r * 0.10f, mPaint);
            c.drawRoundRect(new RectF(cx + r * 0.40f, cy + r * 0.54f, cx + r * 0.70f, cy + r * 0.84f), r * 0.10f, r * 0.10f, mPaint);
        } else {
            // Gear (Cài đặt)
            Paint gp = active ? mPaint : mStrokePaint;
            c.drawCircle(cx, cy, r * 0.62f, gp);
            for (int k = 0; k < 8; k++) {
                double rad = Math.toRadians(k * 45.0);
                float x1 = cx + (float) Math.cos(rad) * r * 0.58f;
                float y1 = cy + (float) Math.sin(rad) * r * 0.58f;
                float x2 = cx + (float) Math.cos(rad) * r * 0.92f;
                float y2 = cy + (float) Math.sin(rad) * r * 0.92f;
                mStrokePaint.setStrokeWidth(Math.max(2.2f, 3.0f * mDensity));
                c.drawLine(x1, y1, x2, y2, mStrokePaint);
            }
            mPaint.setColor(active ? 0xFF0E223A : 0xFF0B1626);
            c.drawCircle(cx, cy, r * 0.28f, mPaint);
            mPaint.setColor(color);
        }
    }
}
