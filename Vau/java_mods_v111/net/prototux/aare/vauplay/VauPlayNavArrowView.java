package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.view.View;

import java.lang.reflect.Method;
import java.text.Normalizer;
import java.util.List;
import java.util.Locale;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Turn-by-turn Maneuver Arrow View for DualNavDial:
 * Renders sharp left / right / U-turn / slight-left / slight-right / roundabout / straight
 * arrows parsed from PhoneGuidance or Trip.Steps.Maneuver (with real notification Bitmap fallback).
 */
public final class VauPlayNavArrowView extends View {
    public static final int DIR_STRAIGHT = 0;
    public static final int DIR_LEFT = 1;
    public static final int DIR_RIGHT = 2;
    public static final int DIR_SLIGHT_LEFT = 3;
    public static final int DIR_SLIGHT_RIGHT = 4;
    public static final int DIR_UTURN = 5;
    public static final int DIR_ROUNDABOUT = 6;
    public static final int DIR_BITMAP = 7;

    private int mDir = DIR_STRAIGHT;
    private Bitmap mArrowBmp = null;
    private final int mDp;
    private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mBmpPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Path mPath = new Path();
    private final RectF mOval = new RectF();
    private final Matrix mMat = new Matrix();

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayNavArrowView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(final CarUiState state) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlayNavArrowView) {
                    ((VauPlayNavArrowView) view).bind(state);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayNavArrowView(Context context) {
        super(context);
        mDp = Math.max(1, Math.round(context.getResources().getDisplayMetrics().density));
        setClickable(false);
        setFocusable(false);
        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setStrokeCap(Paint.Cap.ROUND);
        mPaint.setStrokeJoin(Paint.Join.ROUND);
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int s = Math.max(1, 30 * mDp);
        setMeasuredDimension(resolveSize(s, widthMeasureSpec), resolveSize(s, heightMeasureSpec));
    }

    public static int resolveDirection(CarUiState state, Bitmap[] outBmp) {
        int nextDir = DIR_STRAIGHT;
        Bitmap nextBmp = null;

        if (state != null) {
            StringBuilder cueSb = new StringBuilder();
            // 1) Try PhoneGuidance (Google Maps / Waze / Vietmap active notification)
            try {
                Method mPg = state.getClass().getMethod("getPhoneGuidance");
                Object pg = mPg.invoke(state);
                if (pg != null) {
                    appendReflect(cueSb, pg, "getInstruction");
                    appendReflect(cueSb, pg, "getPrimary");
                    appendReflect(cueSb, pg, "getSecondary");
                    try {
                        Object b = pg.getClass().getMethod("getArrow").invoke(pg);
                        if (b instanceof Bitmap && !((Bitmap) b).isRecycled()) {
                            nextBmp = (Bitmap) b;
                        }
                    } catch (Throwable ignored) {
                    }
                }
            } catch (Throwable ignored) {
            }

            // 2) Try Android Auto CarApp Trip Maneuver
            if (cueSb.length() == 0) {
                try {
                    Object trip = state.getClass().getMethod("getTrip").invoke(state);
                    if (trip != null) {
                        Object stepsObj = trip.getClass().getMethod("getSteps").invoke(trip);
                        if (stepsObj instanceof List && !((List<?>) stepsObj).isEmpty()) {
                            Object step0 = ((List<?>) stepsObj).get(0);
                            if (step0 != null) {
                                Object cue = step0.getClass().getMethod("getCue").invoke(step0);
                                if (cue != null) cueSb.append(cue.toString()).append(' ');
                                Object man = step0.getClass().getMethod("getManeuver").invoke(step0);
                                if (man != null) {
                                    Object typeObj = man.getClass().getMethod("getType").invoke(man);
                                    if (typeObj instanceof Integer) {
                                        nextDir = mapManeuverType((Integer) typeObj);
                                    }
                                }
                            }
                        }
                    }
                } catch (Throwable ignored) {
                }
            }

            String textDir = normalize(cueSb.toString());
            if (!textDir.isEmpty()) {
                int parsed = parseDirectionFromText(textDir);
                if (parsed != -1) {
                    nextDir = parsed;
                } else if (nextBmp != null) {
                    nextDir = DIR_BITMAP;
                }
            } else if (nextBmp != null) {
                nextDir = DIR_BITMAP;
            }
        }
        if (outBmp != null && outBmp.length > 0) {
            outBmp[0] = nextBmp;
        }
        return nextDir;
    }

    public void bind(CarUiState state) {
        Bitmap[] bmpOut = new Bitmap[1];
        int nextDir = resolveDirection(state, bmpOut);
        Bitmap nextBmp = bmpOut[0];
        if (mDir != nextDir || mArrowBmp != nextBmp) {
            mDir = nextDir;
            mArrowBmp = nextBmp;
            invalidate();
        }
    }

    public static void drawDirectionGlyph(Canvas c, float x0, float y0, float w, float h,
                                          int dir, Bitmap bmp, int stemColor, int headColor,
                                          Paint paint, Path path, RectF oval, Matrix mat) {
        if (w <= 4f || h <= 4f) return;
        if (dir == DIR_BITMAP && bmp != null && !bmp.isRecycled()) {
            float pad = w * 0.12f;
            float dstW = w - 2f * pad;
            float dstH = h - 2f * pad;
            float sc = Math.min(dstW / bmp.getWidth(), dstH / bmp.getHeight());
            mat.reset();
            mat.setScale(sc, sc);
            mat.postTranslate(
                    x0 + (w - bmp.getWidth() * sc) * 0.5f,
                    y0 + (h - bmp.getHeight() * sc) * 0.5f
            );
            paint.setFilterBitmap(true);
            c.drawBitmap(bmp, mat, paint);
            return;
        }

        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setColor(stemColor);
        paint.setStrokeWidth(Math.max(2.2f, Math.min(w, h) * 0.125f));
        path.reset();

        float cx = x0 + w * 0.5f;
        float cy = y0 + h * 0.5f;
        float u = Math.min(w, h);

        switch (dir) {
            case DIR_LEFT:
                path.moveTo(cx + u * 0.16f, y0 + h * 0.80f);
                path.lineTo(cx + u * 0.16f, y0 + h * 0.38f);
                path.quadTo(cx + u * 0.16f, y0 + h * 0.30f, cx + u * 0.08f, y0 + h * 0.30f);
                path.lineTo(x0 + w * 0.22f, y0 + h * 0.30f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, x0 + w * 0.20f, y0 + h * 0.30f, -1f, 0f, u * 0.17f, paint, headColor, stemColor);
                break;

            case DIR_RIGHT:
                path.moveTo(cx - u * 0.16f, y0 + h * 0.80f);
                path.lineTo(cx - u * 0.16f, y0 + h * 0.38f);
                path.quadTo(cx - u * 0.16f, y0 + h * 0.30f, cx - u * 0.08f, y0 + h * 0.30f);
                path.lineTo(x0 + w * 0.78f, y0 + h * 0.30f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, x0 + w * 0.80f, y0 + h * 0.30f, 1f, 0f, u * 0.17f, paint, headColor, stemColor);
                break;

            case DIR_SLIGHT_LEFT:
                path.moveTo(cx + u * 0.12f, y0 + h * 0.82f);
                path.lineTo(cx + u * 0.12f, y0 + h * 0.52f);
                path.lineTo(x0 + w * 0.26f, y0 + h * 0.24f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, x0 + w * 0.25f, y0 + h * 0.23f, -0.68f, -0.73f, u * 0.16f, paint, headColor, stemColor);
                break;

            case DIR_SLIGHT_RIGHT:
                path.moveTo(cx - u * 0.12f, y0 + h * 0.82f);
                path.lineTo(cx - u * 0.12f, y0 + h * 0.52f);
                path.lineTo(x0 + w * 0.74f, y0 + h * 0.24f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, x0 + w * 0.75f, y0 + h * 0.23f, 0.68f, -0.73f, u * 0.16f, paint, headColor, stemColor);
                break;

            case DIR_UTURN:
                path.moveTo(cx + u * 0.18f, y0 + h * 0.80f);
                path.lineTo(cx + u * 0.18f, y0 + h * 0.40f);
                oval.set(cx - u * 0.18f, y0 + h * 0.20f, cx + u * 0.18f, y0 + h * 0.56f);
                path.arcTo(oval, 0f, -180f, false);
                path.lineTo(cx - u * 0.18f, y0 + h * 0.74f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, cx - u * 0.18f, y0 + h * 0.76f, 0f, 1f, u * 0.16f, paint, headColor, stemColor);
                break;

            case DIR_ROUNDABOUT:
                c.drawCircle(cx, cy + u * 0.04f, u * 0.20f, paint);
                path.moveTo(cx, y0 + h * 0.84f);
                path.lineTo(cx, cy + u * 0.24f);
                path.moveTo(cx, cy - u * 0.16f);
                path.lineTo(cx, y0 + h * 0.18f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, cx, y0 + h * 0.18f, 0f, -1f, u * 0.15f, paint, headColor, stemColor);
                break;

            case DIR_STRAIGHT:
            default:
                path.moveTo(cx, y0 + h * 0.82f);
                path.lineTo(cx, y0 + h * 0.22f);
                c.drawPath(path, paint);
                drawStaticArrowHead(c, cx, y0 + h * 0.20f, 0f, -1f, u * 0.18f, paint, headColor, stemColor);
                break;
        }
    }

    private static void drawStaticArrowHead(Canvas c, float tipX, float tipY, float dx, float dy,
                                            float size, Paint paint, int headColor, int stemColor) {
        float len = (float) Math.hypot(dx, dy);
        if (len <= 0.001f) return;
        dx /= len;
        dy /= len;
        float px = -dy;
        float py = dx;
        Path head = new Path();
        head.moveTo(tipX - dx * size + px * size * 0.85f, tipY - dy * size + py * size * 0.85f);
        head.lineTo(tipX, tipY);
        head.lineTo(tipX - dx * size - px * size * 0.85f, tipY - dy * size - py * size * 0.85f);
        paint.setColor(headColor);
        c.drawPath(head, paint);
        paint.setColor(stemColor);
    }

    private static void appendReflect(StringBuilder sb, Object obj, String method) {
        try {
            Object v = obj.getClass().getMethod(method).invoke(obj);
            if (v instanceof String && !((String) v).isEmpty()) {
                sb.append((String) v).append(' ');
            }
        } catch (Throwable ignored) {
        }
    }

    public static int mapManeuverType(int type) {
        // androidx.car.app.navigation.model.Maneuver TYPE constants
        switch (type) {
            case 3: // TYPE_TURN_SLIGHT_LEFT
            case 11: // TYPE_KEEP_LEFT
            case 17: // TYPE_FORK_LEFT
            case 22: // TYPE_OFF_RAMP_SLIGHT_LEFT
                return DIR_SLIGHT_LEFT;
            case 4: // TYPE_TURN_SLIGHT_RIGHT
            case 12: // TYPE_KEEP_RIGHT
            case 18: // TYPE_FORK_RIGHT
            case 23: // TYPE_OFF_RAMP_SLIGHT_RIGHT
                return DIR_SLIGHT_RIGHT;
            case 5: // TYPE_TURN_NORMAL_LEFT
            case 7: // TYPE_TURN_SHARP_LEFT
            case 24: // TYPE_OFF_RAMP_NORMAL_LEFT
            case 27: // TYPE_ON_RAMP_NORMAL_LEFT
                return DIR_LEFT;
            case 6: // TYPE_TURN_NORMAL_RIGHT
            case 8: // TYPE_TURN_SHARP_RIGHT
            case 25: // TYPE_OFF_RAMP_NORMAL_RIGHT
            case 28: // TYPE_ON_RAMP_NORMAL_RIGHT
                return DIR_RIGHT;
            case 9: // TYPE_U_TURN_LEFT
            case 10: // TYPE_U_TURN_RIGHT
                return DIR_UTURN;
            case 32: // TYPE_ROUNDABOUT_ENTER_AND_EXIT_CW
            case 34: // TYPE_ROUNDABOUT_ENTER_AND_EXIT_CCW
            case 36: // TYPE_ROUNDABOUT_ENTER_CW
            case 37: // TYPE_ROUNDABOUT_ENTER_CCW
                return DIR_ROUNDABOUT;
            default:
                return DIR_STRAIGHT;
        }
    }

    public static int parseDirectionFromText(String q) {
        if (containsAny(q, "quay dau", "vong lai", "u turn", "uturn")) {
            return DIR_UTURN;
        }
        if (containsAny(q, "vong xuyen", "bung binh", "roundabout", "rotary")) {
            return DIR_ROUNDABOUT;
        }
        if (containsAny(q, "chech trai", "chech sang trai", "di ve ben trai", "lan trai", "slight left", "keep left", "bear left")) {
            return DIR_SLIGHT_LEFT;
        }
        if (containsAny(q, "chech phai", "chech sang phai", "di ve ben phai", "lan phai", "slight right", "keep right", "bear right")) {
            return DIR_SLIGHT_RIGHT;
        }
        if (containsAny(q, "re trai", "queo trai", "ngoat trai", "sang trai", "ben trai", "turn left", "sharp left", "left onto", "left toward")) {
            return DIR_LEFT;
        }
        if (containsAny(q, "re phai", "queo phai", "ngoat phai", "sang phai", "ben phai", "turn right", "sharp right", "right onto", "right toward")) {
            return DIR_RIGHT;
        }
        if (containsAny(q, "di thang", "ve huong", "tiep tuc", "continue", "straight", "head ")) {
            return DIR_STRAIGHT;
        }
        return -1;
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float w = getWidth();
        float h = getHeight();
        if (w <= 4f || h <= 4f) return;

        if (mDir == DIR_BITMAP && mArrowBmp != null && !mArrowBmp.isRecycled()) {
            float pad = w * 0.12f;
            float dstW = w - 2f * pad;
            float dstH = h - 2f * pad;
            float sc = Math.min(dstW / mArrowBmp.getWidth(), dstH / mArrowBmp.getHeight());
            mMat.reset();
            mMat.setScale(sc, sc);
            mMat.postTranslate(
                    (w - mArrowBmp.getWidth() * sc) * 0.5f,
                    (h - mArrowBmp.getHeight() * sc) * 0.5f
            );
            c.drawBitmap(mArrowBmp, mMat, mBmpPaint);
            return;
        }

        mPaint.setStyle(Paint.Style.STROKE);
        mPaint.setColor(0xFF38BDF8);
        mPaint.setStrokeWidth(Math.max(2.6f, w * 0.125f));
        mPath.reset();

        float cx = w * 0.5f;
        float cy = h * 0.5f;
        float u = Math.min(w, h);

        switch (mDir) {
            case DIR_LEFT:
                // Vertical stem up then 90deg left turn with arrowhead
                mPath.moveTo(cx + u * 0.16f, h * 0.80f);
                mPath.lineTo(cx + u * 0.16f, h * 0.38f);
                mPath.quadTo(cx + u * 0.16f, h * 0.30f, cx + u * 0.08f, h * 0.30f);
                mPath.lineTo(w * 0.22f, h * 0.30f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, w * 0.20f, h * 0.30f, -1f, 0f, u * 0.17f);
                break;

            case DIR_RIGHT:
                mPath.moveTo(cx - u * 0.16f, h * 0.80f);
                mPath.lineTo(cx - u * 0.16f, h * 0.38f);
                mPath.quadTo(cx - u * 0.16f, h * 0.30f, cx - u * 0.08f, h * 0.30f);
                mPath.lineTo(w * 0.78f, h * 0.30f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, w * 0.80f, h * 0.30f, 1f, 0f, u * 0.17f);
                break;

            case DIR_SLIGHT_LEFT:
                mPath.moveTo(cx + u * 0.12f, h * 0.82f);
                mPath.lineTo(cx + u * 0.12f, h * 0.52f);
                mPath.lineTo(w * 0.26f, h * 0.24f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, w * 0.25f, h * 0.23f, -0.68f, -0.73f, u * 0.16f);
                break;

            case DIR_SLIGHT_RIGHT:
                mPath.moveTo(cx - u * 0.12f, h * 0.82f);
                mPath.lineTo(cx - u * 0.12f, h * 0.52f);
                mPath.lineTo(w * 0.74f, h * 0.24f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, w * 0.75f, h * 0.23f, 0.68f, -0.73f, u * 0.16f);
                break;

            case DIR_UTURN:
                // Classic U-turn loop (up -> arc left -> down arrow)
                mPath.moveTo(cx + u * 0.18f, h * 0.80f);
                mPath.lineTo(cx + u * 0.18f, h * 0.40f);
                mOval.set(cx - u * 0.18f, h * 0.20f, cx + u * 0.18f, h * 0.56f);
                mPath.arcTo(mOval, 0f, -180f, false);
                mPath.lineTo(cx - u * 0.18f, h * 0.74f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, cx - u * 0.18f, h * 0.76f, 0f, 1f, u * 0.16f);
                break;

            case DIR_ROUNDABOUT:
                mPaint.setColor(0xFF38BDF8);
                c.drawCircle(cx, cy + u * 0.04f, u * 0.20f, mPaint);
                mPath.moveTo(cx, h * 0.84f);
                mPath.lineTo(cx, cy + u * 0.24f);
                mPath.moveTo(cx, cy - u * 0.16f);
                mPath.lineTo(cx, h * 0.18f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, cx, h * 0.18f, 0f, -1f, u * 0.15f);
                break;

            case DIR_STRAIGHT:
            default:
                mPaint.setColor(0xFF38BDF8);
                mPath.moveTo(cx, h * 0.82f);
                mPath.lineTo(cx, h * 0.22f);
                c.drawPath(mPath, mPaint);
                drawArrowHead(c, cx, h * 0.20f, 0f, -1f, u * 0.18f);
                break;
        }
    }

    private void drawArrowHead(Canvas c, float tipX, float tipY, float dx, float dy, float size) {
        // Normalize (dx, dy)
        float len = (float) Math.hypot(dx, dy);
        if (len <= 0.001f) return;
        dx /= len;
        dy /= len;
        float px = -dy;
        float py = dx;
        Path head = new Path();
        head.moveTo(tipX - dx * size + px * size * 0.85f, tipY - dy * size + py * size * 0.85f);
        head.lineTo(tipX, tipY);
        head.lineTo(tipX - dx * size - px * size * 0.85f, tipY - dy * size - py * size * 0.85f);
        mPaint.setColor(Color.WHITE);
        c.drawPath(head, mPaint);
        mPaint.setColor(0xFF38BDF8);
    }

    private static boolean containsAny(String hay, String... needles) {
        for (String n : needles) {
            if (hay.contains(n)) return true;
        }
        return false;
    }

    private static String normalize(String input) {
        if (input == null) return "";
        String lower = input.toLowerCase(Locale.ROOT).trim();
        String nfd = Normalizer.normalize(lower, Normalizer.Form.NFD);
        return nfd.replaceAll("\\p{InCombiningDiacriticalMarks}+", "")
                .replace('\u0111', 'd')
                .replaceAll("[^a-z0-9\\s]", " ")
                .replaceAll("\\s+", " ")
                .trim();
    }
}
