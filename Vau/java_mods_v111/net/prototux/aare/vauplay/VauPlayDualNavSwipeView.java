package net.prototux.aare.vauplay;

import android.app.Notification;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.service.notification.StatusBarNotification;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewParent;
import android.widget.Toast;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Interactive Horizontal Swipe Overlay for the Map Cockpit Navigation Dial (DualNavDial)
 * and Circle-In-Dial top header:
 *  - Swipe Left / Right smoothly cycles installed Nav & Media apps:
 *    Google Maps <-> Waze <-> Vietmap Live <-> VIETMAP S1/S2 <-> HERE WeGo <-> YouTube <-> YT Morphe
 *  - Short tap routes cleanly to onOpenMaps (upper/center) or onHideDials (bottom "Chạm bản đồ").
 */
public final class VauPlayDualNavSwipeView extends View {
    private static final String[] PKG_CANDIDATES = {
            "com.google.android.apps.maps",
            "org.ungoogled.android.apps.maps.microg1",
            "com.chisadin.linhtinh",
            "com.waze",
            "com.chisadin.wazemod",
            "vn.vietmap.live",
            "com.vietmap.s2",
            "vn.vietmap.s1",
            "com.here.app.maps",
            "com.google.android.youtube",
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube"
    };

    private static final String[] LABEL_CANDIDATES = {
            "Google Maps",
            "Google Maps",
            "Waze",
            "Waze",
            "Waze",
            "Vietmap Live",
            "VIETMAP S2",
            "VIETMAP S1",
            "HERE WeGo",
            "YouTube",
            "YT Morphe",
            "YT ReVanced",
            "YT RVX"
    };

    private final boolean mCircleHeaderOnly;
    private final float mTouchSlop;
    private final int mDp;
    private CarUiState mState;
    private Function0<Unit> mOnOpenMaps;
    private Function0<Unit> mOnHideDials;

    private float mDownX;
    private float mDownY;
    private boolean mDraggingX;
    private boolean mSwiped;

    private final Paint mFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint mText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF mRect = new RectF();

