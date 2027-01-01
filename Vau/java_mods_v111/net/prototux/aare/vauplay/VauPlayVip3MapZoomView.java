package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewParent;

/**
 * Unified top-center "..." pill menu for VIP 3 Frame 2 (Map/App):
 * - Pill design matches SplitScreen's 48x26dp pill (13dp radius, #B3000000 fill, 1dp #40FFFFFF border, white MoreHoriz dots).
 * - Blocks ALL touch pass-through on both the pill and the open popup card.
 */
public final class VauPlayVip3MapZoomView extends View {
    private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint btnPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint actionTextPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    private final RectF dotsRect = new RectF();
    private final RectF panelRect = new RectF();
    private final RectF minusRect = new RectF();
    private final RectF plusRect = new RectF();
    private final RectF resetRect = new RectF();
    private final RectF expandRect = new RectF();
    private final RectF swapRect = new RectF();
    private final RectF closeRect = new RectF();

    private final float density;
    private boolean menuOpen = false;
    private int zoomPct = 50;
    private boolean expanded = false;
    private int pressedId = -1; // 0=dots, 1=minus, 2=plus, 3=reset, 4=close, 5=expand, 6=swap
    private boolean touchingOverlay = false;

    public VauPlayVip3MapZoomView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;
        float sd = context.getResources().getDisplayMetrics().scaledDensity;

        bgPaint.setStyle(Paint.Style.FILL);
        borderPaint.setStyle(Paint.Style.STROKE);
        borderPaint.setStrokeWidth(Math.max(1f, 1.0f * density));
        btnPaint.setStyle(Paint.Style.FILL);

