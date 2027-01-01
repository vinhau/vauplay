package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewParent;

/**
 * Adaptive draggable resize grip between VIP 3 Frame 1 (Car) and Frame 2 (Map/App):
 * - Portrait mode (horizontal bar): drag UP/DOWN
 * - Landscape mode (vertical bar): drag LEFT/RIGHT
 * - Double-tap resets ratio to default; hidden completely when a frame is expanded.
 */
public final class VauPlayVip3DividerView extends View {
    private final Paint barPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint glowPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rect = new RectF();
    private final float density;

    private boolean dragging = false;
    private float lastPos = 0f;
    private long lastTapUpTime = 0L;
    private float downRawX = 0f;
    private float downRawY = 0f;
    private boolean moved = false;

    public VauPlayVip3DividerView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;
        setContentDescription("Kéo để chỉnh cỡ khung xe và bản đồ");
        setClickable(true);
        barPaint.setStyle(Paint.Style.FILL);
        glowPaint.setStyle(Paint.Style.FILL);
        glowPaint.setColor(0x4422D3EE);
    }

    private boolean isHorizontalBar() {
        int w = getWidth();
        int h = getHeight();
        if (w > 0 && h > 0) return w > h;
        return VauPlayVip3State.isPortrait();
    }

    private float getAvailableSpanPx(boolean horizontal) {
        View root = getRootView();
        if (horizontal) {
            int totalH = (root != null && root.getHeight() > 0)
                    ? root.getHeight()
                    : getResources().getDisplayMetrics().heightPixels;
            float dockReserve = VauPlayVip3State.isDockVisible() ? 86f * density : 32f * density;
            return Math.max(totalH - dockReserve - 40f * density, 280f);
        } else {
            int totalW = (root != null && root.getWidth() > 0)
                    ? root.getWidth()
                    : getResources().getDisplayMetrics().widthPixels;
            return Math.max(totalW - 40f * density, 280f);
        }
    }

    public void setCollapsed(boolean collapsed) {
        setVisibility(collapsed ? GONE : VISIBLE);
        if (collapsed) dragging = false;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (VauPlayVip3State.getExpandedFrame() != 0) return;
        float w = getWidth();
        float h = getHeight();
        // Completely hide when collapsed/expanded (fixes sliver left on fullscreen map!)
        if (w < 8f * density || h < 8f * density) return;

        float cx = w * 0.5f;
        float cy = h * 0.5f;
        boolean horiz = w > h;

        if (dragging) {
            barPaint.setColor(0xFF38BDF8);
        } else {
            barPaint.setColor(0xB3E2E8F0);
        }

        if (horiz) {
            float barW = Math.min(w * 0.24f, (dragging ? 84f : 60f) * density);
            float barH = (dragging ? 6f : 4f) * density;
            float r = barH * 0.5f;
            if (dragging) {
                float gw = barW + 14f * density;
                float gh = 12f * density;
                rect.set(cx - gw * 0.5f, cy - gh * 0.5f, cx + gw * 0.5f, cy + gh * 0.5f);
                canvas.drawRoundRect(rect, gh * 0.5f, gh * 0.5f, glowPaint);
            }
            rect.set(cx - barW * 0.5f, cy - barH * 0.5f, cx + barW * 0.5f, cy + barH * 0.5f);
            canvas.drawRoundRect(rect, r, r, barPaint);
        } else {
            float barW = (dragging ? 6f : 4f) * density;
            float barH = Math.min(h * 0.34f, (dragging ? 78f : 56f) * density);
            float r = barW * 0.5f;
            if (dragging) {
                float gw = 12f * density;
                float gh = barH + 12f * density;
                rect.set(cx - gw * 0.5f, cy - gh * 0.5f, cx + gw * 0.5f, cy + gh * 0.5f);
                canvas.drawRoundRect(rect, gw * 0.5f, gw * 0.5f, glowPaint);
            }
            rect.set(cx - barW * 0.5f, cy - barH * 0.5f, cx + barW * 0.5f, cy + barH * 0.5f);
            canvas.drawRoundRect(rect, r, r, barPaint);
        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        if (getWidth() < 8f * density || getHeight() < 8f * density) return false;
        boolean horiz = isHorizontalBar();
        int action = event.getActionMasked();
        switch (action) {
            case MotionEvent.ACTION_DOWN: {
                ViewParent p = getParent();
                if (p != null) p.requestDisallowInterceptTouchEvent(true);
                dragging = true;
                moved = false;
                downRawX = event.getRawX();
                downRawY = event.getRawY();
                lastPos = horiz ? downRawY : downRawX;
                invalidate();
                return true;
            }
            case MotionEvent.ACTION_MOVE: {
                float curPos = horiz ? event.getRawY() : event.getRawX();
                float delta = curPos - lastPos;
                if (Math.abs(event.getRawX() - downRawX) > 4f * density || Math.abs(event.getRawY() - downRawY) > 4f * density) {
                    moved = true;
                }
                if (Math.abs(delta) >= 0.5f) {
                    float avail = getAvailableSpanPx(horiz);
                    float cur = VauPlayVip3State.getCarFraction();
                    float next = VauPlayVip3State.clamp(cur + (delta / avail));
                    if (Math.abs(next - cur) >= 0.001f) {
                        VauPlayVip3State.setCarFraction(next, false);
                    }
                    lastPos = curPos;
                }
                return true;
            }
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL: {
                dragging = false;
                invalidate();
                float cur = VauPlayVip3State.getCarFraction();
                VauPlayVip3State.setCarFraction(cur, true);

                if (action == MotionEvent.ACTION_UP && !moved) {
                    long now = System.currentTimeMillis();
                    if (now - lastTapUpTime < 350L) {
                        VauPlayVip3State.resetSplit();
                        lastTapUpTime = 0L;
                    } else {
                        lastTapUpTime = now;
                    }
                }
                ViewParent p = getParent();
                if (p != null) p.requestDisallowInterceptTouchEvent(false);
                return true;
            }
            default:
                return super.onTouchEvent(event);
        }
    }
}
