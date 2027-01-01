package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewParent;
import android.widget.LinearLayout;
import android.widget.TextView;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;

/**
 * Compact floating glass pill controls for MAP_HUD YouTube dual modes:
 * - Circle mode: docked cleanly at bottom of the glowing circular right dial ([⤢] | [✕]).
 * - Fullscreen-behind-dials mode: sleek pill at TopEnd ([⤡ Thu nhỏ] | [✕]).
 */
public final class VauPlayMapHudCircleCtrlView extends LinearLayout {
    private final boolean mFullscreenMode;
    private final TextView mToggleBtn;
    private final TextView mCloseBtn;
    private final int mDp;

    private static final Function1<Context, View> CIRCLE_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayMapHudCircleCtrlView(ctx, false);
        }
    };

    private static final Function1<Context, View> FULL_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayMapHudCircleCtrlView(ctx, true);
        }
    };

    private static final Function1<View, Unit> UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayMapHudCircleCtrlView) {
                ((VauPlayMapHudCircleCtrlView) v).sync();
            }
            return Unit.INSTANCE;
        }
    };

    public static Function1<Context, View> circleFactory() {
        return CIRCLE_FACTORY;
    }

    public static Function1<Context, View> fullscreenFactory() {
        return FULL_FACTORY;
    }

    public static Function1<View, Unit> updater() {
        return UPDATER;
    }

    public VauPlayMapHudCircleCtrlView(Context context, boolean fullscreenMode) {
        super(context);
        mFullscreenMode = fullscreenMode;
        float d = context.getResources().getDisplayMetrics().density;
        mDp = Math.max(1, Math.round(d));

        setOrientation(HORIZONTAL);
        setGravity(Gravity.CENTER);
        setPadding(dp(4), dp(2), dp(4), dp(2));
        setClickable(true);
        setFocusable(false);

        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xD009111F);
        bg.setCornerRadius(dp(99));
        bg.setStroke(Math.max(1, Math.round(d * 1.1f)), fullscreenMode ? 0x9938BDF8 : 0x8038BDF8);
        setBackground(bg);

        mToggleBtn = makeBtn(
                context,
                fullscreenMode ? "⤡ Thu nhỏ" : "⤢",
                0xFF0A84FF,
                fullscreenMode ? 10 : 12
        );
        mToggleBtn.setPadding(dp(fullscreenMode ? 8 : 6), dp(2), dp(fullscreenMode ? 8 : 6), dp(2));
        mToggleBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
                sync();
            }
        });
        LayoutParams lp1 = new LayoutParams(
                fullscreenMode ? LayoutParams.WRAP_CONTENT : dp(34),
                dp(fullscreenMode ? 24 : 22)
        );
        lp1.rightMargin = dp(4);
        addView(mToggleBtn, lp1);

        mCloseBtn = makeBtn(context, "✕", 0xFFD92D20, 11);
        mCloseBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                    VauPlayVip3State.toggleMapHudYoutubeLarge();
                }
                VauPlayVip3State.closeMapHudYoutube();
            }
        });
        LayoutParams lp2 = new LayoutParams(dp(fullscreenMode ? 26 : 28), dp(fullscreenMode ? 24 : 22));
        addView(mCloseBtn, lp2);

        sync();
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        if (ev.getActionMasked() == MotionEvent.ACTION_DOWN) {
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(true);
        }
        return super.dispatchTouchEvent(ev);
    }

    private TextView makeBtn(Context ctx, String label, int bgColor, int sp) {
        TextView tv = new TextView(ctx);
        tv.setText(label);
        tv.setTextColor(Color.WHITE);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        tv.setClickable(true);
        GradientDrawable pill = new GradientDrawable();
        pill.setColor(bgColor);
        pill.setCornerRadius(dp(99));
        tv.setBackground(pill);
        return tv;
    }

    private int dp(int v) {
        return v * mDp;
    }

    public void sync() {
        if (mFullscreenMode) {
            mToggleBtn.setText("⤡ Thu nhỏ");
        } else {
            mToggleBtn.setText(VauPlayVip3State.isMapHudYoutubeLarge() ? "⤡" : "⤢");
        }
    }
}
