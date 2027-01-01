package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.SurfaceTexture;
import android.os.SystemClock;
import android.util.DisplayMetrics;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.widget.Toast;

import androidx.compose.runtime.MutableState;
import androidx.compose.runtime.SnapshotStateKt;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;

import net.prototux.aare.launch.AppLauncher;

/**
 * Persistent Compose-backed UI state for VIP 3 dashboard (v1.1.22):
 * - Auto portrait vs landscape split ratio
 * - Swipe up/down collapsible bottom dock (58dp above dock when shown, 0dp when hidden)
 * - Expand/collapse arrow state (0 = split, 1 = Car fullscreen, 2 = Map fullscreen)
 * - Two-finger pinch-to-zoom & pan on Frame 2 (Map) without stealing 1-finger map drags/taps
 */
public final class VauPlayVip3State {
    public static final String PREFS_NAME = "vauplay_vip3_prefs";
    public static final String KEY_CAR_FRACTION = "car_fraction";
    public static final String KEY_CAR_FRACTION_PORT = "car_fraction_port";
    public static final String KEY_DOCK_VISIBLE = "dock_visible";
    public static final String KEY_MAP_ZOOM_PCT = "map_zoom_pct_v2";

    public static final int MIN_MAP_ZOOM_PCT = 50;
    public static final int MAX_MAP_ZOOM_PCT = 160;
    public static final int DEFAULT_MAP_ZOOM_PCT = 50;

    public static final float DEFAULT_CAR_FRACTION_LAND = 0.42f;
    public static final float DEFAULT_CAR_FRACTION_PORT = 0.30f;
    public static final float MIN_CAR_FRACTION = 0.22f;
    public static final float MAX_CAR_FRACTION = 0.72f;

    public static final float MIN_MAP_SCALE = 1.0f;
    public static final float MAX_MAP_SCALE = 3.0f;

    private static volatile Context sAppCtx;
    private static volatile boolean sLoaded = false;
    private static volatile boolean sPortrait = false;
    private static volatile Function0<?> sChangeAppAction;
    private static volatile Function0<?> sScreenBack;
    private static volatile AppLauncher sEmbeddedLauncher;
    private static volatile int sEmbeddedSlot = -1;
    private static volatile TextureView sEmbeddedTv;
    private static volatile int sLastBaseDpi = 240;

    private static MutableState<Float> sCarFractionLand;
    private static MutableState<Float> sCarFractionPort;
    private static MutableState<Boolean> sDockVisible;
    private static MutableState<Integer> sExpandedFrame; // 0=split, 1=car full, 2=map full
    private static MutableState<Integer> sMapZoomPct;
    private static MutableState<Boolean> sMapZoomMenuOpen;
    private static MutableState<Boolean> sVolumePanelVisible;
    private static MutableState<String> sMapHudYoutubePkg;
    private static MutableState<Boolean> sMapHudYoutubeLarge;
    private static MutableState<Float> sMapHudYtOffsetX;
    private static MutableState<Float> sMapHudYtOffsetY;
    private static volatile Object sCarRuntime;

