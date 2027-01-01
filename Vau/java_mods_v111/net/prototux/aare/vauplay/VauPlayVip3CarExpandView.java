package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;

/**
 * Compact circular expand/collapse arrow button placed on VIP 3 Frame 1 (Car).
 */
public final class VauPlayVip3CarExpandView extends View {
    private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint iconPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF circle = new RectF();
    private final Path path = new Path();
    private final float density;

    private boolean expanded = false;
    private boolean pressed = false;

    public VauPlayVip3CarExpandView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;
        setClickable(true);
        setContentDescription("Phóng to khung xe");

        bgPaint.setStyle(Paint.Style.FILL);
        borderPaint.setStyle(Paint.Style.STROKE);
        borderPaint.setStrokeWidth(Math.max(1f, 0.9f * density));
        borderPaint.setColor(0x55FFFFFF);

        iconPaint.setStyle(Paint.Style.STROKE);
        iconPaint.setStrokeWidth(1.8f * density);
        iconPaint.setStrokeCap(Paint.Cap.ROUND);
        iconPaint.setStrokeJoin(Paint.Join.ROUND);
        iconPaint.setColor(0xFFFFFFFF);
    }

    public void setExpanded(boolean exp) {
        if (this.expanded != exp) {
            this.expanded = exp;
            setContentDescription(exp ? "Thu nhỏ khung xe" : "Phóng to khung xe");
            invalidate();
        }
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0 || h <= 0) return;

        float d = Math.min(w, h) - 2f * density;
        float cx = w * 0.5f;
        float cy = h * 0.5f;
        circle.set(cx - d * 0.5f, cy - d * 0.5f, cx + d * 0.5f, cy + d * 0.5f);

        bgPaint.setColor(pressed ? 0xD80284C7 : (expanded ? 0xCC0284C7 : 0x990F172A));
        canvas.drawOval(circle, bgPaint);
        canvas.drawOval(circle, borderPaint);

        float s = d * 0.24f;
        path.reset();
        if (!expanded) {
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
        canvas.drawPath(path, iconPaint);
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            pressed = true;
            invalidate();
            return true;
        } else if (action == MotionEvent.ACTION_UP) {
            pressed = false;
            invalidate();
            VauPlayVip3State.toggleExpandFrame(1);
            setExpanded(VauPlayVip3State.getExpandedFrame() == 1);
            return true;
        } else if (action == MotionEvent.ACTION_CANCEL) {
            pressed = false;
            invalidate();
            return true;
        }
        return super.onTouchEvent(event);
    }
}
