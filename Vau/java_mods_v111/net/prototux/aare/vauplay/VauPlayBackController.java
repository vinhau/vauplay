package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.ActivityManager;
import android.app.TaskInfo;
import android.content.ComponentName;
import android.content.Context;
import android.os.SystemClock;
import android.webkit.WebView;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;

import androidx.compose.runtime.MutableState;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import net.prototux.aare.launch.AppLauncher;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Unified Back Event Controller for VauPlay Auto Map Dashboard:
 * Strict priority order:
 *  1) Close any open popup/overlay (Destination Search, Right-Dock Picker, Volume Panel, Quick Popover).
 *  2) If on Map Dashboard and hosted map WebView canGoBack() OR VirtualDisplay map task is NOT at root activity,
 *     dispatch Back ONLY to that map frame (never exiting VauPlay Auto or kicking the map app off its root).
 *  3) If already at Map root -> consume silently (NEVER call finish() or super.onBackPressed()).
 */
public final class VauPlayBackController {

    private static volatile MutableState<Boolean> sQuickPopoverState = null;
    private static volatile WebView sActiveWebView = null;
    private static volatile AppLauncher sLastLauncher = null;
    private static volatile int sLastSlot = -1;
    private static final java.util.concurrent.ConcurrentHashMap<Integer, Integer> sSlotDisplayIds =
            new java.util.concurrent.ConcurrentHashMap<>();

    private static final Function0<Unit> DOCK_BACK_ACTION = new Function0<Unit>() {
        @Override
        public Unit invoke() {
            handleDockOrSystemBack(null, VauPlayVip3State.getCarRuntime(), false, true);
            return Unit.INSTANCE;
        }
    };

    private VauPlayBackController() {}

    public static void recordEmbeddedTarget(AppLauncher launcher, int slot, int displayId) {
        if (launcher != null) sLastLauncher = launcher;
        if (slot >= 0) sLastSlot = slot;
        if (slot >= 0 && displayId > 0) {
            sSlotDisplayIds.put(Integer.valueOf(slot), Integer.valueOf(displayId));
        }
    }

    public static AppLauncher getLastLauncher() {
        return sLastLauncher;
    }

    public static int getLastSlot() {
        return sLastSlot;
    }

    public static int getSlotDisplayId(int slot) {
        Integer id = sSlotDisplayIds.get(Integer.valueOf(slot));
        return id != null ? id.intValue() : -1;
    }

    public static void syncQuickPopoverState(MutableState<Boolean> state) {
        sQuickPopoverState = state;
    }

    public static void setActiveWebView(WebView webView) {
        sActiveWebView = webView;
    }

    public static Function0<Unit> dockBackAction() {
        return DOCK_BACK_ACTION;
    }

    /**
     * Called from CarPreviewActivity$onCreate$4.handleOnBackPressed().
     * NEVER calls finish() while on Dashboard.
     */
    public static void handleSystemBack(Activity activity, Object runtimeObj) {
        handleDockOrSystemBack(activity, runtimeObj, true, false);
    }

    /**
     * Called from CarRuntime.back() on Dashboard as well, ensuring ProjectionDisplay Back button
     * obeys the same overlay -> sub-screen -> consume-root rule.
     */
    public static boolean handleDashboardRuntimeBack(Object runtimeObj) {
        return handleOverlayOrMapSubBack(null, runtimeObj, false);
    }

    private static void handleDockOrSystemBack(Activity activity, Object runtimeObj, boolean allowNonDashboardRuntimeBack, boolean isDockTap) {
        // Check if currently on CarScreen.Dashboard
        boolean isDashboard = isScreenDashboard(runtimeObj);
        if (!isDashboard) {
            // Priority 1 still closes any custom VauPlay overlay first
            if (closeAnyOpenOverlay()) return;
            if (allowNonDashboardRuntimeBack && runtimeObj != null) {
                try {
                    runtimeObj.getClass().getMethod("back").invoke(runtimeObj);
                    return;
                } catch (Throwable ignored) {
                }
            }
            // Fallback to VIP3 legacy back if needed
            Function0<Unit> legacy = VauPlayVip3State.backAction();
            if (legacy != null) legacy.invoke();
            return;
        }

        // We ARE on Map Dashboard: NEVER call activity.finish()!
        handleOverlayOrMapSubBack(activity, runtimeObj, isDockTap);
    }