    private static final Function1<Context, View> DIAL_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayDualNavSwipeView(ctx, false);
        }
    };

    private static final Function1<Context, View> HEADER_FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayDualNavSwipeView(ctx, true);
        }
    };

    public static Function1<Context, View> dialFactory() {
        return DIAL_FACTORY;
    }

    public static Function1<Context, View> headerFactory() {
        return HEADER_FACTORY;
    }

    public static Function1<View, Unit> updaterFor(
            final CarUiState state,
            final Function0<Unit> onOpenMaps,
            final Function0<Unit> onHideDials
    ) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlayDualNavSwipeView) {
                    ((VauPlayDualNavSwipeView) view).bind(state, onOpenMaps, onHideDials);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayDualNavSwipeView(Context context, boolean circleHeaderOnly) {
        super(context);
        mCircleHeaderOnly = circleHeaderOnly;
        mTouchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        mDp = Math.max(1, Math.round(context.getResources().getDisplayMetrics().density));
        setClickable(true);
        setFocusable(false);
        mStroke.setStyle(Paint.Style.STROKE);
        mText.setTextAlign(Paint.Align.CENTER);
        mText.setTypeface(Typeface.DEFAULT_BOLD);
    }

    public void bind(CarUiState state, Function0<Unit> onOpenMaps, Function0<Unit> onHideDials) {
        mState = state;
        mOnOpenMaps = onOpenMaps;
        mOnHideDials = onHideDials;
        invalidate();
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        if (ev.getActionMasked() == MotionEvent.ACTION_DOWN) {
            ViewParent p = getParent();
            if (p != null) p.requestDisallowInterceptTouchEvent(true);
        }
        return super.dispatchTouchEvent(ev);
    }

    private static volatile String sLastNavPkgBeforeYt = "com.google.android.apps.maps";
    private static final Handler sUiHandler = new Handler(Looper.getMainLooper());

    @Override
    public boolean onTouchEvent(MotionEvent ev) {
        int act = ev.getActionMasked();
        if (act == MotionEvent.ACTION_DOWN) {
            mDownX = ev.getX();
            mDownY = ev.getY();
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        if (act == MotionEvent.ACTION_MOVE) {
            float dx = ev.getX() - mDownX;
            float dy = ev.getY() - mDownY;
            if (!mDraggingX && Math.abs(dx) > mTouchSlop && Math.abs(dx) > Math.abs(dy)) {
                mDraggingX = true;
            }
            if (mDraggingX && !mSwiped && Math.abs(dx) >= 22 * mDp) {
                mSwiped = true;
                onSwipeDial();
            }
            return true;
        }
        if (act == MotionEvent.ACTION_UP) {
            float dx = ev.getX() - mDownX;
            float dy = ev.getY() - mDownY;
            if (!mDraggingX && !mSwiped && Math.abs(dx) < mTouchSlop && Math.abs(dy) < mTouchSlop) {
                onTapDial();
            }
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        if (act == MotionEvent.ACTION_CANCEL) {
            mDraggingX = false;
            mSwiped = false;
            return true;
        }
        return super.onTouchEvent(ev);
    }

    private void onSwipeDial() {
        Context ctx = getContext();
        PackageManager pm = ctx.getPackageManager();
        String curMain = resolveMainPkg();
        String curCircle = null;
        try {
            curCircle = VauPlayVip3State.getMapHudYoutubePkg();
            if (curCircle != null && curCircle.isEmpty()) curCircle = null;
        } catch (Throwable ignored) {
        }

        if (isYoutubePkg(curMain)) {
            String mapPkg = resolvePrimaryMap(pm);
            if (sLastNavPkgBeforeYt != null && !isYoutubePkg(sLastNavPkgBeforeYt) && isInstalled(pm, sLastNavPkgBeforeYt)) {
                mapPkg = sLastNavPkgBeforeYt;
            }
            switchMainAndCircle(mapPkg, curMain);
            invalidate();
            return;
        }

        if (curCircle != null) {
            try {
                VauPlayVip3State.closeMapHudYoutube();
            } catch (Throwable ignored) {
            }
            invalidate();
            return;
        }

        String ytPkg = resolvePrimaryYt(pm);
        if (ytPkg == null) {
            Toast.makeText(ctx, "Chưa cài YouTube / YT Morphe", Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
            }
            VauPlayVip3State.setMapHudYoutubePkg(ytPkg);
        } catch (Throwable t) {
            android.util.Log.w("DualNavSwipe", "onSwipeDial failed: " + t.getMessage());
        }
        invalidate();
    }

    private void onTapDial() {
        Context ctx = getContext();
        PackageManager pm = ctx.getPackageManager();
        String curMain = resolveMainPkg();
        String curCircle = null;
        try {
            curCircle = VauPlayVip3State.getMapHudYoutubePkg();
            if (curCircle != null && curCircle.isEmpty()) curCircle = null;
        } catch (Throwable ignored) {
        }

        if (curCircle != null) {
            // Tap video inside circle -> expand Video fullscreen & right dial shows Turn Guidance
            if (!isYoutubePkg(curMain)) {
                sLastNavPkgBeforeYt = curMain;
            }
            switchMainAndCircle(curCircle, null);
            invalidate();
            return;
        }

        if (isYoutubePkg(curMain)) {
            // Symmetric tap while Video is fullscreen -> restore Map fullscreen & shrink Video into circle
            String mapPkg = resolvePrimaryMap(pm);
            if (sLastNavPkgBeforeYt != null && !isYoutubePkg(sLastNavPkgBeforeYt) && isInstalled(pm, sLastNavPkgBeforeYt)) {
                mapPkg = sLastNavPkgBeforeYt;
            }
            switchMainAndCircle(mapPkg, curMain);
            invalidate();
        }
    }

    private void switchMainAndCircle(final String nextMainPkg, final String nextCirclePkg) {
        try {
            if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
            }
            if (nextCirclePkg == null) {
                // Expanding Circle -> Main: detach Circle slot cleanly BEFORE Main attaches the same slot!
                VauPlayVip3State.closeMapHudYoutube();
                sUiHandler.postDelayed(new Runnable() {
                    @Override
                    public void run() {
                        setMainNavPkgSafe(nextMainPkg);
                        VauPlayVip3State.closeMapHudYoutube();
                    }
                }, 140L);
            } else {
                // Shrinking Main -> Circle: switch Main (detaching old Main slot) BEFORE Circle attaches it!
                setMainNavPkgSafe(nextMainPkg);
                VauPlayVip3State.closeMapHudYoutube();
                sUiHandler.postDelayed(new Runnable() {
                    @Override
                    public void run() {
                        if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                            VauPlayVip3State.toggleMapHudYoutubeLarge();
                        }
                        VauPlayVip3State.setMapHudYoutubePkg(nextCirclePkg);
                    }
                }, 140L);
            }
        } catch (Throwable t) {
            android.util.Log.w("DualNavSwipe", "switchMainAndCircle failed: " + t.getMessage());
        }
    }

    private void setMainNavPkgSafe(String pkg) {
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt != null) {
                Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                if (actions != null) {
                    actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, pkg);
                }
            }
        } catch (Throwable t) {
            android.util.Log.w("DualNavSwipe", "setMainNavPkgSafe failed: " + t.getMessage());
        }
    }

    private String resolvePrimaryMap(PackageManager pm) {
        for (String p : MAP_PRIORITY) {
            if (isInstalled(pm, p)) return p;
        }
        return "com.google.android.apps.maps";
    }

    private String resolvePrimaryYt(PackageManager pm) {
        for (String p : YT_PRIORITY) {
            if (isInstalled(pm, p)) return p;
        }
        return null;
    }

    private static final String[] MAP_PRIORITY = {
            "com.google.android.apps.maps",
            "org.ungoogled.android.apps.maps.microg1",
            "vn.vietmap.live",
            "com.vietmap.s2",
            "vn.vietmap.s1",
            "com.here.app.maps"
    };

    private static final String[] YT_PRIORITY = {
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube",
            "com.google.android.youtube"
    };

    private String resolveMainPkg() {
        String mainPkg = null;
        if (mState != null) {
            try {
                Object v = mState.getClass().getMethod("getDashboardNavPkg").invoke(mState);
                if (v instanceof String && !((String) v).isEmpty()) {
                    mainPkg = (String) v;
                }
            } catch (Throwable ignored) {
            }
        }
        return mainPkg != null ? mainPkg : "com.google.android.apps.maps";
    }

    public static String shortLabelForPkg(String pkg) {
        if (pkg == null || pkg.isEmpty()) return "Chỉ đường";
        if ("com.google.android.apps.maps".equals(pkg) || "org.ungoogled.android.apps.maps.microg1".equals(pkg)) return "Google Maps";
        if (pkg.contains("morphe")) return "YT Morphe";
        if (pkg.contains("revanced")) return "YT ReVanced";
        if (pkg.contains("rvx")) return "YT RVX";
        if (isYoutubePkg(pkg)) return "YouTube";
        if (pkg.contains("waze") || pkg.contains("chisadin")) return "Waze";
        if (pkg.contains("vietmap.live")) return "Vietmap Live";
        if (pkg.contains("vietmap")) return "VIETMAP";
        if (pkg.contains("here")) return "HERE WeGo";
        return "Ứng dụng";
    }

    /**
     * Dedicated VirtualDisplay slot per swiped package so switching between Maps, Waze, and YouTube
     * detaches the old VirtualDisplay (offscreen ImageReader) WITHOUT force-stopping/killing Maps!
     */
    public static int slotForPackage(String pkg) {
        if (pkg == null || pkg.isEmpty() || "com.google.android.apps.maps".equals(pkg)) return 0;
        if ("com.chisadin.linhtinh".equals(pkg) || "com.chisadin.wazemod".equals(pkg) || "com.waze".equals(pkg)) return 6;
        if ("app.morphe.android.youtube".equals(pkg)) return 7;
        if ("com.google.android.youtube".equals(pkg)) return 8;
        if (pkg.startsWith("vn.vietmap") || pkg.startsWith("com.vietmap")) return 9;
        return 10 + (Math.abs(pkg.hashCode()) % 20);
    }

    /**
     * Ensures the right Navigation Dial ALWAYS defaults to Google Maps or Waze/Waze Mod
     * even if the user swiped the fullscreen background canvas to YouTube / YT Morphe.
     */
    public static String resolveNavOnlyPkg(String pkg) {
        if (pkg != null && !pkg.isEmpty() && !isYoutubePkg(pkg)) {
            return pkg;
        }
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            Context ctx = null;
            if (rt != null) {
                try {
                    Object c = rt.getClass().getMethod("getContext").invoke(rt);
                    if (c instanceof Context) ctx = (Context) c;
                } catch (Throwable ignored) {
                }
                if (ctx == null) {
                    try {
                        java.lang.reflect.Field cf = rt.getClass().getDeclaredField("context");
                        cf.setAccessible(true);
                        Object c = cf.get(rt);
                        if (c instanceof Context) ctx = (Context) c;
                    } catch (Throwable ignored) {
                    }
                }
            }
            if (ctx != null) {
                PackageManager pm = ctx.getPackageManager();
                String[] navPriority = {
                        "com.google.android.apps.maps",
                        "org.ungoogled.android.apps.maps.microg1",
                        "com.chisadin.linhtinh",
                        "com.chisadin.wazemod",
                        "com.waze",
                        "vn.vietmap.live",
                        "com.vietmap.s2",
                        "vn.vietmap.s1"
                };
                for (String np : navPriority) {
                    if (isInstalled(pm, np)) return np;
                }
            }
        } catch (Throwable ignored) {
        }
        return "com.google.android.apps.maps";
    }

    public static String resolveNavOnlyLabel(CarUiState state) {
        if (state == null) return "Google Maps";
        String pkg = null;
        String label = null;
        try {
            pkg = state.getDashboardNavPkg();
            label = state.getDashboardNavLabel();
        } catch (Throwable ignored) {
        }
        if (pkg != null && !pkg.isEmpty() && !isYoutubePkg(pkg) && label != null && !label.isEmpty()) {
            return label;
        }
        String resolvedPkg = resolveNavOnlyPkg(pkg);
        if ("com.google.android.apps.maps".equals(resolvedPkg) || "org.ungoogled.android.apps.maps.microg1".equals(resolvedPkg)) return "Google Maps";
        if (resolvedPkg.contains("waze") || resolvedPkg.contains("chisadin")) return "Waze";
        if (resolvedPkg.contains("vietmap.live")) return "Vietmap Live";
        if (resolvedPkg.contains("vietmap")) return "VIETMAP";
        return "Google Maps";
    }

    private static final Pattern NAV_DIST_PATTERN = Pattern.compile(
            "\\b\\d+(?:[.,]\\d+)?\\s*(?:m|km|mi|ft|yd)\\b", Pattern.CASE_INSENSITIVE);

    /**
     * Supplements PhoneGuidance.isGuidance() for Waze Mod / Maps / Vietmap notifications
     * that omit Notification.CATEGORY_NAVIGATION while actively navigating.
     */
    public static boolean isExtraNavGuidance(StatusBarNotification sbn) {
        if (sbn == null) return false;
        Notification n = sbn.getNotification();
        if (n == null || (n.flags & Notification.FLAG_ONGOING_EVENT) == 0) return false;
        String pkg = sbn.getPackageName();
        if (pkg == null) return false;
        String lowPkg = pkg.toLowerCase(Locale.ROOT);
        boolean knownNav = lowPkg.equals("com.google.android.apps.maps")
                || lowPkg.equals("com.chisadin.linhtinh")
                || lowPkg.equals("com.chisadin.wazemod")
                || lowPkg.equals("com.waze")
                || lowPkg.startsWith("vn.vietmap")
                || lowPkg.startsWith("com.vietmap")
                || lowPkg.equals("com.here.app.maps");
        if (!knownNav) return false;

        Bundle ex = n.extras;
        if (ex == null) return false;
        CharSequence titleCs = ex.getCharSequence(Notification.EXTRA_TITLE);
        CharSequence textCs = ex.getCharSequence(Notification.EXTRA_TEXT);
        CharSequence subCs = ex.getCharSequence(Notification.EXTRA_SUB_TEXT);
        String combined = (titleCs != null ? titleCs.toString() : "") + " "
                + (textCs != null ? textCs.toString() : "") + " "
                + (subCs != null ? subCs.toString() : "");
        String low = combined.trim().toLowerCase(Locale.ROOT);
        if (low.isEmpty()) return false;
        // Skip idle "sleeping / running in background" foreground notifications
        if (low.contains("running in background") || low.contains("dang chay ngam")
                || low.contains("sleeping") || low.contains("tap to return")) {
            return false;
        }
        return NAV_DIST_PATTERN.matcher(low).find()
                || low.contains("re ") || low.contains("turn ")
                || low.contains("thang") || low.contains("vong xuyen")
                || low.contains("roundabout") || low.contains("phut") || low.contains("min")
                || (titleCs != null && textCs != null && n.getLargeIcon() != null);
    }

    /**
     * On Vivo/Android 15, force-stop or incremental install can leave CarNotificationListener
     * allowed in Settings yet unbound after requestRebind(). Re-kick via AdbBridge if still unbound.
     */
    public static void kickNotificationRebindIfNeeded(final Context rawCtx) {
        if (rawCtx == null) return;
        final Context appCtx = rawCtx.getApplicationContext();
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Thread.sleep(600L);
                    Class<?> cls = Class.forName("net.prototux.aare.notify.CarNotificationListener");
                    Object comp = cls.getField("Companion").get(null);
                    Object inst = comp.getClass().getMethod("getInstance").invoke(comp);
                    if (inst != null) return;

                    Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                    Object adb = adbCls.getField("INSTANCE").get(null);
                    Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
                    String listener = "com.vauplay.auto/net.prototux.aare.notify.CarNotificationListener";
                    shellM.invoke(adb, appCtx,
                            "cmd notification disallow_listener " + listener + "; cmd notification allow_listener " + listener,
                            2500L);
                } catch (Throwable ignored) {
                }
            }
        }, "vau-nls-rebind");
        t.setDaemon(true);
        t.start();
    }

    private static boolean isYoutubePkg(String pkg) {
        return pkg != null && pkg.toLowerCase().contains("youtube");
    }

    private static boolean isInstalled(PackageManager pm, String pkg) {
        if (pm == null || pkg == null) return false;
        try {
            pm.getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    @Override
    protected void onDraw(Canvas c) {
        // Clean glass look matching reference video: no top pill or clutter over dial/video
    }
}
