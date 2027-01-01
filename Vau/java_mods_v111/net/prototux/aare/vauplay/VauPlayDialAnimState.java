package net.prototux.aare.vauplay;

import android.animation.ValueAnimator;
import android.os.Handler;
import android.os.Looper;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.Interpolator;

import androidx.compose.runtime.MutableState;
import androidx.compose.runtime.SnapshotStateKt;

import net.prototux.aare.ui.car.CarUiState;

/**
 * Smooth ~280ms shrink/grow animation controller for BOTH dials (Speedometer + Navigation Gauge)
 * when switching between Map mode (0f) and YouTube/Video mode (1f).
 * Drives a Compose MutableState<Float> with FastOutSlowIn-compatible cubic bezier / interpolator
 * so touch bounds and Compose container sizes shrink together without invisible blockers.
 */
public final class VauPlayDialAnimState {

    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static MutableState<Float> sFractionState = null;
    private static volatile boolean sTargetVideo = false;
    private static volatile float sCurrentFraction = 0f;
    private static ValueAnimator sAnimator = null;

    // Standard Material FastOutSlowIn cubic bezier approximation (PathInterpolator if available)
    private static final Interpolator FAST_OUT_SLOW_IN = createFastOutSlowIn();

    private VauPlayDialAnimState() {}

    private static Interpolator createFastOutSlowIn() {
        try {
            return new android.view.animation.PathInterpolator(0.4f, 0f, 0.2f, 1f);
        } catch (Throwable ignored) {
            return new DecelerateInterpolator();
        }
    }

    public static synchronized MutableState<Float> ensureState() {
        if (sFractionState == null) {
            sFractionState = SnapshotStateKt.mutableStateOf$default(Float.valueOf(sCurrentFraction), null, 2, null);
        }
        return sFractionState;
    }

    public static boolean isVideoMode(CarUiState state) {
        if (state == null) return false;
        try {
            String mainPkg = state.getDashboardNavPkg();
            if (VauPlayVip3State.isYoutubePkg(mainPkg)) return true;
        } catch (Throwable ignored) {
        }
        try {
            if (VauPlayVip3State.getMapHudYoutubePkg() != null && VauPlayVip3State.isMapHudYoutubeLarge()) {
                return true;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    public static float syncAndGetFraction(CarUiState state) {
        MutableState<Float> st = ensureState();
        final boolean wantVideo = isVideoMode(state);
        if (wantVideo != sTargetVideo) {
            sTargetVideo = wantVideo;
            UI.post(new Runnable() {
                @Override public void run() { animateTo(wantVideo ? 1f : 0f); }
            });
        }
        Float val = st.getValue();
        float f = val != null ? val.floatValue() : sCurrentFraction;
        VauPlayDualDialSpeedBadgeView.setDialScale(innerScale(f));
        return f;
    }

    private static void animateTo(final float target) {
        if (sAnimator != null) {
            try { sAnimator.cancel(); } catch (Throwable ignored) {}
        }
        final float start = sCurrentFraction;
        if (Math.abs(target - start) < 0.005f) {
            applyFraction(target);
            return;
        }
        ValueAnimator va = ValueAnimator.ofFloat(start, target);
        va.setDuration(280L);
        va.setInterpolator(FAST_OUT_SLOW_IN);
        va.addUpdateListener(new ValueAnimator.AnimatorUpdateListener() {
            @Override public void onAnimationUpdate(ValueAnimator animation) {
                float v = (Float) animation.getAnimatedValue();
                applyFraction(v);
            }
        });
        sAnimator = va;
        va.start();
    }

    private static void applyFraction(float f) {
        sCurrentFraction = f;
        VauPlayDualDialSpeedBadgeView.setDialScale(innerScale(f));
        MutableState<Float> st = ensureState();
        try {
            st.setValue(Float.valueOf(f));
        } catch (Throwable ignored) {
        }
    }

    /** Size in dp for both dials: enlarged slightly in Map mode (1.14x, clamped to fit cleanly), compact in YouTube mode. */
    public static float dialSizeDp(float fullDialDp, float animFrac) {
        float t = clamp01(animFrac);
        float mapSize = fullDialDp * 1.14f;
        float videoSize = fullDialDp * 0.60f;
        return mapSize + (videoSize - mapSize) * t;
    }

    /** Font/spacing scale factor inside DualSpeedDial (1.14f .. 0.60f). */
    public static float innerScale(float animFrac) {
        float t = clamp01(animFrac);
        return 1.14f + (0.60f - 1.14f) * t;
    }

    /** Left margin in dp for SpeedDial: 14dp -> 10dp when shrunk to bottom-left corner. */
    public static float leftMarginDp(float animFrac) {
        float t = clamp01(animFrac);
        return 14f + (10f - 14f) * t;
    }

    /** Right margin in dp for NavGauge: symmetric with Left SpeedDial (14dp -> 10dp). */
    public static float rightMarginDp(float animFrac) {
        float t = clamp01(animFrac);
        return 14f + (10f - 14f) * t;
    }

    /** Top Y offset in dp inside BoxWithConstraints: centered vertically in Map -> bottom corner in YouTube. */
    public static float topOffsetDp(float boxHeightDp, float fullDialDp, float animFrac) {
        float t = clamp01(animFrac);
        float mapSize = fullDialDp * 1.14f;
        float centerY = Math.max(40f, (boxHeightDp - mapSize) * 0.5f + 2f);
        float curSize = dialSizeDp(fullDialDp, t);
        float bottomY = Math.max(40f, boxHeightDp - curSize - 6f);
        return centerY + (bottomY - centerY) * t;
    }

    private static float clamp01(float v) {
        return v < 0f ? 0f : (v > 1f ? 1f : v);
    }
}