    private static boolean handleOverlayOrMapSubBack(Activity activity, Object runtimeObj, boolean isDockTap) {
        // 1) Close open keyboard / overlays / popups first
        if (closeAnyOpenOverlay()) {
            return true;
        }

        // 2) Check WebView back if a WebView is attached inside Dashboard
        WebView wv = sActiveWebView;
        if (wv != null && wv.canGoBack()) {
            try {
                wv.goBack();
                return true;
            } catch (Throwable ignored) {
            }
        }

        // 3) Dispatch KEYCODE_BACK into the hosted VirtualDisplay slot!
        //    When user taps the dock "Quay lại" button, forward Back so single-Activity in-app
        //    search screens (Google Maps / Waze / YouTube Morphe) exit search cleanly.
        //    Safeguard: if the app WAS at root and Back finished/emptied the VirtualDisplay task
        //    (leaving a black empty launcher frame), immediately relaunch activePkg back into it!
        final Context ctx = activity != null ? activity : resolveContext(runtimeObj);
        final AppLauncher al = sLastLauncher;
        final int slot = sLastSlot;
        final int dispId = getSlotDisplayId(slot);
        final String activePkg = resolveActiveDashboardPkg(runtimeObj);
        android.util.Log.i("VauPlayBack", "mapBack isDockTap=" + isDockTap + " slot=" + slot + " disp=" + dispId + " al=" + (al != null) + " pkg=" + activePkg);

        if (al != null && slot >= 0 && (isDockTap || isHostedTaskNotAtRoot(ctx, al, slot))) {
            final boolean checkBlackFrameAfter = isDockTap && dispId > 0;
            Thread t = new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        if (checkBlackFrameAfter && !isDisplayVisibleViaAdb(ctx, dispId)) {
                            android.util.Log.i("VauPlayBack", "display empty/black -> restoring " + activePkg);
                            restoreDashboardApp(ctx, dispId, activePkg);
                            return;
                        }
                        long now = SystemClock.uptimeMillis();
                        al.key(now, 0, 4, slot);
                        try { Thread.sleep(20L); } catch (InterruptedException ignored) {}
                        al.key(now + 20L, 1, 4, slot);
                        if (checkBlackFrameAfter) {
                            try { Thread.sleep(450L); } catch (InterruptedException ignored) {}
                            if (!isDisplayVisibleViaAdb(ctx, dispId)) {
                                android.util.Log.w("VauPlayBack", "app exited on Back -> restoring " + activePkg + " onto disp=" + dispId);
                                restoreDashboardApp(ctx, dispId, activePkg);
                            }
                        }
                    } catch (Throwable ignored) {
                    }
                }
            }, "vau-map-sub-back");
            t.setDaemon(true);
            t.start();
            return true;
        }

        // 4) Already at Map Dashboard root -> consume completely without finish()!
        return true;
    }

    private static String resolveActiveDashboardPkg(Object runtimeObj) {
        try {
            if (runtimeObj != null) {
                Object ui = runtimeObj.getClass().getMethod("getUi").invoke(runtimeObj);
                if (ui instanceof CarUiState) {
                    String p = ((CarUiState) ui).getDashboardNavPkg();
                    if (p != null && !p.isEmpty()) return p;
                }
            }
        } catch (Throwable ignored) {}
        return "com.google.android.apps.maps";
    }

    /**
     * Android 14/15-accurate visibility check using AdbBridge (uid=2000).
     * Returns false when the VirtualDisplay has NO visible task / NO resumed activity (black/grey frame!).
     */
    private static boolean isDisplayVisibleViaAdb(Context ctx, int displayId) {
        if (ctx == null || displayId <= 0) return true;
        try {
            Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
            Object inst = adbCls.getField("INSTANCE").get(null);
            Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
            String cmd = "dumpsys activity activities | grep -E 'Display #|visible=true|topResumedActivity'";
            Object res = shellM.invoke(inst, ctx.getApplicationContext(), cmd, 1800L);
            if (res == null) return true;
            String out = res.toString();
            if (out.isEmpty()) return true;

            String targetHdr = "Display #" + displayId + " ";
            int start = out.indexOf(targetHdr);
            if (start < 0) return false;
            int nextDisp = out.indexOf("Display #", start + targetHdr.length());
            String section = (nextDisp > start) ? out.substring(start, nextDisp) : out.substring(start);
            boolean hasVisible = section.contains("visible=true") || section.contains("topResumedActivity=");
            android.util.Log.i("VauPlayBack", "disp=" + displayId + " hasVisible=" + hasVisible);
            return hasVisible;
        } catch (Throwable t) {
            return true;
        }
    }

    /**
     * Public anti-black-frame helper (also used after canceling Waze/Maps navigation).
     */
    public static void ensureAppVisibleAfterDelay(final Context ctx, final String pkg, final long delayMs) {
        if (ctx == null || pkg == null || pkg.isEmpty()) return;
        final int dispId = getSlotDisplayId(sLastSlot);
        if (dispId <= 0) return;
        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                try {
                    if (delayMs > 0) Thread.sleep(delayMs);
                    if (!isDisplayVisibleViaAdb(ctx, dispId)) {
                        android.util.Log.w("VauPlayBack", "display empty after action -> restoring " + pkg + " onto disp=" + dispId);
                        restoreDashboardApp(ctx, dispId, pkg);
                    }
                } catch (Throwable ignored) {}
            }
        }, "vau-restore-guard");
        t.setDaemon(true);
        t.start();
    }

    private static void restoreDashboardApp(final Context ctx, final int dispId, final String pkg) {
        final String target = (pkg != null && !pkg.isEmpty()) ? pkg : "com.google.android.apps.maps";
        // Resolve exact MAIN/LAUNCHER component so third-party apps (Zalo, YT Morphe, microG Maps, Waze Mod)
        // reliably relaunch into the exact VirtualDisplay on Android 15!
        String flatComp = null;
        if (ctx != null) {
            try {
                android.content.Intent li = ctx.getPackageManager().getLaunchIntentForPackage(target);
                if (li != null && li.getComponent() != null) {
                    flatComp = li.getComponent().flattenToShortString();
                }
            } catch (Throwable ignored) {}
        }
        // 1) Immediate shell relaunch back into the exact VirtualDisplay (uid=2000)
        if (ctx != null && dispId > 0) {
            try {
                Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                Object inst = adbCls.getField("INSTANCE").get(null);
                Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
                String cmd;
                if (flatComp != null && !flatComp.isEmpty()) {
                    cmd = "am start --display " + dispId
                            + " -f 0x10200000 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n "
                            + flatComp;
                } else {
                    cmd = "am start --display " + dispId
                            + " -f 0x10200000 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "
                            + target;
                }
                shellM.invoke(inst, ctx.getApplicationContext(), cmd, 2500L);
                android.util.Log.i("VauPlayBack", "relaunch cmd=" + cmd);
            } catch (Throwable ignored) {}
        }
        // 2) Also re-sync CarRuntime dashboard slot cleanly on UI thread
        new android.os.Handler(android.os.Looper.getMainLooper()).post(new Runnable() {
            @Override public void run() {
                try {
                    Object rt = VauPlayVip3State.getCarRuntime();
                    if (rt != null) {
                        Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                        if (actions != null) {
                            actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, target);
                            return;
                        }
                    }
                    VauPlayVip3State.homeAction().invoke();
                } catch (Throwable ignored) {}
            }
        });
    }

    public static boolean closeCheckOnly() {
        if (VauPlayGlobalKeyboard.isOpen()) return true;
        if (VauPlayDestSearchOverlay.isOpen()) return true;
        if (VauPlayRightDockPicker.isOpen()) return true;
        if (VauPlayVip3State.isVolumePanelVisible()) return true;
        MutableState<Boolean> pop = sQuickPopoverState;
        return pop != null && Boolean.TRUE.equals(pop.getValue());
    }

    public static boolean closeAnyOpenOverlay() {
        if (VauPlayGlobalKeyboard.isOpen()) {
            VauPlayGlobalKeyboard.hide();
            return true;
        }
        if (VauPlayDestSearchOverlay.isOpen()) {
            VauPlayDestSearchOverlay.close();
            return true;
        }
        if (VauPlayRightDockPicker.isOpen()) {
            VauPlayRightDockPicker.close();
            return true;
        }
        if (VauPlayVip3State.isVolumePanelVisible()) {
            VauPlayVip3State.closeVolumePanel();
            return true;
        }
        MutableState<Boolean> pop = sQuickPopoverState;
        if (pop != null && Boolean.TRUE.equals(pop.getValue())) {
            try {
                pop.setValue(Boolean.FALSE);
                return true;
            } catch (Throwable ignored) {
            }
        }
        return false;
    }

    private static boolean isHostedTaskNotAtRoot(Context ctx, AppLauncher al, int slot) {
        if (ctx == null || al == null || slot < 0) return false;
        try {
            int displayId = getSlotDisplayId(slot);
            if (displayId <= 0) return false;

            ActivityManager am = (ActivityManager) ctx.getSystemService(Context.ACTIVITY_SERVICE);
            if (am == null) return false;
            @SuppressWarnings("deprecation")
            List<ActivityManager.RunningTaskInfo> tasks = am.getRunningTasks(30);
            if (tasks == null) return false;

            Field fDisplayId = null;
            try { fDisplayId = TaskInfo.class.getField("displayId"); } catch (Throwable ignored) {}
            Field fNumActs = null;
            try { fNumActs = TaskInfo.class.getField("numActivities"); } catch (Throwable ignored) {}

            for (ActivityManager.RunningTaskInfo info : tasks) {
                if (info == null) continue;
                int tDisp = -1;
                if (fDisplayId != null) {
                    try { tDisp = fDisplayId.getInt(info); } catch (Throwable ignored) {}
                }
                if (tDisp != displayId) continue;

                int numActs = 1;
                if (fNumActs != null) {
                    try { numActs = fNumActs.getInt(info); } catch (Throwable ignored) {}
                }
                if (numActs > 1) return true;

                ComponentName base = info.baseActivity;
                ComponentName top = info.topActivity;
                if (base != null && top != null && !base.equals(top)) {
                    return true;
                }
                // Found task on that VirtualDisplay and it is at root!
                return false;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    private static boolean isScreenDashboard(Object runtimeObj) {
        if (runtimeObj == null) return true;
        try {
            Object ui = runtimeObj.getClass().getMethod("getUi").invoke(runtimeObj);
            if (ui instanceof CarUiState) {
                Object screen = ((CarUiState) ui).getScreen();
                if (screen != null) {
                    return screen.getClass().getName().endsWith("Dashboard");
                }
            }
        } catch (Throwable ignored) {
        }
        return true;
    }

    private static Context resolveContext(Object rt) {
        if (rt == null) return null;
        try {
            Object c = rt.getClass().getMethod("getContext").invoke(rt);
            if (c instanceof Context) return (Context) c;
        } catch (Throwable ignored) {
        }
        return null;
    }
}
