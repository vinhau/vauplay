package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.Calendar;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;

/**
 * Upgraded compact greeting header sitting snugly right above the HeroCard ("Chưa kết nối"):
 *   05:00 - 11:59 -> "Chào buổi sáng"  + Layered golden sunrise sun + soft horizon cloud glow
 *   12:00 - 17:59 -> "Chào buổi chiều" + Radiant golden-amber sun + clean sunbeams
 *   18:00 - 04:59 -> "Chào buổi tối"   + Luminous silver-cyan crescent moon + 4-point sparkling stars
 */
public final class VauPlayGreetingHeaderView extends LinearLayout {

    private final float mDensity;
    private final TextView mGreetTv;
    private final SunMoonIconView mIconView;

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            VauPlayGreetingHeaderView v = new VauPlayGreetingHeaderView(ctx);
            v.setLayoutParams(new ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            return v;
        }
    };

    private static final Function1<View, Unit> UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayGreetingHeaderView) {
                ((VauPlayGreetingHeaderView) v).refresh();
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

    public VauPlayGreetingHeaderView(Context ctx) {
        super(ctx);
        mDensity = ctx.getResources().getDisplayMetrics().density;
        setOrientation(HORIZONTAL);
        setGravity(Gravity.CENTER_VERTICAL);
        // Compact bottom padding so greeting sits snugly right above the HeroCard ("Chưa kết nối")
        setPadding(dp(2), dp(8), dp(2), 0);

        mIconView = new SunMoonIconView(ctx);
        LinearLayout.LayoutParams icLp = new LinearLayout.LayoutParams(dp(46), dp(46));
        icLp.rightMargin = dp(11);
        addView(mIconView, icLp);

        LinearLayout textCol = new LinearLayout(ctx);
        textCol.setOrientation(VERTICAL);

        mGreetTv = new TextView(ctx);
        mGreetTv.setTextColor(0xFFC8DBEE);
        mGreetTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        mGreetTv.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        mGreetTv.setIncludeFontPadding(false);
        textCol.addView(mGreetTv);

        TextView titleTv = new TextView(ctx);
        titleTv.setText("VauPlay Auto");
        titleTv.setTextColor(Color.WHITE);
        titleTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 25f);
        titleTv.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        titleTv.setIncludeFontPadding(false);
        titleTv.setPadding(0, dp(2), 0, 0);
        textCol.addView(titleTv);

        addView(textCol, new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f));

        refresh();
    }

    private int dp(float v) {
        return Math.round(v * mDensity);
    }

    public void refresh() {
        int hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        int mode; // 0=morning, 1=afternoon, 2=evening/night
        String text;
        if (hour >= 5 && hour < 12) {
            mode = 0;
            text = "Chào buổi sáng";
        } else if (hour >= 12 && hour < 18) {
            mode = 1;
            text = "Chào buổi chiều";
        } else {
            mode = 2;
            text = "Chào buổi tối";
        }
        mGreetTv.setText(text);
        mIconView.setMode(mode);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        refresh();
    }

    private final class SunMoonIconView extends View {
        private int mMode = 0;
        private final Paint mP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path mPath = new Path();

        SunMoonIconView(Context ctx) {
            super(ctx);
        }

        void setMode(int mode) {
            mMode = mode;
            invalidate();
        }

        private void drawSparkle(Canvas c, float cx, float cy, float size, int color) {
            mPath.reset();
            float inn = size * 0.28f;
            mPath.moveTo(cx, cy - size);
            mPath.quadTo(cx + inn * 0.35f, cy - inn * 0.35f, cx + size, cy);
            mPath.quadTo(cx + inn * 0.35f, cy + inn * 0.35f, cx, cy + size);
            mPath.quadTo(cx - inn * 0.35f, cy + inn * 0.35f, cx - size, cy);
            mPath.quadTo(cx - inn * 0.35f, cy - inn * 0.35f, cx, cy - size);
            mPath.close();
            mP.setStyle(Paint.Style.FILL);
            mP.setColor(color);
            c.drawPath(mPath, mP);
        }

        @Override
        protected void onDraw(Canvas c) {
            super.onDraw(c);
            float w = getWidth();
            float h = getHeight();
            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float R = Math.min(w, h) * 0.48f;

            // Frosted circular obsidian-blue medallion backdrop
            mP.setStyle(Paint.Style.FILL);
            int bgTop = (mMode == 2) ? 0xFF142848 : (mMode == 0 ? 0xFF282438 : 0xFF2B222A);
            int bgBot = 0xFF0A1424;
            mP.setShader(new LinearGradient(cx, cy - R, cx, cy + R, bgTop, bgBot, Shader.TileMode.CLAMP));
            c.drawCircle(cx, cy, R, mP);
            mP.setShader(null);

            // Crisp rim highlight
            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeWidth(Math.max(1f, 1.15f * mDensity));
            int rimTop = (mMode == 2) ? 0x887DD3FC : (mMode == 0 ? 0x99FCD34D : 0x99FDBA74);
            mP.setShader(new LinearGradient(cx, cy - R, cx, cy + R, rimTop, 0x2238BDF8, Shader.TileMode.CLAMP));
            c.drawCircle(cx, cy, R - 1f, mP);
            mP.setShader(null);

            if (mMode == 0 || mMode == 1) {
                boolean morning = (mMode == 0);
                // Ambient golden halo glow
                int glowColor = morning ? 0x77FBBF24 : 0x77F97316;
                mP.setStyle(Paint.Style.FILL);
                mP.setShader(new RadialGradient(cx, cy - R * 0.04f, R * 0.88f, glowColor, 0x00000000, Shader.TileMode.CLAMP));
                c.drawCircle(cx, cy - R * 0.04f, R * 0.88f, mP);
                mP.setShader(null);

                // Alternating long & short golden sunbeams
                float sunCy = morning ? (cy - R * 0.06f) : cy;
                float coreR = R * (morning ? 0.31f : 0.34f);
                mP.setStyle(Paint.Style.STROKE);
                mP.setStrokeCap(Paint.Cap.ROUND);
                for (int i = 0; i < 8; i++) {
                    double rad = Math.toRadians(i * 45.0 - 90.0);
                    boolean longRay = (i % 2 == 0);
                    float rIn = coreR + R * 0.10f;
                    float rOut = coreR + R * (longRay ? 0.31f : 0.22f);
                    mP.setStrokeWidth(Math.max(1.6f, (longRay ? 2.1f : 1.5f) * mDensity));
                    mP.setColor(morning ? 0xFFFDE68A : 0xFFFDBA74);
                    float cos = (float) Math.cos(rad);
                    float sin = (float) Math.sin(rad);
                    c.drawLine(cx + rIn * cos, sunCy + rIn * sin, cx + rOut * cos, sunCy + rOut * sin, mP);
                }

                // Rich glossy sun sphere
                mP.setStyle(Paint.Style.FILL);
                mP.setShader(new RadialGradient(
                        cx - coreR * 0.28f, sunCy - coreR * 0.28f, coreR * 1.35f,
                        new int[]{0xFFFFFBEB, morning ? 0xFFFDE047 : 0xFFFBBF24, morning ? 0xFFF59E0B : 0xFFEA580C},
                        new float[]{0f, 0.58f, 1f},
                        Shader.TileMode.CLAMP));
                c.drawCircle(cx, sunCy, coreR, mP);
                mP.setShader(null);

                if (morning) {
                    // Subtle warm misty cloud ribbon across the bottom of the morning sun
                    mP.setColor(0xD9E2E8F0);
                    c.drawRoundRect(
                            cx - R * 0.38f, sunCy + coreR * 0.55f,
                            cx + R * 0.38f, sunCy + coreR * 1.02f,
                            coreR * 0.26f, coreR * 0.26f, mP);
                    c.drawCircle(cx - R * 0.14f, sunCy + coreR * 0.56f, coreR * 0.30f, mP);
                    c.drawCircle(cx + R * 0.14f, sunCy + coreR * 0.62f, coreR * 0.23f, mP);
                }
            } else {
                // Soft celestial blue-violet halo behind crescent moon
                mP.setStyle(Paint.Style.FILL);
                mP.setShader(new RadialGradient(
                        cx - R * 0.08f, cy, R * 0.85f,
                        0x5538BDF8, 0x00000000, Shader.TileMode.CLAMP));
                c.drawCircle(cx - R * 0.08f, cy, R * 0.85f, mP);
                mP.setShader(null);

                // Smooth tilted crescent moon using Path.Op.DIFFERENCE
                float mr = R * 0.44f;
                Path outer = new Path();
                outer.addCircle(cx - mr * 0.14f, cy + mr * 0.08f, mr, Path.Direction.CW);
                Path cut = new Path();
                cut.addCircle(cx + mr * 0.38f, cy - mr * 0.26f, mr * 0.86f, Path.Direction.CW);
                outer.op(cut, Path.Op.DIFFERENCE);

                mP.setStyle(Paint.Style.FILL);
                mP.setShader(new LinearGradient(
                        cx - mr, cy - mr, cx + mr * 0.6f, cy + mr,
                        new int[]{0xFFF0F9FF, 0xFFBAE6FD, 0xFF38BDF8},
                        new float[]{0f, 0.55f, 1f},
                        Shader.TileMode.CLAMP));
                c.drawPath(outer, mP);
                mP.setShader(null);

                // Three crisp 4-point twinkling stars
                drawSparkle(c, cx + R * 0.34f, cy - R * 0.34f, R * 0.16f, 0xFFF0F9FF);
                drawSparkle(c, cx + R * 0.46f, cy + R * 0.06f, R * 0.10f, 0xFFBAE6FD);
                mP.setColor(0xFFE0F2FE);
                c.drawCircle(cx + R * 0.04f, cy - R * 0.48f, Math.max(1.2f, 1.3f * mDensity), mP);
            }
        }
    }
}
