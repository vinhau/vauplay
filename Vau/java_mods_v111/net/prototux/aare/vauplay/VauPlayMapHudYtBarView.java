package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewParent;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Compact header bar for the companion YouTube window inside MAP_HUD dashboard:
 * - Drag anywhere on the header bar to reposition the YouTube window freely.
 * - Tap [⤢]/[⤡] to toggle large/compact size, or [✕] to close.
 */
public final class VauPlayMapHudYtBarView extends LinearLayout {
    private final TextView mTitleView;
    private final TextView mSizeBtn;
    private final TextView mCloseBtn;
    private final int mDp;
    private final float mTouchSlop;
    private float mLastRawX;
    private float mLastRawY;
    private float mDownRawX;
    private float mDownRawY;
    private boolean mDragging;

    public VauPlayMapHudYtBarView(Context context) {
        super(context);
        float d = context.getResources().getDisplayMetrics().density;
        mDp = Math.max(1, Math.round(d));
        mTouchSlop = ViewConfiguration.get(context).getScaledTouchSlop();

        setOrientation(HORIZONTAL);
        setGravity(Gravity.CENTER_VERTICAL);
        setPadding(dp(8), dp(2), dp(6), dp(2));
        setBackgroundColor(0xEE0F172A);
        setClickable(true);

        TextView badge = new TextView(context);
        badge.setText("▶");
        badge.setTextColor(Color.WHITE);
        badge.setTextSize(TypedValue.COMPLEX_UNIT_SP, 9);
        badge.setGravity(Gravity.CENTER);
        badge.setBackground(makePill(0xFFEF4444, dp(5)));
        LayoutParams badgeLp = new LayoutParams(dp(18), dp(16));
        badgeLp.rightMargin = dp(6);
        addView(badge, badgeLp);

        mTitleView = new TextView(context);
        mTitleView.setText("YouTube");
        mTitleView.setTextColor(0xFFF8FAFC);
        mTitleView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        mTitleView.setTypeface(Typeface.DEFAULT_BOLD);
        mTitleView.setSingleLine(true);
        LayoutParams titleLp = new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
        addView(mTitleView, titleLp);

        mSizeBtn = makeActionBtn(context, "⤢", 0xFF2563EB);
        mSizeBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
                syncState();
            }
        });
        LayoutParams sizeLp = new LayoutParams(dp(26), dp(20));
        sizeLp.rightMargin = dp(5);
        addView(mSizeBtn, sizeLp);

        mCloseBtn = makeActionBtn(context, "✕", 0xFFDC2626);
        mCloseBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.closeMapHudYoutube();
            }
        });
        LayoutParams closeLp = new LayoutParams(dp(26), dp(20));
        addView(mCloseBtn, closeLp);

        syncState();
    }

    private boolean isHitChild(View child, float rawX, float rawY) {
        int[] loc = new int[2];
        child.getLocationOnScreen(loc);
        return rawX >= loc[0] && rawX <= loc[0] + child.getWidth()
                && rawY >= loc[1] && rawY <= loc[1] + child.getHeight();
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        int action = ev.getActionMasked();
        float rx = ev.getRawX();
        float ry = ev.getRawY();
        if (action == MotionEvent.ACTION_DOWN) {
            mDownRawX = rx;
            mDownRawY = ry;
            mLastRawX = rx;
            mLastRawY = ry;
            mDragging = false;
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(true);
            if (isHitChild(mSizeBtn, rx, ry) || isHitChild(mCloseBtn, rx, ry)) {
                return super.dispatchTouchEvent(ev);
            }
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            if (!mDragging && (Math.abs(rx - mDownRawX) > mTouchSlop || Math.abs(ry - mDownRawY) > mTouchSlop)) {
                if (!isHitChild(mSizeBtn, mDownRawX, mDownRawY) && !isHitChild(mCloseBtn, mDownRawX, mDownRawY)) {
                    mDragging = true;
                }
            }
            if (mDragging) {
                float dx = rx - mLastRawX;
                float dy = ry - mLastRawY;
                mLastRawX = rx;
                mLastRawY = ry;
                if (!VauPlayVip3State.isMapHudYoutubeLarge()) {
                    VauPlayVip3State.addMapHudYtOffset(dx, dy);
                }
                return true;
            }
            mLastRawX = rx;
            mLastRawY = ry;
            return super.dispatchTouchEvent(ev);
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(false);
            if (mDragging) {
                mDragging = false;
                return true;
            }
            return super.dispatchTouchEvent(ev);
        }
        return super.dispatchTouchEvent(ev);
    }

    private TextView makeActionBtn(Context ctx, String text, int bgColor) {
        TextView tv = new TextView(ctx);
        tv.setText(text);
        tv.setTextColor(Color.WHITE);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setGravity(Gravity.CENTER);
        tv.setBackground(makePill(bgColor, dp(6)));
        tv.setClickable(true);
        return tv;
    }

    private GradientDrawable makePill(int color, int radiusPx) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(color);
        gd.setCornerRadius(radiusPx);
        return gd;
    }

    private int dp(int v) {
        return v * mDp;
    }

    public void syncState() {
        String pkg = VauPlayVip3State.getMapHudYoutubePkg();
        if (pkg != null) {
            String low = pkg.toLowerCase(java.util.Locale.ROOT);
            if (low.contains("morphe")) {
                mTitleView.setText("YT Morphe");
            } else if (low.contains("revanced")) {
                mTitleView.setText("YT ReVanced");
            } else if (low.contains("rvx")) {
                mTitleView.setText("YT RVX");
            } else {
                mTitleView.setText("YouTube");
            }
        }
        mSizeBtn.setText(VauPlayVip3State.isMapHudYoutubeLarge() ? "⤡" : "⤢");
    }
}
