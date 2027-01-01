package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

/**
 * Floating translucent overlay controls positioned at top-right of the transparent full-bleed
 * VIP 3 Frame 2 (Map/App):
 *   [⇄ Đổi app]   [⤢ / ⤡]
 * Uses zero vertical header space so the map/app renders full edge-to-edge.
 */
public final class VauPlayVip3MapBarView extends View {
    private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint iconPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF containerRect = new RectF();
    private final RectF swapRect = new RectF();
    private final RectF expandRect = new RectF();
    private final Path path = new Path();
    private final float density;

    private boolean expanded = false;
    private int pressedIdx = -1; // 0=swap, 1=expand

    public VauPlayVip3MapBarView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;
        setClickable(true);
        setContentDescription("Điều khiển khung bản đồ");

        bgPaint.setStyle(Paint.Style.FILL);
        borderPaint.setStyle(Paint.Style.STROKE);
        borderPaint.setStrokeWidth(Math.max(1f, 0.9f * density));
        borderPaint.setColor(0x55FFFFFF);

        textPaint.setColor(0xFFFFFFFF);
        textPaint.setTextAlign(Paint.Align.CENTER);
        textPaint.setTextSize(10.0f * context.getResources().getDisplayMetrics().scaledDensity);
        textPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));

        iconPaint.setStyle(Paint.Style.STROKE);
        iconPaint.setStrokeWidth(1.8f * density);
        iconPaint.setStrokeCap(Paint.Cap.ROUND);
        iconPaint.setStrokeJoin(Paint.Join.ROUND);
        iconPaint.setColor(0xFFFFFFFF);
    }

    public void syncState(boolean isExpanded) {
        if (this.expanded != isExpanded) {
            this.expanded = isExpanded;
            invalidate();
        }
    }

    private void layoutButtons(float w, float h) {
        float gap = 4f * density;
        float pad = 3f * density;
        float right = w - 4f * density;
        float top = 4f * density;
        float btnH = Math.min(24f * density, h - 8f * density);
        if (btnH < 18f * density) btnH = 18f * density;

        float expandW = btnH;
        float swapW = 64f * density;

        swapRect.set(right - swapW, top, right, top + btnH);
        expandRect.set(swapRect.left - gap - expandW, top, swapRect.left - gap, top + btnH);
        containerRect.set(expandRect.left - pad, top - pad, swapRect.right + pad, top + btnH + pad);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0 || h <= 0) return;

        layoutButtons(w, h);
        float cr = containerRect.height() * 0.5f;
        bgPaint.setColor(0xA80B1220);
        canvas.drawRoundRect(containerRect, cr, cr, bgPaint);
        borderPaint.setColor(0x3DFFFFFF);
        canvas.drawRoundRect(containerRect, cr, cr, borderPaint);

        float r = expandRect.height() * 0.5f;
        Paint.FontMetrics fm = textPaint.getFontMetrics();
        borderPaint.setColor(0x4DFFFFFF);

        // 1. [⤢ / ⤡] Expand/Collapse arrow button (left of Đổi app)
        bgPaint.setColor(pressedIdx == 1 ? 0xD80284C7 : (expanded ? 0xCC0284C7 : 0x551E293B));
        canvas.drawRoundRect(expandRect, r, r, bgPaint);
        canvas.drawRoundRect(expandRect, r, r, borderPaint);
        drawExpandIcon(canvas, expandRect.centerX(), expandRect.centerY(), expandRect.height() * 0.27f, expanded);

        // 2. [⇄ Đổi app]
        bgPaint.setColor(pressedIdx == 0 ? 0xD82563EB : 0x551E293B);
        canvas.drawRoundRect(swapRect, r, r, bgPaint);
        canvas.drawRoundRect(swapRect, r, r, borderPaint);
        float swapBase = swapRect.centerY() - (fm.ascent + fm.descent) * 0.5f;
        canvas.drawText("\u21C4 \u0110\u1ED5i app", swapRect.centerX(), swapBase, textPaint);
    }

    private void drawExpandIcon(Canvas c, float cx, float cy, float s, boolean collapse) {
        path.reset();
        if (!collapse) {
            path.moveTo(cx + s * 0.15f, cy - s * 0.15f);
            path.lineTo(cx + s, cy - s);
            path.moveTo(cx + s * 0.25f, cy - s);
            path.lineTo(cx + s, cy - s);
            path.lineTo(cx + s, cy - s * 0.25f);
            path.moveTo(cx - s * 0.15f, cy + s * 0.15f);
            path.lineTo(cx - s, cy + s);
            path.moveTo(cx - s * 0.25f, cy + s);
            path.lineTo(cx - s, cy + s);
            path.lineTo(cx - s, cy + s * 0.25f);
        } else {
            path.moveTo(cx + s, cy - s);
            path.lineTo(cx + s * 0.2f, cy - s * 0.2f);
            path.moveTo(cx + s * 0.85f, cy - s * 0.2f);
            path.lineTo(cx + s * 0.2f, cy - s * 0.2f);
            path.lineTo(cx + s * 0.2f, cy - s * 0.85f);
            path.moveTo(cx - s, cy + s);
            path.lineTo(cx - s * 0.2f, cy + s * 0.2f);
            path.moveTo(cx - s * 0.85f, cy + s * 0.2f);
            path.lineTo(cx - s * 0.2f, cy + s * 0.2f);
            path.lineTo(cx - s * 0.2f, cy + s * 0.85f);
        }
        c.drawPath(path, iconPaint);
    }

    private int hitTest(float x, float y) {
        float pad = 5f * density;
        if (containsPad(expandRect, x, y, pad)) return 1;
        if (containsPad(swapRect, x, y, pad)) return 0;
        return -1;
    }

    private static boolean containsPad(RectF r, float x, float y, float pad) {
        return x >= r.left - pad && x <= r.right + pad && y >= r.top - pad && y <= r.bottom + pad;
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            int hit = hitTest(event.getX(), event.getY());
            if (hit >= 0) {
                pressedIdx = hit;
                invalidate();
                return true;
            }
            return false;
        } else if (action == MotionEvent.ACTION_UP) {
            int prev = pressedIdx;
            pressedIdx = -1;
            invalidate();
            if (prev >= 0 && hitTest(event.getX(), event.getY()) == prev) {
                if (prev == 0) {
                    VauPlayVip3State.triggerChangeApp();
                } else if (prev == 1) {
                    VauPlayVip3State.toggleExpandFrame(2);
                    syncState(VauPlayVip3State.getExpandedFrame() == 2);
                }
                return true;
            }
            return prev >= 0;
        } else if (action == MotionEvent.ACTION_CANCEL) {
            pressedIdx = -1;
            invalidate();
            return true;
        }
        return false;
    }
}
