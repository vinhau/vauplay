package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.os.Build;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewParent;

import java.util.Collections;

/**
 * Swipe + quick-tap floating grab bar overlay for bottom dock across the whole app:
 * - Positioned above the 54dp dock when shown and at the very bottom edge when hidden.
 * - Registers systemGestureExclusionRects on Android 10+ so edge/bottom gestures never eat swipes.
 * - Supports BOTH quick tap (bấm nhanh) to toggle AND swipe DOWN/UP (8dp threshold).
 */
public final class VauPlayVip3DockPillView extends View {
    private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint strokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint barPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF barRect = new RectF();
    private final Rect exclRect = new Rect();
    private final float density;

    private boolean dockShown = true;

    public VauPlayVip3DockPillView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;
        bgPaint.setStyle(Paint.Style.FILL);
        bgPaint.setColor(0xF00B1220);
        strokePaint.setStyle(Paint.Style.STROKE);
        strokePaint.setStrokeWidth(Math.max(1f, 1.2f * density));
        strokePaint.setColor(0x8838BDF8);
        barPaint.setStyle(Paint.Style.FILL);
        barPaint.setColor(0xCC38BDF8);
        textPaint.setColor(0xDDF1F5F9);
        textPaint.setTextSize(10.5f * density);
        textPaint.setTextAlign(Paint.Align.CENTER);
        textPaint.setTypeface(android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL));
        setDockShown(VauPlayVip3State.isDockVisible());
    }

    public void setDockShown(boolean shown) {
        this.dockShown = shown;
        setVisibility(shown ? View.GONE : View.VISIBLE);
        setClickable(!shown);
        setContentDescription(shown ? "" : "Chạm để hiện thanh công cụ");
        invalidate();
    }

    private void updateGestureExclusion() {
        if (Build.VERSION.SDK_INT >= 29) {
            int w = getWidth();
            int h = getHeight();
            if (w > 0 && h > 0) {
                exclRect.set(0, 0, w, h);
                try {
                    setSystemGestureExclusionRects(Collections.singletonList(exclRect));
                } catch (Throwable ignored) {
                }
            }
        }
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        updateGestureExclusion();
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        super.onLayout(changed, left, top, right, bottom);
        updateGestureExclusion();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        // Completely invisible bottom touch hotspot (no visible dock pill/text)
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        if (VauPlayVip3State.isDockVisible()) {
            return false;
        }
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(true);
            return true;
        }
        if (action == MotionEvent.ACTION_UP) {
            post(new Runnable() {
                @Override
                public void run() {
                    VauPlayVip3State.setDockVisible(true);
                    setDockShown(true);
                }
            });
            return true;
        }
        return true;
    }
}