        textPaint.setColor(0xFFFFFFFF);
        textPaint.setTextAlign(Paint.Align.CENTER);
        textPaint.setTextSize(12f * sd);
        textPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));

        actionTextPaint.setColor(0xFFFFFFFF);
        actionTextPaint.setTextAlign(Paint.Align.CENTER);
        actionTextPaint.setTextSize(10.5f * sd);
        actionTextPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
    }

    public void syncState(boolean open, int pct, boolean isExpanded) {
        if (this.menuOpen != open || this.zoomPct != pct || this.expanded != isExpanded) {
            this.menuOpen = open;
            this.zoomPct = pct;
            this.expanded = isExpanded;
            invalidate();
        }
    }

    private void layoutParts(float w) {
        // Match reference SplitScreen "..." pill: compact 48x24dp capsule (12dp radius) inside top of map frame
        float dotsW = 48f * density;
        float dotsH = 24f * density;
        float top = 6f * density;
        dotsRect.set((w - dotsW) * 0.5f, top, (w + dotsW) * 0.5f, top + dotsH);

        float panW = Math.min(w - 8f * density, 232f * density);
        float panH = 84f * density;
        float panTop = dotsRect.bottom + 4f * density;
        float panLeft = (w - panW) * 0.5f;
        panelRect.set(panLeft, panTop, panLeft + panW, panTop + panH);

        float pad = 8f * density;
        float gap = 6f * density;

        // Row 1: [ - ]  100%  [ + ]  [↺]
        float row1Y = panelRect.top + 8f * density;
        float btnSz = 30f * density;
        minusRect.set(panelRect.left + pad, row1Y, panelRect.left + pad + btnSz, row1Y + btnSz);
        resetRect.set(panelRect.right - pad - btnSz, row1Y, panelRect.right - pad, row1Y + btnSz);
        plusRect.set(resetRect.left - gap - btnSz, row1Y, resetRect.left - gap, row1Y + btnSz);

        // Row 2: [⤢ Phóng to / ⤡ Thu gọn]  [⇄ Đổi app]  [×]
        float row2Y = row1Y + btnSz + 8f * density;
        float actH = 30f * density;
        closeRect.set(panelRect.right - pad - btnSz, row2Y, panelRect.right - pad, row2Y + actH);
        float availW = (closeRect.left - gap) - (panelRect.left + pad);
        float swapW = Math.min(82f * density, availW * 0.46f);
        float expW = Math.max(60f * density, availW - swapW - gap);
        expandRect.set(panelRect.left + pad, row2Y, panelRect.left + pad + expW, row2Y + actH);
        swapRect.set(expandRect.right + gap, row2Y, expandRect.right + gap + swapW, row2Y + actH);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0 || h <= 0) return;

        layoutParts(w);
        Paint.FontMetrics fm = textPaint.getFontMetrics();
        Paint.FontMetrics afm = actionTextPaint.getFontMetrics();

        // Top-center "..." pill synced with reference image (deep near-black fill + crisp thin grey rim + tight white dots)
        float dr = 12f * density;
        bgPaint.setColor(pressedId == 0 ? 0xE62563EB : (menuOpen ? 0xEB0284C7 : 0xEB050508));
        canvas.drawRoundRect(dotsRect, dr, dr, bgPaint);
        borderPaint.setStrokeWidth(Math.max(1f, 1.0f * density));
        borderPaint.setColor(menuOpen ? 0x9938BDF8 : 0x809CA3AF);
        canvas.drawRoundRect(dotsRect, dr, dr, borderPaint);

        // 3 centered tight white dots matching reference MoreHoriz pill
        float dotR = 1.45f * density;
        bgPaint.setColor(0xFFFFFFFF);
        float cy = dotsRect.centerY();
        float cx = dotsRect.centerX();
        canvas.drawCircle(cx - 4.3f * density, cy, dotR, bgPaint);
        canvas.drawCircle(cx, cy, dotR, bgPaint);
        canvas.drawCircle(cx + 4.3f * density, cy, dotR, bgPaint);

        if (!menuOpen) return;

        // Popup card
        float pr = 14f * density;
        bgPaint.setColor(0xF2141B29);
        canvas.drawRoundRect(panelRect, pr, pr, bgPaint);
        borderPaint.setColor(0x4DFFFFFF);
        canvas.drawRoundRect(panelRect, pr, pr, borderPaint);

        // Row 1: Zoom controls
        drawPillBtn(canvas, minusRect, "\u2212", pressedId == 1 ? 0xFF2563EB : 0x38FFFFFF, textPaint, fm);

        float pctCx = (minusRect.right + plusRect.left) * 0.5f;
        float pctBase = minusRect.centerY() - (fm.ascent + fm.descent) * 0.5f;
        canvas.drawText(zoomPct + "%", pctCx, pctBase, textPaint);

        drawPillBtn(canvas, plusRect, "+", pressedId == 2 ? 0xFF2563EB : 0x38FFFFFF, textPaint, fm);
        drawPillBtn(canvas, resetRect, "\u21BA", pressedId == 3 ? 0xFF0284C7 : 0x2EFFFFFF, textPaint, fm);

        // Row 2: [⤢ Phóng to / ⤡ Thu gọn] [⇄ Đổi app] [×]
        String expLabel = expanded ? "\u2921 Thu g\u1ECDn" : "\u2922 Ph\u00F3ng to";
        int expBg = pressedId == 5 ? 0xFF2563EB : (expanded ? 0xCC0284C7 : 0x38FFFFFF);
        drawPillBtn(canvas, expandRect, expLabel, expBg, actionTextPaint, afm);

        int swapBg = pressedId == 6 ? 0xFF2563EB : 0x38FFFFFF;
        drawPillBtn(canvas, swapRect, "\u21C4 \u0110\u1ED5i app", swapBg, actionTextPaint, afm);

        drawPillBtn(canvas, closeRect, "\u00D7", pressedId == 4 ? 0xFFDC2626 : 0x40EF4444, textPaint, fm);
    }

    private void drawPillBtn(Canvas c, RectF r, String label, int bg, Paint tp, Paint.FontMetrics fm) {
        btnPaint.setColor(bg);
        float rad = r.height() * 0.5f;
        c.drawRoundRect(r, rad, rad, btnPaint);
        float base = r.centerY() - (fm.ascent + fm.descent) * 0.5f;
        c.drawText(label, r.centerX(), base, tp);
    }

    private int hitTest(float x, float y) {
        float pad = 4f * density;
        if (containsPad(dotsRect, x, y, pad)) return 0;
        if (!menuOpen) return -1;
        if (containsPad(minusRect, x, y, pad)) return 1;
        if (containsPad(plusRect, x, y, pad)) return 2;
        if (containsPad(resetRect, x, y, pad)) return 3;
        if (containsPad(closeRect, x, y, pad)) return 4;
        if (containsPad(expandRect, x, y, pad)) return 5;
        if (containsPad(swapRect, x, y, pad)) return 6;
        if (containsPad(panelRect, x, y, pad)) return 99;
        return -1;
    }

    private static boolean containsPad(RectF r, float x, float y, float pad) {
        return x >= r.left - pad && x <= r.right + pad && y >= r.top - pad && y <= r.bottom + pad;
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        layoutParts(getWidth());
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            touchingOverlay = hitTest(event.getX(), event.getY()) >= 0;
            if (!touchingOverlay) return false;
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(true);
            super.dispatchTouchEvent(event);
            return true;
        }
        if (!touchingOverlay) return false;
        ViewParent p = getParent();
        if (p != null) p.requestDisallowInterceptTouchEvent(true);
        super.dispatchTouchEvent(event);
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            touchingOverlay = false;
            if (p != null) p.requestDisallowInterceptTouchEvent(false);
        }
        return true;
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        layoutParts(getWidth());
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            int hit = hitTest(event.getX(), event.getY());
            if (hit >= 0) {
                pressedId = hit;
                invalidate();
                return true;
            }
            return false;
        } else if (action == MotionEvent.ACTION_MOVE) {
            return pressedId >= 0 || touchingOverlay;
        } else if (action == MotionEvent.ACTION_UP) {
            int prev = pressedId;
            pressedId = -1;
            int hit = hitTest(event.getX(), event.getY());
            if (prev >= 0 && hit == prev) {
                if (prev == 0) {
                    VauPlayVip3State.toggleMapZoomMenu();
                } else if (prev == 1) {
                    VauPlayVip3State.adjustMapZoomPct(-10);
                } else if (prev == 2) {
                    VauPlayVip3State.adjustMapZoomPct(10);
                } else if (prev == 3) {
                    VauPlayVip3State.resetMapZoomPct();
                } else if (prev == 4) {
                    VauPlayVip3State.closeMapZoomMenu();
                } else if (prev == 5) {
                    VauPlayVip3State.toggleExpandFrame(2);
                    VauPlayVip3State.closeMapZoomMenu();
                } else if (prev == 6) {
                    VauPlayVip3State.closeMapZoomMenu();
                    VauPlayVip3State.triggerChangeApp();
                }
                syncState(VauPlayVip3State.isMapZoomMenuOpen(), VauPlayVip3State.getMapZoomPct(), VauPlayVip3State.getExpandedFrame() == 2);
                return true;
            }
            invalidate();
            return prev >= 0;
        } else if (action == MotionEvent.ACTION_CANCEL) {
            pressedId = -1;
            invalidate();
            return true;
        }
        return touchingOverlay;
    }
}