    private static final long DOCK_AUTO_HIDE_MS = 60000L;
    private static final android.os.Handler DOCK_UI = new android.os.Handler(android.os.Looper.getMainLooper());
    private static volatile boolean sAutoHideArmed = false;
    private static final Runnable DOCK_AUTO_HIDE_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            sAutoHideArmed = false;
            if (isVolumePanelVisible() || VauPlayBackController.closeCheckOnly()) {
                touchDockActivity();
                return;
            }
            setDockVisible(false);
        }
    };

    private static String resolveDefaultMapsPkg(Context ctx) {
        if (ctx != null) {
            try {
                android.content.pm.PackageManager pm = ctx.getPackageManager();
                String[] candidates = {
                        "com.google.android.apps.maps",
                        "org.ungoogled.android.apps.maps.microg1",
                        "com.chisadin.linhtinh",
                        "com.waze",
                        "com.chisadin.wazemod"
                };
                for (String pkg : candidates) {
                    if (pm.getLaunchIntentForPackage(pkg) != null) {
                        return pkg;
                    }
                }
            } catch (Throwable ignored) {
            }
        }
        return VauPlayDualNavSwipeView.resolveNavOnlyPkg(null);
    }

    private static final Function0<Unit> HOME_ACTION = new Function0<Unit>() {
        @Override
        public Unit invoke() {
            touchDockActivity();
            try {
                closeMapHudYoutube();
                if (isMapHudYoutubeLarge()) {
                    sMapHudYoutubeLarge.setValue(Boolean.FALSE);
                }
                if (getExpandedFrame() != 0) {
                    sExpandedFrame.setValue(0);
                }
                String mapsPkg = resolveDefaultMapsPkg(sAppCtx);
                Object rt = sCarRuntime;
                if (rt != null) {
                    Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                    if (actions != null) {
                        actions.getClass().getMethod("goHome").invoke(actions);
                        if (mapsPkg != null && !mapsPkg.isEmpty()) {
                            actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, mapsPkg);
                        }
                    }
                }
            } catch (Throwable ignored) {
            }
            return Unit.INSTANCE;
        }
    };

    private static MutableState<Float> sMapScale;
    private static MutableState<Float> sMapPanX;
    private static MutableState<Float> sMapPanY;
    private static volatile float sMapW = 600f;
    private static volatile float sMapH = 400f;
    private static boolean sPinching = false;
    private static float sPrevDist = 0f;
    private static float sPrevMidX = 0f;
    private static float sPrevMidY = 0f;

    private static final Function1<Context, View> DIVIDER_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayVip3DividerView(ctx);
        }
    };

    private static final Function1<View, Unit> DIVIDER_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayVip3DividerView) {
                ((VauPlayVip3DividerView) v).setCollapsed(getExpandedFrame() != 0);
            }
            return Unit.INSTANCE;
        }
    };

    private static final Function1<Context, View> DOCK_PILL_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayVip3DockPillView(ctx);
        }
    };

    private static final Function1<View, Unit> DOCK_PILL_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayVip3DockPillView) {
                ((VauPlayVip3DockPillView) v).setDockShown(isDockVisible());
            }
            return Unit.INSTANCE;
        }
    };

    private static final Function1<Context, View> MAP_BAR_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayVip3MapBarView(ctx);
        }
    };

    private static final Function1<View, Unit> MAP_BAR_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayVip3MapBarView) {
                ((VauPlayVip3MapBarView) v).syncState(getExpandedFrame() == 2);
            }
            return Unit.INSTANCE;
        }
    };

    private static final Function1<Context, View> MAP_ZOOM_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayVip3MapZoomView(ctx);
        }
    };

    private static final Function1<View, Unit> MAP_ZOOM_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayVip3MapZoomView) {
                ((VauPlayVip3MapZoomView) v).syncState(isMapZoomMenuOpen(), getMapZoomPct(), getExpandedFrame() == 2);
            }
            return Unit.INSTANCE;
        }
    };

    private static final Function1<Context, View> VOLUME_BAR_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayVolumeBarView(ctx);
        }
    };

    private static final Function1<View, Unit> VOLUME_BAR_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayVolumeBarView) {
                ((VauPlayVolumeBarView) v).syncVisible(isVolumePanelVisible());
            }
            return Unit.INSTANCE;
        }
    };

    private VauPlayVip3State() {
    }

    private static synchronized void ensureStates() {
        if (sCarFractionLand == null) {
            sCarFractionLand = SnapshotStateKt.mutableStateOf$default(Float.valueOf(DEFAULT_CAR_FRACTION_LAND), null, 2, null);
        }
        if (sCarFractionPort == null) {
            sCarFractionPort = SnapshotStateKt.mutableStateOf$default(Float.valueOf(DEFAULT_CAR_FRACTION_PORT), null, 2, null);
        }
        if (sDockVisible == null) {
            sDockVisible = SnapshotStateKt.mutableStateOf$default(Boolean.TRUE, null, 2, null);
        }
        if (sExpandedFrame == null) {
            sExpandedFrame = SnapshotStateKt.mutableStateOf$default(Integer.valueOf(0), null, 2, null);
        }
        if (sMapScale == null) {
            sMapScale = SnapshotStateKt.mutableStateOf$default(Float.valueOf(1.0f), null, 2, null);
        }
        if (sMapPanX == null) {
            sMapPanX = SnapshotStateKt.mutableStateOf$default(Float.valueOf(0.0f), null, 2, null);
        }
        if (sMapPanY == null) {
            sMapPanY = SnapshotStateKt.mutableStateOf$default(Float.valueOf(0.0f), null, 2, null);
        }
        if (sMapZoomPct == null) {
            sMapZoomPct = SnapshotStateKt.mutableStateOf$default(Integer.valueOf(DEFAULT_MAP_ZOOM_PCT), null, 2, null);
        }
        if (sMapZoomMenuOpen == null) {
            sMapZoomMenuOpen = SnapshotStateKt.mutableStateOf$default(Boolean.FALSE, null, 2, null);
        }
        if (sVolumePanelVisible == null) {
            sVolumePanelVisible = SnapshotStateKt.mutableStateOf$default(Boolean.FALSE, null, 2, null);
        }
        if (sMapHudYoutubePkg == null) {
            sMapHudYoutubePkg = SnapshotStateKt.mutableStateOf$default(null, null, 2, null);
        }
        if (sMapHudYoutubeLarge == null) {
            sMapHudYoutubeLarge = SnapshotStateKt.mutableStateOf$default(Boolean.FALSE, null, 2, null);
        }
        if (sMapHudYtOffsetX == null) {
            sMapHudYtOffsetX = SnapshotStateKt.mutableStateOf$default(Float.valueOf(0.0f), null, 2, null);
        }
        if (sMapHudYtOffsetY == null) {
            sMapHudYtOffsetY = SnapshotStateKt.mutableStateOf$default(Float.valueOf(0.0f), null, 2, null);
        }
    }

    public static void init(Context ctx) {
        if (ctx != null) {
            if (sAppCtx == null) {
                sAppCtx = ctx.getApplicationContext();
            }
            try {
                Configuration cfg = ctx.getResources().getConfiguration();
                if (cfg != null && cfg.orientation == Configuration.ORIENTATION_PORTRAIT) {
                    sPortrait = true;
                } else if (cfg != null && cfg.orientation == Configuration.ORIENTATION_LANDSCAPE) {
                    sPortrait = false;
                } else {
                    DisplayMetrics dm = ctx.getResources().getDisplayMetrics();
                    sPortrait = dm.heightPixels > dm.widthPixels;
                }
            } catch (Throwable ignored) {
            }
        }
        ensureStates();
        if (!sLoaded && sAppCtx != null) {
            synchronized (VauPlayVip3State.class) {
                if (!sLoaded) {
                    SharedPreferences sp = sAppCtx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
                    float savedLand = clamp(sp.getFloat(KEY_CAR_FRACTION, DEFAULT_CAR_FRACTION_LAND));
                    float savedPort = clamp(sp.getFloat(KEY_CAR_FRACTION_PORT, DEFAULT_CAR_FRACTION_PORT));
                    int savedZoom = Math.max(MIN_MAP_ZOOM_PCT, Math.min(MAX_MAP_ZOOM_PCT, sp.getInt(KEY_MAP_ZOOM_PCT, DEFAULT_MAP_ZOOM_PCT)));
                    sCarFractionLand.setValue(Float.valueOf(savedLand));
                    sCarFractionPort.setValue(Float.valueOf(savedPort));
                    sDockVisible.setValue(Boolean.TRUE);
                    sMapZoomPct.setValue(Integer.valueOf(savedZoom));
                    sLoaded = true;
                    touchDockActivity();
                    VauPlayNavDataStore.ensurePrefs(sAppCtx);
                }
            }
        }
    }

    public static boolean isPortrait() {
        return sPortrait;
    }

    public static Context getAppContext() {
        return sAppCtx;
    }

    public static void setChangeAppAction(Function0<?> action) {
        sChangeAppAction = action;
    }

    public static void triggerChangeApp() {
        Function0<?> act = sChangeAppAction;
        if (act != null) {
            try {
                act.invoke();
            } catch (Throwable ignored) {
            }
        }
    }

    public static float clamp(float f) {
        if (Float.isNaN(f) || Float.isInfinite(f)) {
            return sPortrait ? DEFAULT_CAR_FRACTION_PORT : DEFAULT_CAR_FRACTION_LAND;
        }
        if (f < MIN_CAR_FRACTION) return MIN_CAR_FRACTION;
        if (f > MAX_CAR_FRACTION) return MAX_CAR_FRACTION;
        return f;
    }

    public static float getCarFraction() {
        ensureStates();
        int exp = getExpandedFrame();
        if (exp == 1) return 0.9999f;
        if (exp == 2) return 0.0001f;
        MutableState<Float> st = sPortrait ? sCarFractionPort : sCarFractionLand;
        float def = sPortrait ? DEFAULT_CAR_FRACTION_PORT : DEFAULT_CAR_FRACTION_LAND;
        Float val = st.getValue();
        return val != null ? clamp(val.floatValue()) : def;
    }

    public static float getMapFraction() {
        ensureStates();
        int exp = getExpandedFrame();
        if (exp == 2) return 0.9999f;
        if (exp == 1) return 0.0001f;
        MutableState<Float> st = sPortrait ? sCarFractionPort : sCarFractionLand;
        float def = sPortrait ? DEFAULT_CAR_FRACTION_PORT : DEFAULT_CAR_FRACTION_LAND;
        Float val = st.getValue();
        float c = val != null ? clamp(val.floatValue()) : def;
        return 1.0f - c;
    }

    public static float getDividerSizeDp() {
        return getExpandedFrame() == 0 ? 16.0f : 0.0f;
    }

    public static void setCarFraction(float fraction, boolean persist) {
        ensureStates();
        float clamped = clamp(fraction);
        MutableState<Float> st = sPortrait ? sCarFractionPort : sCarFractionLand;
        String key = sPortrait ? KEY_CAR_FRACTION_PORT : KEY_CAR_FRACTION;
        st.setValue(Float.valueOf(clamped));
        if (persist && sAppCtx != null) {
            sAppCtx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                    .edit()
                    .putFloat(key, clamped)
                    .apply();
        }
    }

    public static void resetSplit() {
        setCarFraction(sPortrait ? DEFAULT_CAR_FRACTION_PORT : DEFAULT_CAR_FRACTION_LAND, true);
        if (sAppCtx != null) {
            try {
                Toast.makeText(sAppCtx, "Đã đặt lại tỉ lệ khung xe / bản đồ", Toast.LENGTH_SHORT).show();
            } catch (Throwable ignored) {
            }
        }
    }

    public static int getExpandedFrame() {
        ensureStates();
        Integer v = sExpandedFrame.getValue();
        return v != null ? v.intValue() : 0;
    }

    public static void toggleExpandFrame(int frame) {
        ensureStates();
        int cur = getExpandedFrame();
        int next = (cur == frame) ? 0 : frame;
        sExpandedFrame.setValue(Integer.valueOf(next));
        resetMapZoom();
    }

    public static boolean isDockVisible() {
        ensureStates();
        Boolean val = sDockVisible.getValue();
        boolean vis = val == null || val.booleanValue();
        if (vis && !sAutoHideArmed) {
            armAutoHideTimer();
        }
        return vis;
    }

    public static void setDockVisible(boolean visible) {
        ensureStates();
        boolean cur = isDockVisible();
        if (visible) {
            armAutoHideTimer();
        } else {
            DOCK_UI.removeCallbacks(DOCK_AUTO_HIDE_RUNNABLE);
            sAutoHideArmed = false;
        }
        if (cur == visible) return;
        sDockVisible.setValue(Boolean.valueOf(visible));
    }

    private static void armAutoHideTimer() {
        DOCK_UI.removeCallbacks(DOCK_AUTO_HIDE_RUNNABLE);
        sAutoHideArmed = true;
        DOCK_UI.postDelayed(DOCK_AUTO_HIDE_RUNNABLE, DOCK_AUTO_HIDE_MS);
    }

    public static void touchDockActivity() {
        ensureStates();
        Boolean val = sDockVisible.getValue();
        if (val == null || val.booleanValue()) {
            armAutoHideTimer();
        }
    }

    public static Function0<Unit> homeAction() {
        return HOME_ACTION;
    }

    public static Function0<Unit> wrapDockClick(final Function0<Unit> target) {
        return new Function0<Unit>() {
            @Override
            public Unit invoke() {
                touchDockActivity();
                if (target != null) {
                    return target.invoke();
                }
                return Unit.INSTANCE;
            }
        };
    }

    public static float getDockHandleHeightDp() {
        return isDockVisible() ? 0.0f : 44.0f;
    }

    public static float getDockMusicTextWidthDp() {
        return sPortrait ? 0.0f : 148.0f;
    }

    public static String resolveRightAppPkg(String rawPkg) {
        if (rawPkg != null && !rawPkg.trim().isEmpty()) {
            return rawPkg;
        }
        Context ctx = sAppCtx;
        if (ctx != null) {
            String waze = VauPlayMods.resolvePreferredWazePackage(ctx);
            if (waze != null && !waze.trim().isEmpty()) {
                return waze;
            }
        }
        return "com.waze";
    }

    public static float getDockHandleBottomPaddingDp() {
        return 0.0f;
    }

    public static float getMapScale() {
        ensureStates();
        Float v = sMapScale.getValue();
        return v != null ? v.floatValue() : 1.0f;
    }

    public static float getMapPanX() {
        ensureStates();
        Float v = sMapPanX.getValue();
        return v != null ? v.floatValue() : 0.0f;
    }

    public static float getMapPanY() {
        ensureStates();
        Float v = sMapPanY.getValue();
        return v != null ? v.floatValue() : 0.0f;
    }

    public static void updateMapSize(long packedSize) {
        float w = Float.intBitsToFloat((int) (packedSize >> 32));
        float h = Float.intBitsToFloat((int) (packedSize & 0xFFFFFFFFL));
        if (w > 1f && h > 1f) {
            sMapW = w;
            sMapH = h;
        }
    }

    public static void resetMapZoom() {
        ensureStates();
        sPinching = false;
        sPrevDist = 0f;
        sMapScale.setValue(Float.valueOf(1.0f));
        sMapPanX.setValue(Float.valueOf(0.0f));
        sMapPanY.setValue(Float.valueOf(0.0f));
    }

    public static void endPinch() {
        sPinching = false;
        sPrevDist = 0f;
    }

    public static void handlePinch(long pos0, long pos1) {
        ensureStates();
        float x0 = Float.intBitsToFloat((int) (pos0 >> 32));
        float y0 = Float.intBitsToFloat((int) (pos0 & 0xFFFFFFFFL));
        float x1 = Float.intBitsToFloat((int) (pos1 >> 32));
        float y1 = Float.intBitsToFloat((int) (pos1 & 0xFFFFFFFFL));

        float dx = x1 - x0;
        float dy = y1 - y0;
        float dist = (float) Math.hypot(dx, dy);
        float midX = (x0 + x1) * 0.5f;
        float midY = (y0 + y1) * 0.5f;

        if (!sPinching || sPrevDist <= 8f) {
            sPinching = true;
            sPrevDist = Math.max(dist, 8f);
            sPrevMidX = midX;
            sPrevMidY = midY;
            return;
        }

        if (dist > 8f) {
            float factor = dist / sPrevDist;
            float curScale = getMapScale();
            float nextScale = Math.max(MIN_MAP_SCALE, Math.min(MAX_MAP_SCALE, curScale * factor));
            float panDx = midX - sPrevMidX;
            float panDy = midY - sPrevMidY;

            if (nextScale <= 1.03f && factor <= 1.0f) {
                sMapScale.setValue(Float.valueOf(1.0f));
                sMapPanX.setValue(Float.valueOf(0.0f));
                sMapPanY.setValue(Float.valueOf(0.0f));
            } else {
                float maxTx = Math.max(0f, (nextScale - 1.0f) * sMapW * 0.5f);
                float maxTy = Math.max(0f, (nextScale - 1.0f) * sMapH * 0.5f);
                float tx = Math.max(-maxTx, Math.min(maxTx, getMapPanX() + panDx));
                float ty = Math.max(-maxTy, Math.min(maxTy, getMapPanY() + panDy));
                sMapScale.setValue(Float.valueOf(nextScale));
                sMapPanX.setValue(Float.valueOf(tx));
                sMapPanY.setValue(Float.valueOf(ty));
            }
            sPrevDist = dist;
            sPrevMidX = midX;
            sPrevMidY = midY;
        }
    }

    public static Function1<Context, View> dividerFactory() {
        return DIVIDER_FACTORY;
    }

    public static Function1<View, Unit> dividerUpdater() {
        return DIVIDER_UPDATER;
    }

    public static Function1<Context, View> dockPillFactory() {
        return DOCK_PILL_FACTORY;
    }

    public static Function1<View, Unit> dockPillUpdater() {
        return DOCK_PILL_UPDATER;
    }

    public static Function1<Context, View> mapBarFactory() {
        return MAP_BAR_FACTORY;
    }

    public static Function1<View, Unit> mapBarUpdater() {
        return MAP_BAR_UPDATER;
    }

    public static Function1<Context, View> mapZoomFactory() {
        return MAP_ZOOM_FACTORY;
    }

    public static Function1<View, Unit> mapZoomUpdater() {
        return MAP_ZOOM_UPDATER;
    }

    public static Function1<Context, View> volumeBarFactory() {
        return VOLUME_BAR_FACTORY;
    }

    public static Function1<View, Unit> volumeBarUpdater() {
        return VOLUME_BAR_UPDATER;
    }

    public static void setScreenBack(Function0<?> fn) {
        sScreenBack = fn;
    }

    public static void setEmbeddedTarget(AppLauncher launcher, int slot, int baseDpi) {
        sEmbeddedLauncher = launcher;
        sEmbeddedSlot = slot;
        if (baseDpi > 0) sLastBaseDpi = baseDpi;
    }

    public static void onAppSurfaceAvailable(AppLauncher launcher, int slot, TextureView tv) {
        if (launcher != null && launcher == sEmbeddedLauncher && slot == sEmbeddedSlot) {
            sEmbeddedTv = tv;
        }
    }

    public static void clearEmbeddedTarget(AppLauncher launcher, int slot) {
        if (sEmbeddedSlot == slot && (sEmbeddedLauncher == null || sEmbeddedLauncher == launcher)) {
            sEmbeddedLauncher = null;
            sEmbeddedSlot = -1;
            sEmbeddedTv = null;
        }
    }

    public static int getMapZoomPct() {
        ensureStates();
        Integer v = sMapZoomPct.getValue();
        return v != null ? v.intValue() : DEFAULT_MAP_ZOOM_PCT;
    }

    public static int computeFrame2Dpi(int baseDpi) {
        if (baseDpi > 0) sLastBaseDpi = baseDpi;
        int d = baseDpi > 0 ? baseDpi : sLastBaseDpi;
        return Math.max(100, (d * getMapZoomPct()) / 100);
    }

    public static boolean isMapZoomMenuOpen() {
        ensureStates();
        Boolean v = sMapZoomMenuOpen.getValue();
        return v != null && v.booleanValue();
    }

    public static void toggleMapZoomMenu() {
        ensureStates();
        sMapZoomMenuOpen.setValue(Boolean.valueOf(!isMapZoomMenuOpen()));
    }

    public static void closeMapZoomMenu() {
        ensureStates();
        sMapZoomMenuOpen.setValue(Boolean.FALSE);
    }

    public static void adjustMapZoomPct(int delta) {
        setMapZoomPct(getMapZoomPct() + delta);
    }

    public static void resetMapZoomPct() {
        setMapZoomPct(DEFAULT_MAP_ZOOM_PCT);
    }

    public static void setMapZoomPct(int pct) {
        ensureStates();
        int clamped = Math.max(MIN_MAP_ZOOM_PCT, Math.min(MAX_MAP_ZOOM_PCT, pct));
        sMapZoomPct.setValue(Integer.valueOf(clamped));
        if (sAppCtx != null) {
            try {
                sAppCtx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                        .edit()
                        .putInt(KEY_MAP_ZOOM_PCT, clamped)
                        .apply();
            } catch (Throwable ignored) {
            }
        }
        final AppLauncher al = sEmbeddedLauncher;
        final int slot = sEmbeddedSlot;
        final TextureView tv = sEmbeddedTv;
        if (al != null && slot >= 0 && tv != null && tv.isAvailable()) {
            final int w = tv.getWidth();
            final int h = tv.getHeight();
            final int newDpi = computeFrame2Dpi(sLastBaseDpi);
            final SurfaceTexture st = tv.getSurfaceTexture();
            if (st != null && w > 32 && h > 32) {
                Thread t = new Thread(new Runnable() {
                    @Override
                    public void run() {
                        try {
                            al.resize(new Surface(st), w, h, newDpi, slot);
                        } catch (Throwable ignored) {
                        }
                    }
                });
                t.setDaemon(true);
                t.start();
            }
        }
    }

    private static volatile float sVolLeft = -1f;
    private static volatile float sVolTop = -1f;
    private static volatile float sVolRight = -1f;
    private static volatile float sVolBottom = -1f;

    public static void updateVolumeBarBounds(View v) {
        if (v == null || v.getWidth() <= 0 || v.getHeight() <= 0) return;
        try {
            int[] loc = new int[2];
            v.getLocationInWindow(loc);
            int topInset = 0;
            if (android.os.Build.VERSION.SDK_INT >= 23 && v.getRootWindowInsets() != null) {
                topInset = v.getRootWindowInsets().getSystemWindowInsetTop();
            }
            float pad = 8f * v.getResources().getDisplayMetrics().density;
            sVolLeft = loc[0] - pad;
            sVolRight = loc[0] + v.getWidth() + pad;
            sVolTop = (loc[1] - topInset) - pad;
            sVolBottom = (loc[1] - topInset) + v.getHeight() + pad;
        } catch (Throwable ignored) {
        }
    }

    public static boolean isPointInVolumeBar(long packedPos) {
        if (sVolRight <= sVolLeft || sVolBottom <= sVolTop) return true;
        float x = Float.intBitsToFloat((int) (packedPos >> 32));
        float y = Float.intBitsToFloat((int) (packedPos & 0xFFFFFFFFL));
        return x >= sVolLeft && x <= sVolRight && y >= sVolTop && y <= sVolBottom;
    }

    public static boolean isVolumePanelVisible() {
        ensureStates();
        Boolean v = sVolumePanelVisible.getValue();
        return v != null && v.booleanValue();
    }

    public static void toggleVolumePanel() {
        ensureStates();
        sVolumePanelVisible.setValue(Boolean.valueOf(!isVolumePanelVisible()));
    }

    public static void closeVolumePanel() {
        ensureStates();
        sVolumePanelVisible.setValue(Boolean.FALSE);
    }

    public static float getVolumeBarBottomPaddingDp() {
        return isDockVisible() ? 94.0f : 34.0f;
    }

    public static float getVolumeBarWidthDp() {
        if (!isVolumePanelVisible()) return 0.0f;
        return sPortrait ? 336.0f : 400.0f;
    }

    public static float getVolumeBarHeightDp() {
        return isVolumePanelVisible() ? 58.0f : 0.0f;
    }

    private static final Function0<Unit> VOLUME_TOGGLE_ACTION = new Function0<Unit>() {
        @Override
        public Unit invoke() {
            toggleVolumePanel();
            return Unit.INSTANCE;
        }
    };

    public static Function0<Unit> volumeToggleAction() {
        return VOLUME_TOGGLE_ACTION;
    }

    private static final Function0<Unit> BACK_ACTION = new Function0<Unit>() {
        @Override
        public Unit invoke() {
            Function0<?> sb = sScreenBack;
            if (sb != null) {
                try {
                    Object res = sb.invoke();
                    if (res instanceof Boolean && ((Boolean) res).booleanValue()) {
                        return Unit.INSTANCE;
                    }
                } catch (Throwable ignored) {
                }
            }
            final AppLauncher al = sEmbeddedLauncher;
            final int slot = sEmbeddedSlot;
            if (al != null && slot >= 0) {
                Thread t = new Thread(new Runnable() {
                    @Override
                    public void run() {
                        try {
                            long now = SystemClock.uptimeMillis();
                            al.key(now, 0, 4, slot);
                            al.key(now, 1, 4, slot);
                        } catch (Throwable ignored) {
                        }
                    }
                });
                t.setDaemon(true);
                t.start();
                return Unit.INSTANCE;
            }
            if (getExpandedFrame() != 0) {
                toggleExpandFrame(getExpandedFrame());
            }
            return Unit.INSTANCE;
        }
    };

    public static Function0<Unit> backAction() {
        return BACK_ACTION;
    }

    public static boolean isYoutubePkg(String pkg) {
        if (pkg == null || pkg.isEmpty()) return false;
        String low = pkg.toLowerCase(java.util.Locale.ROOT);
        return low.contains("youtube") || low.contains("morphe");
    }

    public static String getMapHudYoutubePkg() {
        ensureStates();
        return sMapHudYoutubePkg.getValue();
    }

    public static void setMapHudYoutubePkg(String pkg) {
        ensureStates();
        sMapHudYoutubePkg.setValue(pkg);
    }

    public static void closeMapHudYoutube() {
        ensureStates();
        sMapHudYoutubePkg.setValue(null);
    }

    public static boolean isMapHudYoutubeLarge() {
        ensureStates();
        Boolean v = sMapHudYoutubeLarge.getValue();
        return v != null && v.booleanValue();
    }

    public static void toggleMapHudYoutubeLarge() {
        ensureStates();
        sMapHudYoutubeLarge.setValue(Boolean.valueOf(!isMapHudYoutubeLarge()));
        resetMapHudYtOffset();
    }

    public static void setCarRuntime(Object runtime) {
        if (runtime != null) sCarRuntime = runtime;
    }

    public static Object getCarRuntime() {
        return sCarRuntime;
    }

    public static long getMapHudYtPackedIntOffset() {
        ensureStates();
        Float fx = sMapHudYtOffsetX.getValue();
        Float fy = sMapHudYtOffsetY.getValue();
        int ix = Math.round(fx != null ? fx.floatValue() : 0.0f);
        int iy = Math.round(fy != null ? fy.floatValue() : 0.0f);
        return (((long) ix) << 32) | (iy & 0xFFFFFFFFL);
    }

    public static void addMapHudYtOffset(float dx, float dy) {
        ensureStates();
        Float fx = sMapHudYtOffsetX.getValue();
        Float fy = sMapHudYtOffsetY.getValue();
        float nx = Math.max(-1800.0f, Math.min(1800.0f, (fx != null ? fx.floatValue() : 0.0f) + dx));
        float ny = Math.max(-1000.0f, Math.min(400.0f, (fy != null ? fy.floatValue() : 0.0f) + dy));
        sMapHudYtOffsetX.setValue(Float.valueOf(nx));
        sMapHudYtOffsetY.setValue(Float.valueOf(ny));
    }

    public static void resetMapHudYtOffset() {
        ensureStates();
        sMapHudYtOffsetX.setValue(Float.valueOf(0.0f));
        sMapHudYtOffsetY.setValue(Float.valueOf(0.0f));
    }

    private static final Function1<Context, View> MAP_HUD_YT_BAR_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            if (ctx != null) init(ctx);
            return new VauPlayMapHudYtBarView(ctx);
        }
    };

    private static final Function1<View, Unit> MAP_HUD_YT_BAR_UPDATER = new Function1<View, Unit>() {
        @Override
        public Unit invoke(View v) {
            if (v instanceof VauPlayMapHudYtBarView) {
                ((VauPlayMapHudYtBarView) v).syncState();
            }
            return Unit.INSTANCE;
        }
    };

    public static Function1<Context, View> mapHudYtBarFactory() {
        return MAP_HUD_YT_BAR_FACTORY;
    }

    public static Function1<View, Unit> mapHudYtBarUpdater() {
        return MAP_HUD_YT_BAR_UPDATER;
    }
}
