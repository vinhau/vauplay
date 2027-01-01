package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.SweepGradient;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.car.VietmapSpeed;

/**
 * Luxury Canvas renderer for all 8 speed & speed-limit overlay styles:
 * classic, sign, gauge, minimal, digital, panel, strip, column.
 * Designed for crisp high-contrast legibility on car displays and 4x2 settings previews.
 */
public final class VauPlaySpeedBubbleView extends View {
    public static final String[] STYLE_KEYS = {
            "classic", "sign", "gauge", "minimal", "digital", "panel", "strip", "column"
    };
    public static final String[] STYLE_LABELS_VI = {
            "Cổ điển", "Biển báo", "Đồng hồ", "Tối giản", "Số điện tử", "Bảng đầy đủ", "Thanh ngang", "Cột dọc"
    };

    private Integer mSpeed;
    private Integer mLimit;
    private boolean mOver;
    private String mStyle = "sign";
    private float mUnitDp = 80f;
    private boolean mPreviewMode;
    private String mPreviewStreet;

    private final Paint mFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mShaderFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mArcBg = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mArcFg = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF mRect = new RectF();
    private final RectF mRect2 = new RectF();
    private final Typeface mCondensedBold = Typeface.create("sans-serif-condensed", Typeface.BOLD);

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlaySpeedBubbleView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(
            final VietmapSpeed.Reading reading,
            final String style,
            final float unitDp
    ) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlaySpeedBubbleView) {
                    VauPlaySpeedBubbleView v = (VauPlaySpeedBubbleView) view;
                    Integer spd = reading != null ? reading.getSpeed() : null;
                    Integer lim = reading != null ? reading.getLimit() : null;
                    boolean over = reading != null && reading.getOver();
                    v.applyData(spd, lim, over, style, unitDp);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlaySpeedBubbleView(Context context) {
        super(context);
        setClickable(false);
        setFocusable(false);
        mStroke.setStyle(Paint.Style.STROKE);
        mArcBg.setStyle(Paint.Style.STROKE);
        mArcBg.setStrokeCap(Paint.Cap.ROUND);
        mArcFg.setStyle(Paint.Style.STROKE);
        mArcFg.setStrokeCap(Paint.Cap.ROUND);
        mText.setTextAlign(Paint.Align.CENTER);
    }

    public void setPreview(String style, float unitDp, int speed, int limit, boolean over, String street) {
        mPreviewMode = true;
        mPreviewStreet = street;
        applyData(speed, limit, over, style, unitDp);
    }

    public void applyData(Integer speed, Integer limit, boolean over, String style, float unitDp) {
        String normStyle = normalizeStyle(style);
        boolean needLayout = !normStyle.equals(mStyle) || Math.abs(mUnitDp - unitDp) > 0.5f;
        mSpeed = speed;
        mLimit = limit;
        mOver = over;
        mStyle = normStyle;
        mUnitDp = unitDp > 10f ? unitDp : 80f;
        if (needLayout) {
            requestLayout();
        }
        invalidate();
    }

    public static String normalizeStyle(String s) {
        if (s == null) return "sign";
        String low = s.trim().toLowerCase();
        for (String k : STYLE_KEYS) {
            if (k.equals(low)) return k;
        }
        return "sign";
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        return false;
    }

    private float dp(float v) {
        return v * getResources().getDisplayMetrics().density;
    }

    private float scale() {
        return Math.max(0.30f, Math.min(1.55f, mUnitDp / 80f));
    }

    private static boolean isMapHudActive() {
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt == null) return false;
            Object ui = rt.getClass().getMethod("getUi").invoke(rt);
            if (ui == null) return false;
            Object ds = ui.getClass().getMethod("getDashboardStyle").invoke(ui);
            return ds != null && "MAP_HUD".equals(ds.toString());
        } catch (Throwable ignored) {
            return false;
        }
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        if (!mPreviewMode && isMapHudActive()) {
            setMeasuredDimension(0, 0);
            return;
        }
        float sc = scale();
        float wDp;
        float hDp;
        switch (mStyle) {
            case "classic":
                wDp = 132f * sc;
                hDp = 66f * sc;
                break;
            case "gauge":
                wDp = 86f * sc;
                hDp = 86f * sc;
                break;
            case "minimal":
                wDp = 104f * sc;
                hDp = 46f * sc;
                break;
            case "digital":
                wDp = 120f * sc;
                hDp = 58f * sc;
                break;
            case "panel":
                wDp = 184f * sc;
                hDp = 100f * sc;
                break;
            case "strip":
                wDp = 220f * sc;
                hDp = 46f * sc;
                break;
            case "column":
                wDp = 66f * sc;
                hDp = 148f * sc;
                break;
            case "sign":
            default:
                wDp = 108f * sc;
                hDp = 82f * sc;
                break;
        }
        int w = Math.max(1, Math.round(dp(wDp)));
        int h = Math.max(1, Math.round(dp(hDp)));
        setMeasuredDimension(resolveSize(w, widthMeasureSpec), resolveSize(h, heightMeasureSpec));
    }

    private String speedStr() {
        return mSpeed != null ? String.valueOf(mSpeed) : "--";
    }

    private String limitStr() {
        return mLimit != null ? String.valueOf(mLimit) : "--";
    }

    private String streetBanner() {
        if (mPreviewMode) {
            return mPreviewStreet != null ? mPreviewStreet : "350 m  Rẽ phải Võ Văn";
        }
        try {
            String st = VauPlayWazeSpeedBridge.getLastStreet();
            if (st != null && !st.trim().isEmpty()) {
                return st.trim();
            }
        } catch (Throwable ignored) {
        }
        if (mLimit != null) {
            return "Giới hạn " + mLimit + " km/h";
        }
        return "Đang theo dõi tuyến đường";
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        if (!mPreviewMode && isMapHudActive()) return;
        float w = getWidth();
        float h = getHeight();
        if (w <= 2f || h <= 2f) return;

        switch (mStyle) {
            case "classic":
                drawClassic(c, w, h);
                break;
            case "gauge":
                drawGauge(c, w, h);
                break;
            case "minimal":
                drawMinimal(c, w, h);
                break;
            case "digital":
                drawDigital(c, w, h);
                break;
            case "panel":
                drawPanel(c, w, h);
                break;
            case "strip":
                drawStrip(c, w, h);
                break;
            case "column":
                drawColumn(c, w, h);
                break;
            case "sign":
            default:
                drawSign(c, w, h);
                break;
        }
    }

    private void drawGlassPanel(Canvas c, RectF r, float cr, int topCol, int botCol, int borderCol, float borderW) {
        // Soft drop shadow
        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x4D000000);
        mRect2.set(r.left, r.top + Math.max(1f, r.height() * 0.03f), r.right, r.bottom + Math.max(1f, r.height() * 0.045f));
        c.drawRoundRect(mRect2, cr, cr, mFill);

        mShaderFill.setShader(new LinearGradient(
                r.left, r.top, r.left, r.bottom, topCol, botCol, Shader.TileMode.CLAMP));
        c.drawRoundRect(r, cr, cr, mShaderFill);
        mShaderFill.setShader(null);

        // Top subtle specular rim
        mStroke.setStrokeWidth(Math.max(1f, borderW * 0.65f));
        mStroke.setColor(0x28FFFFFF);
        float inset = Math.max(1f, borderW * 0.7f);
        mRect2.set(r.left + inset, r.top + inset, r.right - inset, r.bottom - inset);
        c.drawRoundRect(mRect2, Math.max(2f, cr - inset), Math.max(2f, cr - inset), mStroke);

        // Main outer bezel border
        mStroke.setStrokeWidth(borderW);
        mStroke.setColor(borderCol);
        c.drawRoundRect(r, cr, cr, mStroke);
    }

    private void drawLimitSign(Canvas c, float cx, float cy, float r, boolean emphasizeOver) {
        // Soft drop halo
        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x55000000);
        c.drawCircle(cx, cy + Math.max(1f, r * 0.08f), r * 1.03f, mFill);

        // Crisp metallic white outer collar
        mFill.setColor(emphasizeOver ? 0xFFFFECEA : 0xFFFCFCFD);
        c.drawCircle(cx, cy, r, mFill);

        // Bold high-visibility red ring
        float ringW = Math.max(2f, r * 0.21f);
        mStroke.setColor(emphasizeOver ? 0xFFFF1F1A : 0xFFE11D23);
        mStroke.setStrokeWidth(ringW);
        c.drawCircle(cx, cy, r - ringW * 0.64f, mStroke);

        // Subtle inner rim
        mStroke.setStrokeWidth(Math.max(0.8f, r * 0.03f));
        mStroke.setColor(0x22000000);
        c.drawCircle(cx, cy, r - ringW * 1.15f, mStroke);

        mText.setTypeface(mCondensedBold);
        mText.setColor(0xFF0D1117);
        String ls = limitStr();
        mText.setTextSize(ls.length() >= 3 ? r * 0.72f : r * 0.94f);
        drawCenteredText(c, ls, cx, cy);
    }

    private void drawCenteredText(Canvas c, String s, float cx, float cy) {
        Paint.FontMetrics fm = mText.getFontMetrics();
        float baseline = cy - (fm.ascent + fm.descent) * 0.5f;
        c.drawText(s, cx, baseline, mText);
    }

    /**
     * 1. Cổ điển: obsidian glass pill with luminous speed dial + metallic EU speed limit sign.
     */
    private void drawClassic(Canvas c, float w, float h) {
        float pad = h * 0.06f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, mRect.height() * 0.5f,
                mOver ? 0xF2491216 : 0xF2151D2B,
                mOver ? 0xF228090C : 0xF20B1018,
                mOver ? 0xFFFF453A : 0x8838BDF8,
                Math.max(1.5f, h * 0.03f)
        );

        float rSpd = h * 0.37f;
        float cxSpd = mRect.left + h * 0.45f;
        float cy = h * 0.5f;

        mShaderFill.setShader(new LinearGradient(
                cxSpd, cy - rSpd, cxSpd, cy + rSpd,
                mOver ? 0x55FF3B30 : 0x440EA5E9,
                mOver ? 0x22991B1B : 0x181E3A8A,
                Shader.TileMode.CLAMP));
        c.drawCircle(cxSpd, cy, rSpd, mShaderFill);
        mShaderFill.setShader(null);

        mStroke.setStrokeWidth(Math.max(2f, h * 0.052f));
        mStroke.setColor(mOver ? 0xFFFF3B30 : 0xFF38BDF8);
        c.drawCircle(cxSpd, cy, rSpd, mStroke);

        mText.setTypeface(mCondensedBold);
        mText.setColor(Color.WHITE);
        mText.setTextSize(h * 0.35f);
        drawCenteredText(c, speedStr(), cxSpd, cy - h * 0.06f);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFFB4AB : 0xFF93C5FD);
        mText.setTextSize(h * 0.14f);
        drawCenteredText(c, "KM/H", cxSpd, cy + h * 0.21f);

        float rLim = h * 0.35f;
        float cxLim = mRect.right - h * 0.43f;
        drawLimitSign(c, cxLim, cy, rLim, mOver);
    }

    /**
     * 2. Biển báo: Premium white road-sign monolith [ 57 / TỐC ĐỘ ] + raised red-ring (60).
     */
    private void drawSign(Canvas c, float w, float h) {
        float boxW = w * 0.58f;
        float boxH = h * 0.88f;
        float bx = w * 0.05f;
        float by = (h - boxH) * 0.5f;
        float cr = Math.max(4f, boxW * 0.17f);

        mRect.set(bx, by, bx + boxW, by + boxH);
        // Drop shadow behind sign
        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x55000000);
        mRect2.set(mRect.left, mRect.top + h * 0.03f, mRect.right, mRect.bottom + h * 0.04f);
        c.drawRoundRect(mRect2, cr, cr, mFill);

        // White porcelain gradient sign face
        mShaderFill.setShader(new LinearGradient(
                mRect.left, mRect.top, mRect.left, mRect.bottom,
                mOver ? 0xFFFFECEB : 0xFFFFFFFF,
                mOver ? 0xFFFFD5D2 : 0xFFE8EEF6,
                Shader.TileMode.CLAMP));
        c.drawRoundRect(mRect, cr, cr, mShaderFill);
        mShaderFill.setShader(null);

        mStroke.setStrokeWidth(Math.max(2f, h * 0.036f));
        mStroke.setColor(mOver ? 0xFFFF2D20 : 0xFF1E293B);
        c.drawRoundRect(mRect, cr, cr, mStroke);

        // Crisp inner hairline plate border
        float inset = Math.max(2f, h * 0.048f);
        mRect2.set(mRect.left + inset, mRect.top + inset, mRect.right - inset, mRect.bottom - inset);
        mStroke.setStrokeWidth(Math.max(1f, h * 0.014f));
        mStroke.setColor(mOver ? 0x77DC2626 : 0x33334155);
        c.drawRoundRect(mRect2, Math.max(2f, cr - inset * 0.5f), Math.max(2f, cr - inset * 0.5f), mStroke);

        float cxBox = mRect.centerX() - boxW * 0.06f;
        mText.setTypeface(mCondensedBold);
        mText.setColor(mOver ? 0xFFB91C1C : 0xFF0F172A);
        mText.setTextSize(boxH * 0.44f);
        drawCenteredText(c, speedStr(), cxBox, mRect.top + boxH * 0.37f);

        // Subtle pill footer for TỐC ĐỘ
        mFill.setColor(mOver ? 0x22DC2626 : 0x140F172A);
        float tagW = boxW * 0.68f;
        float tagH = boxH * 0.21f;
        mRect2.set(cxBox - tagW * 0.5f, mRect.top + boxH * 0.66f, cxBox + tagW * 0.5f, mRect.top + boxH * 0.66f + tagH);
        c.drawRoundRect(mRect2, tagH * 0.45f, tagH * 0.45f, mFill);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFDC2626 : 0xFF334155);
        mText.setTextSize(boxH * 0.135f);
        drawCenteredText(c, "TỐC ĐỘ", cxBox, mRect2.centerY());

        // Raised overlapping speed limit circle
        float rLim = h * 0.315f;
        float cxLim = mRect.right + rLim * 0.35f;
        float cyLim = h * 0.54f;
        drawLimitSign(c, cxLim, cyLim, rLim, mOver);
    }

    /**
     * 3. Đồng hồ: Precision instrument gauge with active luminous arc + gold GH limit pill.
     */
    private void drawGauge(Canvas c, float w, float h) {
        float s = Math.min(w, h);
        float cx = w * 0.5f;
        float cy = h * 0.5f;
        float r = s * 0.45f;

        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x4D000000);
        c.drawCircle(cx, cy + s * 0.025f, r, mFill);

        mShaderFill.setShader(new LinearGradient(
                cx, cy - r, cx, cy + r,
                mOver ? 0xF2471216 : 0xF217202F,
                mOver ? 0xF226090B : 0xF20A0F18,
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, r, mShaderFill);
        mShaderFill.setShader(null);

        mStroke.setStrokeWidth(Math.max(1.5f, s * 0.026f));
        mStroke.setColor(mOver ? 0xCCFF453A : 0x7764748B);
        c.drawCircle(cx, cy, r, mStroke);

        float arcR = r * 0.78f;
        mRect.set(cx - arcR, cy - arcR, cx + arcR, cy + arcR);
        float sw = Math.max(3f, s * 0.075f);
        mArcBg.setStrokeWidth(sw);
        mArcBg.setColor(0xFF232C3B);
        c.drawArc(mRect, 135f, 270f, false, mArcBg);

        float ratio;
        if (mSpeed != null && mLimit != null && mLimit > 0) {
            ratio = Math.max(0.05f, Math.min(1f, mSpeed / (float) mLimit));
        } else if (mSpeed != null) {
            ratio = Math.max(0.05f, Math.min(1f, mSpeed / 120f));
        } else {
            ratio = 0.0f;
        }
        if (ratio > 0f) {
            mArcFg.setStrokeWidth(sw);
            if (mOver) {
                mArcFg.setColor(0xFFFF3B30);
            } else {
                mArcFg.setShader(new SweepGradient(cx, cy,
                        new int[]{0xFF38BDF8, 0xFF22D3EE, 0xFFF2B32B, 0xFF38BDF8}, null));
            }
            c.drawArc(mRect, 135f, 270f * ratio, false, mArcFg);
            mArcFg.setShader(null);

            double angRad = Math.toRadians(135f + 270f * ratio);
            float dotX = (float) (cx + arcR * Math.cos(angRad));
            float dotY = (float) (cy + arcR * Math.sin(angRad));
            mFill.setColor(Color.WHITE);
            c.drawCircle(dotX, dotY, sw * 0.56f, mFill);
        }

        mText.setTypeface(mCondensedBold);
        mText.setColor(mOver ? 0xFFFFB4AB : Color.WHITE);
        mText.setTextSize(s * 0.30f);
        drawCenteredText(c, speedStr(), cx, cy - s * 0.05f);

        // Sleek GH pill inside lower dial
        mFill.setColor(mOver ? 0x44FF3B30 : 0x33F2B32B);
        float pw = s * 0.44f;
        float ph = s * 0.17f;
        mRect2.set(cx - pw * 0.5f, cy + s * 0.13f, cx + pw * 0.5f, cy + s * 0.13f + ph);
        c.drawRoundRect(mRect2, ph * 0.5f, ph * 0.5f, mFill);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFF8A80 : 0xFFFBBF24);
        mText.setTextSize(s * 0.12f);
        drawCenteredText(c, "GH " + limitStr(), cx, mRect2.centerY());
    }

    /**
     * 4. Tối giản: Smoked glass pill with crisp divider and luminous speed/limit readouts.
     */
    private void drawMinimal(Canvas c, float w, float h) {
        float pad = h * 0.06f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, mRect.height() * 0.5f,
                mOver ? 0xF04A1419 : 0xEB141C2A,
                mOver ? 0xF02B090C : 0xEB0A0F18,
                mOver ? 0xFFFF453A : 0xFF38BDF8,
                Math.max(1.8f, h * 0.052f)
        );

        float cy = h * 0.5f;
        mText.setTypeface(mCondensedBold);
        mText.setColor(Color.WHITE);
        mText.setTextSize(h * 0.48f);
        drawCenteredText(c, speedStr(), w * 0.32f, cy);

        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x38FFFFFF);
        c.drawRect(w * 0.53f, h * 0.25f, w * 0.545f, h * 0.75f, mFill);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFF8A80 : 0xFFFBBF24);
        mText.setTextSize(h * 0.33f);
        drawCenteredText(c, limitStr(), w * 0.74f, cy);
    }

    /**
     * 5. Số điện tử: High-contrast OLED HUD bezel with radiant teal digits & gold MAX pill.
     */
    private void drawDigital(Canvas c, float w, float h) {
        float pad = h * 0.06f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, Math.max(6f, h * 0.18f),
                mOver ? 0xF53B0C10 : 0xF50B121D,
                mOver ? 0xF5210608 : 0xF505080F,
                mOver ? 0xFFFF453A : 0xCCF2B32B,
                Math.max(1.8f, h * 0.042f)
        );

        mText.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        mText.setColor(mOver ? 0xFFFF5252 : 0xFF22F3C8);
        mText.setTextSize(h * 0.50f);
        drawCenteredText(c, speedStr(), w * 0.32f, h * 0.50f);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(0xFF94A3B8);
        mText.setTextSize(h * 0.15f);
        drawCenteredText(c, "KM/H", w * 0.72f, h * 0.31f);

        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(mOver ? 0x44FF3B30 : 0x2AF2B32B);
        mRect2.set(w * 0.52f, h * 0.52f, w * 0.91f, h * 0.80f);
        c.drawRoundRect(mRect2, mRect2.height() * 0.4f, mRect2.height() * 0.4f, mFill);

        mText.setColor(mOver ? 0xFFFF8A80 : 0xFFFBBF24);
        mText.setTextSize(h * 0.165f);
        drawCenteredText(c, "MAX " + limitStr(), mRect2.centerX(), mRect2.centerY());
    }

    /**
     * 6. Bảng đầy đủ: Executive cockpit card with dual gauges + frosted green navigation banner.
     */
    private void drawPanel(Canvas c, float w, float h) {
        float pad = h * 0.04f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, Math.max(8f, h * 0.16f),
                mOver ? 0xF2471217 : 0xF2182130,
                mOver ? 0xF226090C : 0xF20D131D,
                mOver ? 0xFFFF453A : 0xCCF2B32B,
                Math.max(1.8f, h * 0.026f)
        );

        float topCy = h * 0.34f;
        float rSpd = h * 0.215f;
        float cxSpd = w * 0.21f;
        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(mOver ? 0x55FF3B30 : 0x330EA5E9);
        c.drawCircle(cxSpd, topCy, rSpd, mFill);
        mStroke.setStrokeWidth(Math.max(2f, h * 0.036f));
        mStroke.setColor(mOver ? 0xFFFF3B30 : 0xFF38BDF8);
        c.drawCircle(cxSpd, topCy, rSpd, mStroke);

        mText.setTypeface(mCondensedBold);
        mText.setColor(Color.WHITE);
        mText.setTextSize(h * 0.21f);
        drawCenteredText(c, speedStr(), cxSpd, topCy);

        float rLim = h * 0.195f;
        float cxLim = w * 0.50f;
        drawLimitSign(c, cxLim, topCy, rLim, mOver);

        mFill.setColor(mOver ? 0x44FF3B30 : 0x22FFFFFF);
        mRect2.set(w * 0.66f, topCy - h * 0.11f, w * 0.92f, topCy + h * 0.11f);
        c.drawRoundRect(mRect2, mRect2.height() * 0.5f, mRect2.height() * 0.5f, mFill);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFFB4AB : 0xFFCBD5E1);
        mText.setTextSize(h * 0.125f);
        drawCenteredText(c, mOver ? "QUÁ TỐC" : "km/h", mRect2.centerX(), mRect2.centerY());

        float bPad = w * 0.055f;
        mRect2.set(bPad, h * 0.62f, w - bPad, h - pad - h * 0.055f);
        float bCr = Math.max(5f, mRect2.height() * 0.28f);
        mFill.setColor(mOver ? 0xFF47181D : 0xFF122C24);
        c.drawRoundRect(mRect2, bCr, bCr, mFill);
        mStroke.setStrokeWidth(Math.max(1f, h * 0.015f));
        mStroke.setColor(mOver ? 0xAAFF453A : 0x8834D399);
        c.drawRoundRect(mRect2, bCr, bCr, mStroke);

        String banner = streetBanner();
        if (banner.length() > 26) {
            banner = banner.substring(0, 25) + "…";
        }
        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFFD6D6 : 0xFFDCFCE7);
        mText.setTextSize(h * 0.135f);
        drawCenteredText(c, "↱ " + banner, mRect2.centerX(), mRect2.centerY());
    }

    /**
     * 7. Thanh ngang: Floating horizontal cockpit strip [ 57 km/h | (60) | ↱ ... ].
     */
    private void drawStrip(Canvas c, float w, float h) {
        float pad = h * 0.06f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, mRect.height() * 0.45f,
                mOver ? 0xF2471216 : 0xF2161E2C,
                mOver ? 0xF226090B : 0xF20B1018,
                mOver ? 0xFFFF453A : 0x8864748B,
                Math.max(1.5f, h * 0.038f)
        );

        float cy = h * 0.5f;
        mText.setTypeface(mCondensedBold);
        mText.setColor(mOver ? 0xFFFF8A80 : Color.WHITE);
        mText.setTextSize(h * 0.38f);
        drawCenteredText(c, speedStr() + " km/h", w * 0.22f, cy);

        mFill.setStyle(Paint.Style.FILL);
        mFill.setColor(0x33FFFFFF);
        c.drawRect(w * 0.415f, h * 0.24f, w * 0.422f, h * 0.76f, mFill);
        c.drawRect(w * 0.60f, h * 0.24f, w * 0.607f, h * 0.76f, mFill);

        drawLimitSign(c, w * 0.51f, cy, h * 0.31f, mOver);

        String tag = mPreviewMode ? "350 m" : (mLimit != null ? "GH " + mLimit : "Waze");
        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFFB4AB : 0xFF34D399);
        mText.setTextSize(h * 0.30f);
        drawCenteredText(c, "↱ " + tag, w * 0.79f, cy);
    }

    /**
     * 8. Cột dọc: Sleek vertical HUD capsule (cyan speed top, crisp limit sign middle, turn pill bottom).
     */
    private void drawColumn(Canvas c, float w, float h) {
        float pad = w * 0.06f;
        mRect.set(pad, pad, w - pad, h - pad);
        drawGlassPanel(
                c, mRect, mRect.width() * 0.38f,
                mOver ? 0xF2471216 : 0xF2151D2B,
                mOver ? 0xF226090B : 0xF20A0F18,
                mOver ? 0xFFFF453A : 0x8838BDF8,
                Math.max(1.5f, w * 0.032f)
        );

        float cx = w * 0.5f;
        mText.setTypeface(mCondensedBold);
        mText.setColor(mOver ? 0xFFFF6961 : 0xFF22F3C8);
        mText.setTextSize(w * 0.39f);
        drawCenteredText(c, speedStr(), cx, h * 0.21f);

        drawLimitSign(c, cx, h * 0.49f, w * 0.29f, mOver);

        mText.setTypeface(Typeface.DEFAULT_BOLD);
        mText.setColor(mOver ? 0xFFFFB4AB : 0xFF34D399);
        mText.setTextSize(w * 0.24f);
        drawCenteredText(c, "↱", cx, h * 0.73f);

        mText.setColor(0xFFE2E8F0);
        mText.setTextSize(w * 0.18f);
        String tail = mPreviewMode ? "350 m" : "km/h";
        drawCenteredText(c, tail, cx, h * 0.86f);
    }
}
