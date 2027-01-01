package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Compact bottom-center Destination Search Pill ("Tìm điểm đến" + search + mic icon)
 * displayed above the bottom dock on Map Dashboard without overlapping the car puck or dock.
 */
public final class VauPlayDestSearchPillView extends View {

    private final float mDp;
    private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mTextPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF mRect = new RectF();
    private final RectF mMicOval = new RectF();
    private final Path mPath = new Path();
    private final Typeface mMedTf = Typeface.create("sans-serif-medium", Typeface.NORMAL);

    private String mActiveQuery = "";

    private final Runnable mListener = new Runnable() {
        @Override public void run() { refreshQuery(); }
    };

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override public View invoke(Context ctx) { return new VauPlayDestSearchPillView(ctx); }
    };

    public static Function1<Context, View> factory() { return FACTORY; }

    public static Function1<View, Unit> updaterFor(final CarUiState state) {
        return new Function1<View, Unit>() {
            @Override public Unit invoke(View v) {
                if (v instanceof VauPlayDestSearchPillView) {
                    ((VauPlayDestSearchPillView) v).bind(state);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayDestSearchPillView(Context ctx) {
        super(ctx);
        mDp = ctx != null ? ctx.getResources().getDisplayMetrics().density : 2.0f;
        setClickable(true);
        setFocusable(false);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        VauPlayNavDataStore.addListener(mListener);
        refreshQuery();
    }

    @Override
    protected void onDetachedFromWindow() {
        VauPlayNavDataStore.removeListener(mListener);
        super.onDetachedFromWindow();
    }

    public void bind(CarUiState state) {
        refreshQuery();
    }

    private void refreshQuery() {
        VauPlayNavDataStore.NavSnapshot snap = VauPlayNavDataStore.extract(getContext(), null);
        String next = (snap.active && snap.activeQuery != null && !snap.activeQuery.isEmpty()) ? snap.activeQuery : "";
        if (!next.equals(mActiveQuery)) {
            mActiveQuery = next;
            invalidate();
        }
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int w = Math.round(230f * mDp);
        int h = Math.round(38f * mDp);
        setMeasuredDimension(resolveSize(w, widthMeasureSpec), resolveSize(h, heightMeasureSpec));
    }

    @Override
    public boolean onTouchEvent(MotionEvent ev) {
        if (ev.getActionMasked() == MotionEvent.ACTION_DOWN) return true;
        if (ev.getActionMasked() == MotionEvent.ACTION_UP) {
            float x = ev.getX();
            float w = getWidth();
            boolean hitMic = x >= (w - 42f * mDp);
            VauPlayDestSearchOverlay.show(this, getContext(), hitMic);
            return true;
        }
        return super.onTouchEvent(ev);
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float w = getWidth();
        float h = getHeight();
        if (w <= 4f || h <= 4f) return;

        float r = h * 0.5f;
        mRect.set(mDp, mDp, w - mDp, h - mDp);

        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(0xD40F172A);
        c.drawRoundRect(mRect, r, r, mPaint);

        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(Math.max(1f, 1.1f * mDp));
        mPaint.setColor(0x5293C5FD);
        c.drawRoundRect(mRect, r, r, mPaint);

        // Left magnifying glass icon
        float scx = 19f * mDp;
        float scy = h * 0.48f;
        float sr = 5.2f * mDp;
        mPaint.setColor(0xFF93C5FD);
        mPaint.setStrokeWidth(Math.max(1.5f, 1.7f * mDp));
        mPaint.setStrokeCap(Paint.Cap.ROUND);
        c.drawCircle(scx, scy, sr, mPaint);
        c.drawLine(scx + sr * 0.72f, scy + sr * 0.72f, scx + sr * 1.45f, scy + sr * 1.45f, mPaint);

        // Label
        mTextPaint.setTypeface(mMedTf);
        mTextPaint.setTextSize(12.8f * mDp);
        mTextPaint.setColor(mActiveQuery.isEmpty() ? 0xFFE2E8F0 : Color.WHITE);
        String label = mActiveQuery.isEmpty() ? "Tìm điểm đến" : mActiveQuery;
        float maxTextW = w - 76f * mDp;
        String ellipsized = android.text.TextUtils.ellipsize(
                label,
                new android.text.TextPaint(mTextPaint),
                Math.max(20f, maxTextW),
                android.text.TextUtils.TruncateAt.END
        ).toString();
        mTextPaint.setTextAlign(Paint.Align.LEFT);
        c.drawText(ellipsized, 34f * mDp, h * 0.5f + mTextPaint.getTextSize() * 0.35f, mTextPaint);

        // Divider + Right Mic Circle
        float divX = w - 38f * mDp;
        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(mDp);
        mPaint.setColor(0x28FFFFFF);
        c.drawLine(divX, 9f * mDp, divX, h - 9f * mDp, mPaint);

        float mcx = w - 19f * mDp;
        float mcy = h * 0.5f;
        mPaint.setStyle(Paint.Style.FILL);
        mPaint.setColor(0x3638BDF8);
        c.drawCircle(mcx, mcy, 12.5f * mDp, mPaint);

        // Crisp mic glyph
        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeWidth(Math.max(1.4f, 1.5f * mDp));
        mPaint.setColor(0xFF38BDF8);
        mMicOval.set(mcx - 2.6f * mDp, mcy - 5.5f * mDp, mcx + 2.6f * mDp, mcy + 1.2f * mDp);
        c.drawRoundRect(mMicOval, 2.6f * mDp, 2.6f * mDp, mPaint);
        mMicOval.set(mcx - 5.0f * mDp, mcy - 3.0f * mDp, mcx + 5.0f * mDp, mcy + 3.8f * mDp);
        c.drawArc(mMicOval, 0f, 180f, false, mPaint);
        c.drawLine(mcx, mcy + 3.8f * mDp, mcx, mcy + 6.4f * mDp, mPaint);
        c.drawLine(mcx - 3f * mDp, mcy + 6.4f * mDp, mcx + 3f * mDp, mcy + 6.4f * mDp, mPaint);
    }
}
