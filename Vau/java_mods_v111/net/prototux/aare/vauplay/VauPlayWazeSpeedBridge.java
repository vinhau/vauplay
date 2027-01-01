package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.Notification;
import android.appwidget.AppWidgetHost;
import android.appwidget.AppWidgetHostView;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProviderInfo;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.ServiceConnection;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Binder;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Parcel;
import android.os.Parcelable;
import android.service.notification.StatusBarNotification;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.RemoteViews;
import android.widget.TextView;

import java.lang.ref.WeakReference;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import net.prototux.aare.DiagLog;
import net.prototux.aare.car.VietmapSpeed;

/**
 * Native Waze Mod Data API + Widget + Notification + Broadcast bridge (VauPlay Auto v1.4.2).
 *
 * Priority order:
 * 1) Official Waze Mod Binder API (com.wazemod.api.action.BIND -> com.waze/.gw.WazeModDataService):
 *    - Descriptor: com.wazemod.api.IWazeModData (2=GET_API_VERSION, 3=GET_SNAPSHOT,
 *      4=REGISTER_LISTENER, 5=UNREGISTER_LISTENER)
 *    - Callback: com.wazemod.api.IWazeModListener (2=ON_UPDATE Bundle, 3=ON_REVOKED)
 *    - Consent: com.wazemod.api.action.REQUEST_ACCESS launched via Activity.startActivityForResult
 *      (required because ApiConsentActivity checks getCallingPackage()).
 * 2) Legacy AppWidgetHost (exact IDs osw_current_speed_tv & speed_limit_widget_text_view).
 * 3) Expanded BroadcastReceiver (RECEIVER_EXPORTED on API 33+).
 * 4) NotificationListenerService (extras + contentView/bigContentView RemoteViews).
 */
public final class VauPlayWazeSpeedBridge {
    public static final String PKG_CHISADIN = "com.chisadin.linhtinh";
    public static final String PKG_WAZEMOD_ALT = "com.chisadin.wazemod";
    public static final String PKG_WAZE = "com.waze";
    public static final String PKG_VIETMAP_LIVE = "vn.vietmap.live";
    public static final String PKG_GOFA = "com.gofa.mobile";
    public static final String PKG_AIMAPS = "vn.aimap.android.app";

    public static final String WAZEMOD_ACTION_BIND = "com.wazemod.api.action.BIND";
    public static final String WAZEMOD_ACTION_REQUEST_ACCESS = "com.wazemod.api.action.REQUEST_ACCESS";
    private static final String WAZEMOD_DESCRIPTOR = "com.wazemod.api.IWazeModData";
    private static final String WAZEMOD_LISTENER_DESCRIPTOR = "com.wazemod.api.IWazeModListener";

    private static final int TX_GET_API_VERSION = 2;
    private static final int TX_GET_SNAPSHOT = 3;
    private static final int TX_REGISTER_LISTENER = 4;
    private static final int TX_UNREGISTER_LISTENER = 5;

    private static final int CB_ON_UPDATE = 2;
    private static final int CB_ON_REVOKED = 3;

    public static final int REQ_WAZEMOD_ACCESS = 0x5741;

    private static final String PREFS_NAME = "vietmap_speed";
    private static final String KEY_WIDGET_ID = "widget_id";
    private static final String KEY_CACHED_LIMIT = "cached_limit_kmh";
    private static final int HOST_ID = 0x4c5843;

    private static final int STATUS_NOT_INSTALLED = 1;
    private static final int STATUS_NO_WIDGET = 2;
    private static final int STATUS_NO_PERMISSION = 3;
    private static final int STATUS_READY = 4;

    private static final String[] SPEED_ID_NAMES = {
            "osw_current_speed_tv",
            "current_speed_textview",
            "current_speed",
            "speed_tv",
            "tv_speed",
            "widget_speed",
            "speed_value",
            "cur_speed"
    };

    private static final String[] LIMIT_ID_NAMES = {
            "speed_limit_widget_text_view",
            "warning_speed_limit",
            "warning_speed_limit_widget_text_view",
            "speed_limit_tv",
            "tv_speed_limit",
            "speed_limit",
            "max_speed",
            "limit_tv",
            "speed_limit_value",
            "limit_value",
            "speed_sign_text"
    };

    private static final String[] SPEED_EXTRA_KEYS = {
            "speed", "current_speed", "speed_kmh", "cur_speed", "osw_speed"
    };

    private static final String[] LIMIT_EXTRA_KEYS = {
            "speed_limit", "limit", "max_speed", "limit_kmh", "sign_limit", "road_limit"
    };

    private static final String[] BROADCAST_ACTIONS = {
            "com.chisadin.linhtinh.SPEED_UPDATE",
            "com.chisadin.linhtinh.SPEED",
            "com.chisadin.linhtinh.ACTION_SPEED_UPDATE",
            "com.chisadin.wazemod.SPEED_UPDATE",
            "com.chisadin.wazemod.ACTION_SPEED",
            "com.waze.SPEED_UPDATE",
            "com.waze.ACTION_SPEED",
            "net.prototux.aare.WAZE_SPEED",
            "com.vauplay.auto.WAZE_SPEED"
    };

    private static final Pattern LIMIT_TEXT_PATTERN = Pattern.compile(
            "(?:gi\u1edbi\\s*h\u1ea1n(?:\\s*t\u1ed1c\\s*\u0111\u1ed9)?|t\u1ed1c\\s*\u0111\u1ed9\\s*t\u1ed1i\\s*\u0111a|t\u1ed1i\\s*\u0111a|speed\\s*limit|max\\s*speed|limit|bi\u1ec3n\\s*b\u00e1o|<=)\\s*[:=]?\\s*(\\d{2,3})(?:\\s*km/?h)?",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE
    );

    private static final Pattern SPEED_TEXT_PATTERN = Pattern.compile(
            "(?:t\u1ed1c\\s*\u0111\u1ed9\\s*hi\u1ec7n\\s*t\u1ea1i|hi\u1ec7n\\s*t\u1ea1i|current\\s*speed|speed)\\s*[:=]?\\s*(\\d{1,3})\\s*(?:km/?h)?",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE
    );

    private static final Pattern KMH_PATTERN = Pattern.compile("(\\d{2,3})\\s*km/?h", Pattern.CASE_INSENSITIVE);
    private static final Pattern NUMBER_PATTERN = Pattern.compile("\\d{1,3}");

    private static final Object LOCK = new Object();
    private static volatile Handler sMain = null;

    private static volatile boolean sActive = false;
    private static volatile Context sAppCtx = null;
    private static volatile WeakReference<Activity> sActivityRef = null;

    // Native Waze Mod Data API state
    private static volatile IBinder sApiBinder = null;
    private static volatile boolean sApiBound = false;
    private static volatile boolean sApiRegistered = false;
    private static volatile boolean sApiNeedsConsent = false;
    private static volatile boolean sConsentPromptedThisSession = false;
    private static volatile String sApiPkg = null;
    private static volatile ServiceConnection sApiConn = null;
    private static volatile IBinder sListenerBinder = null;
    private static volatile String sLastStreet = null;
    private static volatile boolean sLastOverspeed = false;

    // Legacy Widget / Broadcast / Location state
    private static volatile AppWidgetHost sHost = null;
    private static volatile AppWidgetHostView sHostView = null;
    private static volatile BroadcastReceiver sReceiver = null;
    private static volatile LocationListener sLocListener = null;

    // Live readings & LuxCar alert chime state
    private static volatile Integer sLastSpeedKmh = null;
    private static volatile Integer sLastLimitKmh = null;
    private static volatile long sLastLimitTs = 0L;
    private static volatile long sLastWazeLimitTs = 0L;
    private static volatile long sLastOsmQueryTs = 0L;
    private static volatile double sLastOsmLat = Double.NaN;
    private static volatile double sLastOsmLon = Double.NaN;
    private static volatile boolean sOsmInFlight = false;
    private static volatile long sLastSpeedTs = 0L;
    private static volatile long sLastSnapshotTs = 0L;
    private static volatile long sLastEnsureWazeTs = 0L;
    private static volatile long sLastOverspeedAlertTs = 0L;
    private static volatile long sLastCameraAlertTs = 0L;
    private static volatile String sLastCameraAlertKey = "";
    private static volatile int sLastStatus = -1;

    private static final Runnable API_RETRY_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            if (!sActive || sApiRegistered) return;
            Context ctx = sAppCtx;
            if (ctx != null) {
                if (!sApiBound) {
                    bindWazeModApi(ctx);
                } else if (sApiNeedsConsent && sApiBinder != null) {
                    trySubscribeApi(sApiBinder);
                }
            }
        }
    };

    private static final Runnable POLL_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            if (!sActive) return;
            AppWidgetHostView hv = sHostView;
            Context ctx = sAppCtx;
            if (hv != null && ctx != null) {
                try {
                    extractFromView(hv, ctx);
                } catch (Throwable ignored) {
                }
            }
            // Keep polling Waze Mod Binder snapshot AND auto-reconnect/autostart silently when disconnected!
            final IBinder api = sApiBinder;
            long now = System.currentTimeMillis();
            if (api != null && sApiBound && sApiRegistered) {
                Thread pt = new Thread(new Runnable() {
                    @Override public void run() {
                        try {
                            Bundle snap = queryApiSnapshot(api);
                            if (snap != null) handleWazeModSnapshot(snap);
                        } catch (Throwable t) {
                            log("[WazeBridge] poll err: " + t.getMessage());
                        }
                    }
                }, "vau-waze-poll");
                pt.setDaemon(true);
                pt.start();
                if (sLastSnapshotTs > 0 && (now - sLastSnapshotTs) > 15_000L && ctx != null) {
                    ensureWazeModStartedWithMaps(ctx);
                }
            } else if (ctx != null) {
                // Disconnected from Waze Mod / Vietmap -> silently rebind & wake in background!
                if (!sApiBound) {
                    bindWazeModApi(ctx);
                }
                if ((now - sLastLimitTs) > 15_000L) {
                    ensureWazeModStartedWithMaps(ctx);
                }
            }
            // Clear stale speed limit only if disconnected past 45s
            if (sLastLimitKmh != null && !sApiRegistered && (now - sLastLimitTs) > 45_000L) {
                sLastLimitKmh = null;
                publishLatest();
            }
            if (sActive) {
                main().postDelayed(this, 2500L);
            }
        }
    };

    private VauPlayWazeSpeedBridge() {
    }

    private static Handler main() {
        Handler h = sMain;
        if (h == null) {
            h = new Handler(Looper.getMainLooper());
            sMain = h;
        }
        return h;
    }

    public static Integer getLastSpeedKmh() {
        return sLastSpeedKmh;
    }

    public static Integer getLastLimitKmh() {
        // Show speed limit ONLY when connected to a live source (Waze Mod Binder / recent broadcast/widget/notif);
        // when disconnected or stale, return null so the badge shows "--" as before!
        long now = System.currentTimeMillis();
        boolean hasLiveLimit = sLastLimitKmh != null && (sLastLimitTs > 0 && (now - sLastLimitTs) < 45_000L);
        if (sApiRegistered && sLastLimitKmh != null) return sLastLimitKmh;
        if (hasLiveLimit) return sLastLimitKmh;
        return null;
    }

    public static String getLastStreet() {
        return sLastStreet;
    }

    public static boolean isLastOverspeed() {
        return sLastOverspeed;
    }

    public static void attachActivityAndStart(Activity activity) {
        if (activity == null) return;
        sActivityRef = new WeakReference<>(activity);
        start(activity);
    }

    public static void detachActivity(Activity activity) {
        WeakReference<Activity> ref = sActivityRef;
        if (ref != null && ref.get() == activity) {
            sActivityRef = null;
        }
    }

    public static void onFocusGained(Activity activity) {
        if (activity == null) return;
        sActivityRef = new WeakReference<>(activity);
        if (sApiNeedsConsent && sApiBinder != null) {
            trySubscribeApi(sApiBinder);
        } else if (!sActive) {
            start(activity);
        }
    }

    public static void requestWazeModConsentIfNeeded(Activity activity) {
        if (activity == null) return;
        String pkg = findWazeModApiPackage(activity);
        if (pkg == null) return;
        if (sConsentPromptedThisSession) return;
        sConsentPromptedThisSession = true;
        try {
            Intent intent = new Intent(WAZEMOD_ACTION_REQUEST_ACCESS);
            intent.setPackage(pkg);
            activity.startActivityForResult(intent, REQ_WAZEMOD_ACCESS);
            log("[WazeBridge] launched REQUEST_ACCESS for " + pkg);
        } catch (Throwable t) {
            log("[WazeBridge] REQUEST_ACCESS failed: " + t.getMessage());
        }
    }

    public static Intent createApiConsentIntent(Context ctx) {
        String pkg = findWazeModApiPackage(ctx);
        if (pkg == null) return null;
        Intent intent = new Intent(WAZEMOD_ACTION_REQUEST_ACCESS);
        intent.setPackage(pkg);
        return intent;
    }

    public static String findWazeModApiPackage(Context ctx) {
        if (ctx == null) return null;
        PackageManager pm = ctx.getPackageManager();
        if (pm == null) return null;
        String[] candidates = {safeSpeedPkg(ctx), PKG_WAZE, PKG_CHISADIN, PKG_WAZEMOD_ALT};
        for (String pkg : candidates) {
            if (pkg == null || pkg.isEmpty()) continue;
            try {
                Intent probe = new Intent(WAZEMOD_ACTION_BIND);
                probe.setPackage(pkg);
                if (pm.resolveService(probe, 0) != null) {
                    return pkg;
                }
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    public static boolean isWazePackage(Context ctx, String pkg) {
        if (pkg == null || pkg.isEmpty()) return false;
            if (PKG_CHISADIN.equals(pkg) || PKG_WAZEMOD_ALT.equals(pkg) || PKG_WAZE.equals(pkg)
                    || PKG_VIETMAP_LIVE.equals(pkg) || PKG_GOFA.equals(pkg) || PKG_AIMAPS.equals(pkg)) {
                return true;
            }
            String low = pkg.toLowerCase(Locale.ROOT);
            if (low.contains("wazemod") || low.contains("chisadin") || low.contains("vietmap") || low.contains("gofa")) {
                return true;
            }
        try {
            if (ctx != null) {
                String sel = VauPlayMods.getSpeedAppPackage(ctx);
                if (sel != null && !sel.isEmpty() && sel.equals(pkg)) {
                    return true;
                }
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    public static boolean isInstalled(Context ctx) {
        if (ctx == null) return false;
        PackageManager pm = ctx.getPackageManager();
        if (pm == null) return false;
        String[] pkgs = new String[]{safeSpeedPkg(ctx), PKG_CHISADIN, PKG_WAZEMOD_ALT, PKG_WAZE, PKG_VIETMAP_LIVE};
        for (String p : pkgs) {
            if (p == null || p.isEmpty()) continue;
            try {
                pm.getPackageInfo(p, 0);
                return true;
            } catch (Throwable ignored) {
            }
        }
        return false;
    }

    public static void switchSpeedSource(Context rawCtx) {
        if (rawCtx == null) return;
        try {
            stop();
        } catch (Throwable ignored) {
        }
        try {
            start(rawCtx);
            VietmapSpeed.publishStatus(computeStatusCode(rawCtx.getApplicationContext()));
            publishLatest();
        } catch (Throwable ignored) {
        }
    }

    private static String safeSpeedPkg(Context ctx) {
        try {
            return VauPlayMods.getSpeedAppPackage(ctx);
        } catch (Throwable ignored) {
            return PKG_CHISADIN;
        }
    }

    public static AppWidgetProviderInfo findProvider(Context ctx) {
        if (ctx == null) return null;
        try {
            AppWidgetManager awm = AppWidgetManager.getInstance(ctx);
            if (awm == null) return null;
            List<AppWidgetProviderInfo> providers = awm.getInstalledProviders();
            if (providers == null || providers.isEmpty()) return null;

            String preferred = safeSpeedPkg(ctx);
            AppWidgetProviderInfo matchChisadin = null;
            AppWidgetProviderInfo matchPreferred = null;
            AppWidgetProviderInfo matchAlt = null;
            AppWidgetProviderInfo matchWaze = null;
            AppWidgetProviderInfo matchFallback = null;

            for (AppWidgetProviderInfo info : providers) {
                if (info == null || info.provider == null) continue;
                String pkg = info.provider.getPackageName();
                String cls = info.provider.getClassName();
                if (pkg == null) continue;
                String lowCls = cls != null ? cls.toLowerCase(Locale.ROOT) : "";
                boolean isSpeedCls = lowCls.contains("speed");

                if (PKG_VIETMAP_LIVE.equals(pkg)) {
                    if ("vn.vietmap.live.homewidget.VMAlertWidgetProvider".equals(cls)) {
                        return info;
                    }
                    if (isSpeedCls || matchChisadin == null) matchChisadin = info;
                } else if (PKG_CHISADIN.equals(pkg)) {
                    if (isSpeedCls || matchChisadin == null) matchChisadin = info;
                } else if (preferred != null && preferred.equals(pkg)) {
                    if (isSpeedCls || matchPreferred == null) matchPreferred = info;
                } else if (PKG_WAZEMOD_ALT.equals(pkg)) {
                    if (isSpeedCls || matchAlt == null) matchAlt = info;
                } else if (PKG_WAZE.equals(pkg)) {
                    if (isSpeedCls || matchWaze == null) matchWaze = info;
                } else if (lowCls.contains("speedwidget") || lowCls.contains("speedlimit")) {
                    if (matchFallback == null) matchFallback = info;
                }
            }

            if (matchChisadin != null) return matchChisadin;
            if (matchPreferred != null) return matchPreferred;
            if (matchAlt != null) return matchAlt;
            if (matchWaze != null) return matchWaze;
            return matchFallback;
        } catch (Throwable ignored) {
            return null;
        }
    }

    public static VietmapSpeed.Status getStatus(Context ctx) {
        int code = computeStatusCode(ctx);
        switch (code) {
            case STATUS_NOT_INSTALLED:
                return VietmapSpeed.Status.NOT_INSTALLED;
            case STATUS_NO_WIDGET:
                return VietmapSpeed.Status.NO_WIDGET;
            case STATUS_NO_PERMISSION:
                return VietmapSpeed.Status.NO_PERMISSION;
            case STATUS_READY:
                return VietmapSpeed.Status.READY;
            default:
                return VietmapSpeed.Status.OFF;
        }
    }

    private static int computeStatusCode(Context ctx) {
        if (ctx == null || !isInstalled(ctx)) return STATUS_NOT_INSTALLED;
        if (sApiRegistered) return STATUS_READY;
        if (sApiNeedsConsent) return STATUS_NO_PERMISSION;
        if (sLastLimitKmh != null && (System.currentTimeMillis() - sLastLimitTs) < 60_000L) {
            return STATUS_READY;
        }
        String apiPkg = findWazeModApiPackage(ctx);
        if (apiPkg != null) {
            return sApiBound ? STATUS_NO_PERMISSION : STATUS_NO_PERMISSION;
        }
        AppWidgetProviderInfo info = findProvider(ctx);
        if (info == null || info.provider == null) return STATUS_NO_WIDGET;
        try {
            AppWidgetManager awm = AppWidgetManager.getInstance(ctx);
            if (awm == null) return STATUS_NO_PERMISSION;
            SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            int wid = sp.getInt(KEY_WIDGET_ID, -1);
            if (wid != -1) {
                AppWidgetProviderInfo cur = awm.getAppWidgetInfo(wid);
                if (cur != null && info.provider.equals(cur.provider)) {
                    return STATUS_READY;
                }
            }
            return STATUS_NO_PERMISSION;
        } catch (Throwable ignored) {
            return STATUS_NO_PERMISSION;
        }
    }

    private static void publishStatusIfChanged(int code) {
        if (sLastStatus != code) {
            sLastStatus = code;
            try {
                VietmapSpeed.publishStatus(code);
            } catch (Throwable ignored) {
            }
        }
    }

    public static void start(Context rawCtx) {
        if (rawCtx == null) return;
        final Context ctx = rawCtx.getApplicationContext();
        sAppCtx = ctx;

        if (!isInstalled(ctx)) {
            setupLocationFallback(ctx);
            publishStatusIfChanged(STATUS_NOT_INSTALLED);
            return;
        }

        synchronized (LOCK) {
            if (sActive) {
                if (!sApiBound) {
                    bindWazeModApi(ctx);
                } else if (sApiNeedsConsent && sApiBinder != null) {
                    trySubscribeApi(sApiBinder);
                }
                publishStatusIfChanged(computeStatusCode(ctx));
                publishLatest();
                return;
            }
            sActive = true;
        }

        // 1) Register expanded broadcast receiver
        registerReceiverSafe(ctx);

        // 2) Bind native Waze Mod Data Service API (v5.27+ official Binder IPC)
        boolean apiAvailable = bindWazeModApi(ctx);

        // 3) Legacy widget host fallback (for older com.chisadin.linhtinh widget builds)
        if (!apiAvailable || findProvider(ctx) != null) {
            setupWidgetHost(ctx);
        }

        // 4) Lightweight GPS speed fallback (never overwrites speed limit)
        setupLocationFallback(ctx);

        // 5) Periodic widget view poll
        main().removeCallbacks(POLL_RUNNABLE);
        main().postDelayed(POLL_RUNNABLE, 600L);

        // 6) Silently ensure Waze Mod keep-alive service is running in background when Maps opens
        ensureWazeModStartedWithMaps(ctx);

        log("[WazeBridge] started apiAvailable=" + apiAvailable + " status=" + sLastStatus);
    }

    /**
     * Automatically wakes Waze Mod (com.chisadin.linhtinh / com.chisadin.wazemod) OR Vietmap Live
     * (vn.vietmap.live) silently in the background whenever disconnected so live speed limits and
     * ALL road/camera alerts stream continuously without stealing screen focus from Maps / VauPlay.
     */
    public static void ensureWazeModStartedWithMaps(final Context rawCtx) {
        if (rawCtx == null) return;
        long now = System.currentTimeMillis();
        if (now - sLastEnsureWazeTs < 25_000L) return;
        sLastEnsureWazeTs = now;
        final Context ctx = rawCtx.getApplicationContext();

        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                try {
                    String wazePkg = findWazeModApiPackage(ctx);
                    String targetPkg = (wazePkg != null && !wazePkg.isEmpty()) ? wazePkg : findInstalledSpeedApp(ctx);
                    if (targetPkg == null || targetPkg.isEmpty()) return;

                    // 1) Always attempt Binder bindService first (instant, zero UI flicker)
                    if (wazePkg != null && (!sApiBound || sApiBinder == null)) {
                        main().post(new Runnable() {
                            @Override public void run() { bindWazeModApi(ctx); }
                        });
                    }

                    // 2) Check via AdbBridge if the speed app process is alive
                    Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                    Object inst = adbCls.getField("INSTANCE").get(null);
                    java.lang.reflect.Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);

                    String pidOut = String.valueOf(shellM.invoke(inst, ctx, "pidof " + targetPkg, 1800L)).trim();
                    boolean alive = !pidOut.isEmpty() && pidOut.matches(".*\\d+.*");
                    if (alive && sApiRegistered && (System.currentTimeMillis() - sLastSnapshotTs) < 15_000L) {
                        return;
                    }

                    if (!alive) {
                        log("[WazeBridge] speed app disconnected (" + targetPkg + ") -> waking silently in background");
                        // Record current VauPlay foreground activity so we return focus cleanly if needed
                        String topAct = findCurrentVauPlayActivity(ctx, shellM, inst);

                        // Launch target silently so its engine/GPS/alerts service boots on Android 14/15
                        String comp = resolveLauncherComponent(ctx, targetPkg);
                        if (comp != null) {
                            shellM.invoke(inst, ctx, "am start --activity-no-animation -n " + comp, 2500L);
                        } else {
                            shellM.invoke(inst, ctx, "monkey -p " + targetPkg + " -c android.intent.category.LAUNCHER 1", 2500L);
                        }

                        // Wait briefly for Waze Mod / Vietmap to spawn its background alert service, then return focus
                        try { Thread.sleep(900L); } catch (InterruptedException ignored) {}
                        if (topAct != null && !topAct.isEmpty()) {
                            shellM.invoke(inst, ctx, "am start --activity-no-animation --activity-reorder-to-front -n " + topAct, 2200L);
                        }
                        log("[WazeBridge] auto-woke " + targetPkg + " & restored " + topAct);
                    }

                    // 3) Rebind Binder (Waze Mod) and refresh widget host (Vietmap Live)
                    try { Thread.sleep(700L); } catch (InterruptedException ignored) {}
                    main().post(new Runnable() {
                        @Override public void run() {
                            if (findWazeModApiPackage(ctx) != null) {
                                bindWazeModApi(ctx);
                            } else if (sHost == null && findProvider(ctx) != null) {
                                setupWidgetHost(ctx);
                            }
                        }
                    });
                } catch (Throwable ex) {
                    log("[WazeBridge] ensureSpeedApp err: " + ex.getMessage());
                }
            }
        }, "vau-speed-autostart");
        t.setDaemon(true);
        t.start();
    }

    private static String findInstalledSpeedApp(Context ctx) {
        if (ctx == null) return null;
        PackageManager pm = ctx.getPackageManager();
        String[] order = {safeSpeedPkg(ctx), PKG_CHISADIN, PKG_WAZEMOD_ALT, PKG_VIETMAP_LIVE, PKG_WAZE};
        for (String p : order) {
            if (p == null || p.isEmpty()) continue;
            try {
                pm.getPackageInfo(p, 0);
                return p;
            } catch (Throwable ignored) {}
        }
        return null;
    }

    private static String resolveLauncherComponent(Context ctx, String pkg) {
        try {
            Intent li = ctx.getPackageManager().getLaunchIntentForPackage(pkg);
            if (li != null && li.getComponent() != null) {
                return li.getComponent().flattenToShortString();
            }
        } catch (Throwable ignored) {}
        return null;
    }

    private static String findCurrentVauPlayActivity(Context ctx, java.lang.reflect.Method shellM, Object inst) {
        try {
            WeakReference<Activity> ref = sActivityRef;
            Activity act = ref != null ? ref.get() : null;
            if (act != null && !act.isFinishing()) {
                return act.getPackageName() + "/" + act.getClass().getName();
            }
        } catch (Throwable ignored) {}
        try {
            String out = String.valueOf(shellM.invoke(inst, ctx,
                    "dumpsys activity activities | grep -E 'topResumedActivity=|mResumedActivity:' | head -n 4", 1800L));
            Matcher m = Pattern.compile("com\\.vauplay\\.auto/[\\w.$]+").matcher(out);
            if (m.find()) return m.group();
        } catch (Throwable ignored) {}
        return null;
    }

    public static void stop() {
        final Context ctx;
        final AppWidgetHost host;
        final BroadcastReceiver recv;
        final LocationListener loc;
        final ServiceConnection conn;
        final IBinder api;
        final IBinder listener;

        synchronized (LOCK) {
            sActive = false;
            ctx = sAppCtx;
            host = sHost;
            recv = sReceiver;
            loc = sLocListener;
            conn = sApiConn;
            api = sApiBinder;
            listener = sListenerBinder;
            sHost = null;
            sHostView = null;
            sReceiver = null;
            sLocListener = null;
            sApiConn = null;
            sApiBinder = null;
            sApiBound = false;
            sApiRegistered = false;
            sApiNeedsConsent = false;
            sConsentPromptedThisSession = false;
        }

        main().removeCallbacks(POLL_RUNNABLE);

        if (api != null && listener != null) {
            try {
                unregisterApiListener(api, listener);
            } catch (Throwable ignored) {
            }
        }
        if (conn != null && ctx != null) {
            try {
                ctx.unbindService(conn);
            } catch (Throwable ignored) {
            }
        }
        if (host != null) {
            main().post(new Runnable() {
                @Override
                public void run() {
                    try {
                        host.stopListening();
                    } catch (Throwable ignored) {
                    }
                }
            });
        }
        if (recv != null && ctx != null) {
            try {
                ctx.unregisterReceiver(recv);
            } catch (Throwable ignored) {
            }
        }
        if (loc != null && ctx != null) {
            try {
                LocationManager lm = (LocationManager) ctx.getSystemService(Context.LOCATION_SERVICE);
                if (lm != null) lm.removeUpdates(loc);
            } catch (Throwable ignored) {
            }
        }
        sLastStatus = -1;
        log("[WazeBridge] stopped");
    }

    // -------------------------------------------------------------------------
    // Native Waze Mod Data Service Binder API (com.wazemod.api.IWazeModData)
    // -------------------------------------------------------------------------
    private static boolean bindWazeModApi(final Context ctx) {
        String pkg = findWazeModApiPackage(ctx);
        if (pkg == null) return false;
        sApiPkg = pkg;

        if (sListenerBinder == null) {
            sListenerBinder = new Binder() {
                @Override
                protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) {
                    if (code == CB_ON_UPDATE) {
                        try {
                            data.enforceInterface(WAZEMOD_LISTENER_DESCRIPTOR);
                            if (data.readInt() != 0) {
                                Bundle b = Bundle.CREATOR.createFromParcel(data);
                                handleWazeModSnapshot(b);
                            }
                            return true;
                        } catch (Throwable t) {
                            log("[WazeBridge] ON_UPDATE parse err: " + t.getMessage());
                            return true;
                        }
                    } else if (code == CB_ON_REVOKED) {
                        try {
                            data.enforceInterface(WAZEMOD_LISTENER_DESCRIPTOR);
                            sApiRegistered = false;
                            sApiNeedsConsent = true;
                            publishStatusIfChanged(STATUS_NO_PERMISSION);
                            log("[WazeBridge] WazeMod API access revoked");
                            return true;
                        } catch (Throwable ignored) {
                            return true;
                        }
                    }
                    try {
                        return super.onTransact(code, data, reply, flags);
                    } catch (Throwable ignored) {
                        return false;
                    }
                }
            };
        }

        try {
            ServiceConnection conn = new ServiceConnection() {
                @Override
                public void onServiceConnected(ComponentName name, IBinder service) {
                    sApiBinder = service;
                    sApiBound = true;
                    log("[WazeBridge] connected WazeModDataService: " + (name != null ? name.flattenToShortString() : "null"));
                    trySubscribeApi(service);
                }

                @Override
                public void onServiceDisconnected(ComponentName name) {
                    sApiBinder = null;
                    sApiBound = false;
                    sApiRegistered = false;
                    log("[WazeBridge] disconnected WazeModDataService; retrying in 5s");
                    scheduleApiRetry(5000L);
                }
            };
            sApiConn = conn;
            Intent intent = new Intent(WAZEMOD_ACTION_BIND);
            intent.setPackage(pkg);
            boolean ok = ctx.bindService(intent, conn, Context.BIND_AUTO_CREATE);
            if (!ok) {
                sApiConn = null;
                log("[WazeBridge] bindService returned false for " + pkg + "; retrying in 5s");
                scheduleApiRetry(5000L);
            }
            return ok;
        } catch (Throwable t) {
            sApiConn = null;
            log("[WazeBridge] bindService failed: " + t.getMessage());
            scheduleApiRetry(5000L);
            return false;
        }
    }

    private static void scheduleApiRetry(long delayMs) {
        if (!sActive) return;
        main().removeCallbacks(API_RETRY_RUNNABLE);
        main().postDelayed(API_RETRY_RUNNABLE, delayMs);
    }

    private static void trySubscribeApi(IBinder service) {
        if (service == null) return;
        try {
            int ver = queryApiVersion(service);
            Bundle snap = queryApiSnapshot(service);
            registerApiListener(service, sListenerBinder);
            sApiNeedsConsent = false;
            sApiRegistered = true;
            publishStatusIfChanged(STATUS_READY);
            log("[WazeBridge] subscribed WazeModDataService apiVer=" + ver);
            if (snap != null) {
                handleWazeModSnapshot(snap);
            }
        } catch (SecurityException se) {
            sApiNeedsConsent = true;
            sApiRegistered = false;
            publishStatusIfChanged(STATUS_NO_PERMISSION);
            log("[WazeBridge] WazeMod access not granted yet: " + se.getMessage());
            scheduleApiRetry(20000L);
            WeakReference<Activity> ref = sActivityRef;
            final Activity act = ref != null ? ref.get() : null;
            if (act != null && !act.isFinishing()) {
                main().post(new Runnable() {
                    @Override
                    public void run() {
                        requestWazeModConsentIfNeeded(act);
                    }
                });
            }
        } catch (Throwable t) {
            log("[WazeBridge] subscribe err: " + t.getMessage());
        }
    }

    private static int queryApiVersion(IBinder service) throws android.os.RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(WAZEMOD_DESCRIPTOR);
            service.transact(TX_GET_API_VERSION, data, reply, 0);
            reply.readException();
            return reply.readInt();
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private static Bundle queryApiSnapshot(IBinder service) throws android.os.RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(WAZEMOD_DESCRIPTOR);
            service.transact(TX_GET_SNAPSHOT, data, reply, 0);
            reply.readException();
            if (reply.readInt() != 0) {
                return Bundle.CREATOR.createFromParcel(reply);
            }
            return null;
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private static void registerApiListener(IBinder service, IBinder listener) throws android.os.RemoteException {
        if (listener == null) return;
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(WAZEMOD_DESCRIPTOR);
            data.writeStrongBinder(listener);
            service.transact(TX_REGISTER_LISTENER, data, reply, 0);
            reply.readException();
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private static void unregisterApiListener(IBinder service, IBinder listener) throws android.os.RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(WAZEMOD_DESCRIPTOR);
            data.writeStrongBinder(listener);
            service.transact(TX_UNREGISTER_LISTENER, data, reply, 0);
            reply.readException();
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private static void handleWazeModSnapshot(Bundle b) {
        if (b == null) return;
        long now = System.currentTimeMillis();
        sLastSnapshotTs = now;
        boolean changed = false;

        if (b.containsKey("speed")) {
            int spd = b.getInt("speed", -1);
            if (spd >= 0 && spd <= 260) {
                sLastSpeedKmh = spd;
                sLastSpeedTs = now;
                changed = true;
            }
        }
        if (b.containsKey("speed_limit")) {
            int lim = b.getInt("speed_limit", 0);
            if (lim >= 20 && lim <= 160) {
                sLastLimitKmh = lim;
                sLastLimitTs = now;
                sLastWazeLimitTs = now;
                changed = true;
            } else if (lim == 0) {
                // Road has no posted speed limit / Waze Mod disconnected from route -> show "--" as before
                if (sLastLimitKmh != null) {
                    sLastLimitKmh = null;
                    sLastLimitTs = 0L;
                    changed = true;
                }
            }
        }
        if (b.containsKey("overspeed")) {
            sLastOverspeed = b.getBoolean("overspeed", false);
        }
        String street = b.getString("current_street");
        if (street != null && !street.isEmpty()) {
            sLastStreet = street;
        }
        boolean navigating = b.getBoolean("navigating", false);
        int turn = b.getInt("turn", 0);
        int turnDistM = b.getInt("turn_distance_m", -1);
        int exitNum = b.getInt("roundabout_exit", 0);
        String nextStreet = b.getString("next_street", "");
        String etaClock = b.getString("eta_clock", "");
        int etaMin = b.getInt("eta_minutes", -1);
        int remM = b.getInt("remaining_m", -1);
        boolean navChanged = VauPlayNavDataStore.updateFromWazeMod(
                navigating, turn, turnDistM, exitNum, nextStreet, sLastStreet, etaClock, etaMin, remM);
        if (navChanged) {
            changed = true;
        }
        // Overspeed + ALL Waze Mod alerts shown INSIDE bottom-center of Left Speedometer Dial!
        boolean isOver = sLastOverspeed || (sLastSpeedKmh != null && sLastLimitKmh != null && sLastSpeedKmh > sLastLimitKmh);
        if (isOver && sLastSpeedKmh != null && sLastLimitKmh != null) {
            triggerOverspeedAlert(sLastSpeedKmh, sLastLimitKmh);
        }
        if (b.getBoolean("avg_zone", false)) {
            int rec = b.getInt("avg_recommended_speed", 0);
            int rem = b.getInt("avg_remaining_m", -1);
            if (rem <= 1000) {
                String lbl = rec > 0 ? ("Giám sát " + rec) : "Vùng giám sát";
                triggerTypedAlert(VauPlayLeftDialAlertView.ALERT_AVG_ZONE, lbl, rem, rec, false,
                        "⏱ Khu vực tốc độ TB" + (rec > 0 ? (" · " + rec + " km/h") : "") + (rem > 0 ? (" · " + rem + "m") : ""),
                        "avg:" + rec);
            }
        }
        Parcelable[] alerts = b.getParcelableArray("alerts");
        if (alerts != null && alerts.length > 0) {
            // Pick highest-priority closest alert across ALL entries in alerts[]
            int bestType = VauPlayLeftDialAlertView.ALERT_NONE;
            int bestDist = Integer.MAX_VALUE;
            int bestVal = 0;
            int bestPriority = -1;
            String bestLabel = "";
            String bestBanner = "";
            String bestKey = "";

            for (int i = 0; i < alerts.length; i++) {
                if (!(alerts[i] instanceof Bundle)) continue;
                Bundle a = (Bundle) alerts[i];
                int dist = a.getInt("distance_m", -1);
                int typeCode = a.getInt("type", 0);
                int val = a.getInt("value", 0);
                String textHint = readAlertTextHint(a);
                int mapped = mapWazeAlertType(typeCode, val, textHint);
                int maxDist = maxAlertDistFor(mapped, textHint);
                if (dist > maxDist) continue;
                if (dist < 0 && maxDist > 0 && mapped == VauPlayLeftDialAlertView.ALERT_NONE) continue;

                int prio = alertPriority(mapped);
                if (prio > bestPriority || (prio == bestPriority && (dist >= 0 && dist < bestDist))) {
                    bestPriority = prio;
                    bestType = mapped;
                    bestDist = dist >= 0 ? dist : 0;
                    bestVal = val;
                    bestLabel = shortAlertLabel(mapped, val, textHint);
                    bestBanner = bestLabel + (bestDist > 0 ? (" · " + bestDist + "m") : "");
                    bestKey = mapped + ":" + typeCode + ":" + val;
                }
            }
            if (bestType != VauPlayLeftDialAlertView.ALERT_NONE) {
                boolean urgent = (bestType == VauPlayLeftDialAlertView.ALERT_ACCIDENT
                        || bestType == VauPlayLeftDialAlertView.ALERT_RED_LIGHT
                        || bestType == VauPlayLeftDialAlertView.ALERT_SPEED_CAM);
                triggerTypedAlert(bestType, bestLabel, bestDist, bestVal, urgent, bestBanner, bestKey);
            }
        }
        publishStatusIfChanged(STATUS_READY);
        if (changed) {
            log("[WazeBridge] snapshot speed=" + sLastSpeedKmh + " limit=" + sLastLimitKmh
                    + " street=" + sLastStreet + " nav=" + navigating + " turn=" + turn
                    + " tdist=" + turnDistM + " next=" + nextStreet + " eta=" + etaClock
                    + " min=" + etaMin + " rem=" + remM);
            publishLatest();
        }
    }

    private static void checkOverspeedAndAlert() {
        Integer spd = sLastSpeedKmh;
        Integer lim = sLastLimitKmh;
        if (spd != null && lim != null && spd > lim) {
            triggerOverspeedAlert(spd, lim);
        }
    }

    private static String readAlertTextHint(Bundle a) {
        if (a == null) return "";
        String[] keys = {"title", "label", "name", "text", "description", "message", "kind", "category", "sub_type", "subtype"};
        StringBuilder sb = new StringBuilder();
        for (String k : keys) {
            String v = a.getString(k);
            if (v != null && !v.trim().isEmpty()) {
                if (sb.length() > 0) sb.append(' ');
                sb.append(v.trim());
            }
        }
        return sb.toString().toLowerCase(Locale.ROOT);
    }

    private static int mapWazeAlertType(int typeCode, int val, String hint) {
        // Text keyword classification takes priority when Waze Mod provides descriptive strings
        if (hint != null && !hint.isEmpty()) {
            if (hint.contains("tai nạn") || hint.contains("tai nan") || hint.contains("accident") || hint.contains("crash")) {
                return VauPlayLeftDialAlertView.ALERT_ACCIDENT;
            }
            if (hint.contains("đèn đỏ") || hint.contains("den do") || hint.contains("red light") || hint.contains("redlight")) {
                return VauPlayLeftDialAlertView.ALERT_RED_LIGHT;
            }
            if (hint.contains("cảnh sát") || hint.contains("canh sat") || hint.contains("police") || hint.contains("chốt")) {
                return VauPlayLeftDialAlertView.ALERT_POLICE;
            }
            if (hint.contains("làn bị chặn") || hint.contains("lan bi chan") || hint.contains("chặn làn")
                    || hint.contains("lane") || hint.contains("công trình") || hint.contains("roadwork") || hint.contains("closed")) {
                return VauPlayLeftDialAlertView.ALERT_LANE_CLOSED;
            }
            if (hint.contains("kẹt xe") || hint.contains("ket xe") || hint.contains("ùn tắc") || hint.contains("un tac")
                    || hint.contains("jam") || hint.contains("traffic") || hint.contains("congestion")) {
                return VauPlayLeftDialAlertView.ALERT_JAM;
            }
            if (hint.contains("giám sát") || hint.contains("giam sat") || hint.contains("tốc độ tb")
                    || hint.contains("average") || hint.contains("zone")) {
                return VauPlayLeftDialAlertView.ALERT_AVG_ZONE;
            }
            if (hint.contains("nguy hiểm") || hint.contains("nguy hiem") || hint.contains("hazard")
                    || hint.contains("ổ gà") || hint.contains("vật cản") || hint.contains("pothole")) {
                return VauPlayLeftDialAlertView.ALERT_HAZARD;
            }
            if (hint.contains("camera") || hint.contains("radar") || hint.contains("tốc độ") || hint.contains("phạt nguội")) {
                return VauPlayLeftDialAlertView.ALERT_SPEED_CAM;
            }
        }
        // Speed-value camera always wins
        if (val > 0) return VauPlayLeftDialAlertView.ALERT_SPEED_CAM;
        switch (typeCode) {
            case 1: return VauPlayLeftDialAlertView.ALERT_POLICE;
            case 2: return VauPlayLeftDialAlertView.ALERT_RED_LIGHT;
            case 3: return VauPlayLeftDialAlertView.ALERT_HAZARD;
            case 4: return VauPlayLeftDialAlertView.ALERT_ACCIDENT;
            case 5: return VauPlayLeftDialAlertView.ALERT_JAM;
            case 6: return VauPlayLeftDialAlertView.ALERT_LANE_CLOSED;
            case 7:
            case 8: return VauPlayLeftDialAlertView.ALERT_AVG_ZONE;
            default: return VauPlayLeftDialAlertView.ALERT_SPEED_CAM;
        }
    }

    // Matches Operator's "Cấu hình Waze — KHOẢNG CÁCH BÁO TRƯỚC" screenshot exactly!
    private static int maxAlertDistFor(int mappedType, String hint) {
        switch (mappedType) {
            case VauPlayLeftDialAlertView.ALERT_ACCIDENT:
            case VauPlayLeftDialAlertView.ALERT_JAM:
                return 1000;
            case VauPlayLeftDialAlertView.ALERT_AVG_ZONE:
                return (hint != null && (hint.contains("quốc lộ") || hint.contains("quoc lo") || hint.contains("highway")))
                        ? 1000 : 700;
            case VauPlayLeftDialAlertView.ALERT_SPEED_CAM:
            case VauPlayLeftDialAlertView.ALERT_RED_LIGHT:
            case VauPlayLeftDialAlertView.ALERT_POLICE:
            case VauPlayLeftDialAlertView.ALERT_HAZARD:
            case VauPlayLeftDialAlertView.ALERT_LANE_CLOSED:
            default:
                return 600;
        }
    }

    private static int alertPriority(int mappedType) {
        switch (mappedType) {
            case VauPlayLeftDialAlertView.ALERT_OVERSPEED: return 100;
            case VauPlayLeftDialAlertView.ALERT_ACCIDENT: return 90;
            case VauPlayLeftDialAlertView.ALERT_RED_LIGHT: return 85;
            case VauPlayLeftDialAlertView.ALERT_SPEED_CAM: return 80;
            case VauPlayLeftDialAlertView.ALERT_POLICE: return 75;
            case VauPlayLeftDialAlertView.ALERT_LANE_CLOSED: return 70;
            case VauPlayLeftDialAlertView.ALERT_HAZARD: return 65;
            case VauPlayLeftDialAlertView.ALERT_AVG_ZONE: return 60;
            case VauPlayLeftDialAlertView.ALERT_JAM: return 55;
            default: return 0;
        }
    }

    private static String shortAlertLabel(int mappedType, int val, String hint) {
        switch (mappedType) {
            case VauPlayLeftDialAlertView.ALERT_SPEED_CAM:
                return val > 0 ? ("Cam " + val) : "Camera";
            case VauPlayLeftDialAlertView.ALERT_RED_LIGHT:
                return "Đèn đỏ";
            case VauPlayLeftDialAlertView.ALERT_POLICE:
                return "Cảnh sát";
            case VauPlayLeftDialAlertView.ALERT_HAZARD:
                return "Nguy hiểm";
            case VauPlayLeftDialAlertView.ALERT_ACCIDENT:
                return "Tai nạn";
            case VauPlayLeftDialAlertView.ALERT_JAM:
                return "Kẹt xe";
            case VauPlayLeftDialAlertView.ALERT_LANE_CLOSED:
                return "Làn bị chặn";
            case VauPlayLeftDialAlertView.ALERT_AVG_ZONE:
                if (hint != null && (hint.contains("quốc lộ") || hint.contains("quoc lo"))) return "GS quốc lộ";
                if (hint != null && (hint.contains("đường phố") || hint.contains("duong pho"))) return "GS đường phố";
                return val > 0 ? ("GS TB " + val) : "Vùng GS";
            case VauPlayLeftDialAlertView.ALERT_OVERSPEED:
                return "Quá tốc độ!";
            default:
                return "Cảnh báo";
        }
    }

    private static void triggerOverspeedAlert(int spd, int lim) {
        // ALWAYS display visual alert inside the Left Speedometer Dial (even when voice is muted!)
        VauPlayLeftDialAlertView.showAlert(
                VauPlayLeftDialAlertView.ALERT_OVERSPEED,
                "Quá tốc độ " + spd + "/" + lim,
                0, lim, true, 3500L);
        long now = System.currentTimeMillis();
        if (now - sLastOverspeedAlertTs < 9000L) return;
        sLastOverspeedAlertTs = now;
        try {
            if (!VauPlayLeftDialAlertView.isAttached()) {
                VauPlayLuxAiOrb.showSpeedAlert("⚠ Quá tốc độ: " + spd + " / " + lim + " km/h", true, 3500L);
            }
        } catch (Throwable ignored) {
        }
    }

    private static void triggerTypedAlert(int alertType, String shortLabel, int distM, int val,
                                          boolean urgent, String bannerText, String key) {
        // ALWAYS display visual alert inside the Left Speedometer Dial (even when voice is muted!)
        VauPlayLeftDialAlertView.showAlert(alertType, shortLabel, distM, val, urgent, 5000L);
        long now = System.currentTimeMillis();
        boolean sameKey = key != null && key.equals(sLastCameraAlertKey);
        if (sameKey && (now - sLastCameraAlertTs) < 12000L) return;
        if (!sameKey && (now - sLastCameraAlertTs) < 4000L) return;
        sLastCameraAlertTs = now;
        sLastCameraAlertKey = key != null ? key : "";
        try {
            if (!VauPlayLeftDialAlertView.isAttached()) {
                VauPlayLuxAiOrb.showSpeedAlert(bannerText, urgent, 4500L);
            }
        } catch (Throwable ignored) {
        }
    }

    private static void triggerCameraAlert(String text, String spoken, String key) {
        String low = (text != null ? text : "").toLowerCase(Locale.ROOT);
        int mapped = mapWazeAlertType(0, 0, low);
        int distM = 0;
        Matcher dm = Pattern.compile("(\\d{2,4})\\s*m\\b", Pattern.CASE_INSENSITIVE).matcher(low);
        if (dm.find()) {
            try { distM = Integer.parseInt(dm.group(1)); } catch (Throwable ignored) {}
        }
        String lbl = shortAlertLabel(mapped, 0, low);
        triggerTypedAlert(mapped, lbl, distM, 0,
                mapped == VauPlayLeftDialAlertView.ALERT_ACCIDENT || mapped == VauPlayLeftDialAlertView.ALERT_RED_LIGHT,
                text, key);
    }

    // -------------------------------------------------------------------------
    // BroadcastReceiver (legacy & custom mod broadcasts)
    // -------------------------------------------------------------------------
    private static void registerReceiverSafe(Context ctx) {
        try {
            BroadcastReceiver recv = new BroadcastReceiver() {
                @Override
                public void onReceive(Context context, Intent intent) {
                    if (intent == null) return;
                    Integer spd = readNumericExtra(intent, SPEED_EXTRA_KEYS);
                    Integer lim = readNumericExtra(intent, LIMIT_EXTRA_KEYS);
                    boolean changed = false;
                    if (isValidSpeed(spd)) {
                        sLastSpeedKmh = spd;
                        sLastSpeedTs = System.currentTimeMillis();
                        changed = true;
                    }
                    if (isValidLimit(lim)) {
                        sLastLimitKmh = lim;
                        sLastLimitTs = System.currentTimeMillis();
                        publishStatusIfChanged(STATUS_READY);
                        changed = true;
                    }
                    String camMsg = intent.getStringExtra("alert_text");
                    if (camMsg == null) camMsg = intent.getStringExtra("camera");
                    if (camMsg == null) camMsg = intent.getStringExtra("voice");
                    if (camMsg != null && !camMsg.trim().isEmpty()) {
                        triggerCameraAlert("📷 " + camMsg.trim(), camMsg.trim(), "bc:" + camMsg.trim());
                    }
                    if (changed) {
                        log("[WazeBridge] broadcast speed=" + sLastSpeedKmh + " limit=" + sLastLimitKmh);
                        checkOverspeedAndAlert();
                        publishLatest();
                    }
                }
            };
            IntentFilter filter = new IntentFilter();
            for (String action : BROADCAST_ACTIONS) {
                filter.addAction(action);
            }
            if (Build.VERSION.SDK_INT >= 33) {
                ctx.registerReceiver(recv, filter, Context.RECEIVER_EXPORTED);
            } else {
                ctx.registerReceiver(recv, filter);
            }
            sReceiver = recv;
        } catch (Throwable t) {
            log("[WazeBridge] receiver failed: " + t.getMessage());
        }
    }

    // -------------------------------------------------------------------------
    // Legacy AppWidgetHost (com.chisadin.linhtinh older widget builds)
    // -------------------------------------------------------------------------
    private static void setupWidgetHost(final Context ctx) {
        final AppWidgetProviderInfo info = findProvider(ctx);
        if (info == null || info.provider == null) {
            return;
        }

        try {
            final AppWidgetManager awm = AppWidgetManager.getInstance(ctx);
            if (awm == null) return;
            final SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            final AppWidgetHost host = new AppWidgetHost(ctx, HOST_ID) {
                @Override
                protected AppWidgetHostView onCreateView(Context context, int appWidgetId, AppWidgetProviderInfo appWidget) {
                    return new AppWidgetHostView(context) {
                        @Override
                        public void updateAppWidget(RemoteViews remoteViews) {
                            super.updateAppWidget(remoteViews);
                            try {
                                extractFromView(this, ctx);
                            } catch (Throwable ignored) {
                            }
                        }
                    };
                }
            };
            sHost = host;

            int wid = sp.getInt(KEY_WIDGET_ID, -1);
            boolean bound = false;
            if (wid != -1) {
                AppWidgetProviderInfo cur = awm.getAppWidgetInfo(wid);
                if (cur != null && info.provider.equals(cur.provider)) {
                    bound = true;
                } else {
                    try {
                        host.deleteAppWidgetId(wid);
                    } catch (Throwable ignored) {
                    }
                    wid = -1;
                }
            }
            if (!bound) {
                wid = host.allocateAppWidgetId();
                bound = awm.bindAppWidgetIdIfAllowed(wid, info.provider);
                if (bound) {
                    sp.edit().putInt(KEY_WIDGET_ID, wid).apply();
                } else {
                    try {
                        host.deleteAppWidgetId(wid);
                    } catch (Throwable ignored) {
                    }
                    wid = -1;
                }
            }

            if (!bound || wid == -1) {
                if (!sApiRegistered) publishStatusIfChanged(STATUS_NO_PERMISSION);
                return;
            }

            final int finalWid = wid;
            publishStatusIfChanged(STATUS_READY);
            main().post(new Runnable() {
                @Override
                public void run() {
                    if (!sActive) return;
                    try {
                        host.startListening();
                        AppWidgetHostView hv = host.createView(ctx, finalWid, info);
                        hv.setAppWidget(finalWid, info);
                        sHostView = hv;
                        extractFromView(hv, ctx);
                    } catch (Throwable ignored) {
                    }
                }
            });
        } catch (Throwable ignored) {
        }
    }

    private static void setupLocationFallback(final Context ctx) {
        try {
            final LocationManager lm = (LocationManager) ctx.getSystemService(Context.LOCATION_SERVICE);
            if (lm == null) return;
            final LocationListener listener = new LocationListener() {
                @Override
                public void onLocationChanged(Location location) {
                    if (location == null) return;
                    long now = System.currentTimeMillis();
                    if (location.hasSpeed()) {
                        int kmh = Math.max(0, Math.round(location.getSpeed() * 3.6f));
                        if (sLastSpeedKmh == null || (now - sLastSpeedTs) > 4000L) {
                            sLastSpeedKmh = kmh;
                            publishLatest();
                        }
                    }
                    // Speed limit now comes strictly from live connected Waze Mod / Vietmap / broadcast sources!
                }

                @Override
                public void onStatusChanged(String provider, int status, Bundle extras) {
                }

                @Override
                public void onProviderEnabled(String provider) {
                }

                @Override
                public void onProviderDisabled(String provider) {
                }
            };
            sLocListener = listener;
            main().post(new Runnable() {
                @Override
                public void run() {
                    try {
                        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 1f, listener, Looper.getMainLooper());
                    } catch (Throwable ignored) {}
                    try {
                        lm.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, 4000L, 15f, listener, Looper.getMainLooper());
                    } catch (Throwable ignored) {}
                }
            });
        } catch (Throwable ignored) {
        }
    }

    private static void cacheLimit(Context ctx, int lim) {
        if (ctx == null || lim < 20 || lim > 160) return;
        try {
            ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                    .edit().putInt(KEY_CACHED_LIMIT, lim).apply();
        } catch (Throwable ignored) {}
    }

    private static void maybeFetchOsmMaxSpeed(final Context ctx, final double lat, final double lon) {
        long now = System.currentTimeMillis();
        // Live Waze Mod limit always wins!
        if (sLastWazeLimitTs > 0 && (now - sLastWazeLimitTs) < 20_000L && sLastLimitKmh != null) {
            return;
        }
        if (sOsmInFlight) return;
        boolean noLimitYet = sLastLimitKmh == null;
        if (!noLimitYet && (now - sLastOsmQueryTs) < 15_000L) return;
        if (!noLimitYet && !Double.isNaN(sLastOsmLat) && !Double.isNaN(sLastOsmLon)) {
            float[] dist = new float[1];
            Location.distanceBetween(sLastOsmLat, sLastOsmLon, lat, lon, dist);
            if (dist[0] < 35f && (now - sLastOsmQueryTs) < 60_000L) return;
        }
        sOsmInFlight = true;
        sLastOsmQueryTs = now;
        sLastOsmLat = lat;
        sLastOsmLon = lon;
        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                java.net.HttpURLConnection conn = null;
                try {
                    String q = String.format(Locale.US,
                            "[out:json][timeout:5];way(around:45,%.6f,%.6f)[\"highway\"];out tags 4;",
                            lat, lon);
                    String url = "https://overpass-api.de/api/interpreter?data=" + java.net.URLEncoder.encode(q, "UTF-8");
                    conn = (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
                    conn.setRequestMethod("GET");
                    conn.setConnectTimeout(4000);
                    conn.setReadTimeout(5000);
                    conn.setRequestProperty("User-Agent", "VauPlayAuto/1.5.7");
                    if (conn.getResponseCode() == 200) {
                        java.io.BufferedReader br = new java.io.BufferedReader(
                                new java.io.InputStreamReader(conn.getInputStream(), java.nio.charset.StandardCharsets.UTF_8));
                        StringBuilder sb = new StringBuilder();
                        String line;
                        while ((line = br.readLine()) != null && sb.length() < 120000) sb.append(line);
                        br.close();
                        String json = sb.toString();
                        int resolved = parseOsmMaxSpeed(json);
                        String roadName = parseOsmRoadName(json);
                        if (roadName != null && !roadName.isEmpty() && (sLastStreet == null || (System.currentTimeMillis() - sLastWazeLimitTs) > 20_000L)) {
                            sLastStreet = roadName;
                        }
                        if (resolved >= 20 && resolved <= 160) {
                            // Double check Waze Mod didn't push a newer live limit meanwhile
                            if ((System.currentTimeMillis() - sLastWazeLimitTs) >= 15_000L) {
                                sLastLimitKmh = resolved;
                                sLastLimitTs = System.currentTimeMillis();
                                cacheLimit(ctx, resolved);
                                log("[WazeBridge] OSM fallback limit=" + resolved + " road=" + roadName);
                                publishLatest();
                            }
                        }
                    }
                } catch (Throwable ignored) {
                } finally {
                    sOsmInFlight = false;
                    if (conn != null) {
                        try { conn.disconnect(); } catch (Throwable ignored) {}
                    }
                }
            }
        }, "vau-osm-limit");
        t.setDaemon(true);
        t.start();
    }

    private static int parseOsmMaxSpeed(String json) {
        if (json == null || json.isEmpty()) return 0;
        Matcher m = Pattern.compile("\"maxspeed\"\\s*:\\s*\"([^\"]+)\"").matcher(json);
        if (m.find()) {
            String raw = m.group(1).trim().toLowerCase(Locale.ROOT);
            if (raw.contains("urban")) return 50;
            if (raw.contains("rural")) return 80;
            if (raw.contains("motorway")) return 100;
            Integer n = parseFirstNumber(raw);
            if (n != null && n >= 20 && n <= 160) return n;
        }
        // Fallback Vietnam highway class default when explicit maxspeed tag is missing
        if (json.contains("\"motorway\"")) return 100;
        if (json.contains("\"trunk\"")) return 80;
        if (json.contains("\"primary\"")) return 60;
        if (json.contains("\"secondary\"")) return 50;
        if (json.contains("\"tertiary\"") || json.contains("\"residential\"")) return 50;
        return 0;
    }

    private static String parseOsmRoadName(String json) {
        if (json == null || json.isEmpty()) return null;
        Matcher m = Pattern.compile("\"name\"\\s*:\\s*\"([^\"]+)\"").matcher(json);
        return m.find() ? m.group(1).trim() : null;
    }

    // -------------------------------------------------------------------------
    // Notification parser fallback
    // -------------------------------------------------------------------------
    public static void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null) return;
        Context ctx = sAppCtx;
        String pkg = sbn.getPackageName();
        if (!isWazePackage(ctx, pkg)) return;

        try {
            Notification n = sbn.getNotification();
            if (n == null) return;

            Integer foundLimit = null;
            Integer foundSpeed = null;

            Bundle ex = n.extras;
            if (ex != null) {
                foundLimit = readNumericFromBundle(ex, LIMIT_EXTRA_KEYS);
                foundSpeed = readNumericFromBundle(ex, SPEED_EXTRA_KEYS);

                StringBuilder sb = new StringBuilder();
                appendCharSeq(sb, ex.getCharSequence(Notification.EXTRA_TITLE));
                appendCharSeq(sb, ex.getCharSequence(Notification.EXTRA_TEXT));
                appendCharSeq(sb, ex.getCharSequence(Notification.EXTRA_BIG_TEXT));
                appendCharSeq(sb, ex.getCharSequence(Notification.EXTRA_SUB_TEXT));
                appendCharSeq(sb, ex.getCharSequence(Notification.EXTRA_INFO_TEXT));
                String combined = sb.toString().trim();
                if (!combined.isEmpty()) {
                    if (!isValidLimit(foundLimit)) foundLimit = parseLimitFromText(combined);
                    if (!isValidSpeed(foundSpeed)) foundSpeed = parseSpeedFromText(combined);
                    String lowC = combined.toLowerCase(Locale.ROOT);
                    if (lowC.contains("camera") || lowC.contains("phat nguoi") || lowC.contains("phạt nguội")
                            || lowC.contains("den do") || lowC.contains("đèn đỏ")
                            || lowC.contains("canh sat") || lowC.contains("cảnh sát")
                            || lowC.contains("radar")
                            || lowC.contains("nguy hiểm") || lowC.contains("nguy hiem") || lowC.contains("hazard")
                            || lowC.contains("tai nạn") || lowC.contains("tai nan") || lowC.contains("accident")
                            || lowC.contains("kẹt xe") || lowC.contains("ket xe") || lowC.contains("ùn tắc")
                            || lowC.contains("làn bị chặn") || lowC.contains("lan bi chan")
                            || lowC.contains("giám sát") || lowC.contains("giam sat")) {
                        triggerCameraAlert(combined, combined, "notif:" + lowC.hashCode());
                    }
                }
            }

            if (ctx != null && (!isValidLimit(foundLimit) || !isValidSpeed(foundSpeed))) {
                RemoteViews rv = n.bigContentView != null ? n.bigContentView : n.contentView;
                if (rv != null) {
                    int[] extracted = tryExtractFromRemoteViews(ctx, rv);
                    if (extracted != null) {
                        if (!isValidSpeed(foundSpeed) && extracted[0] >= 0) foundSpeed = extracted[0];
                        if (!isValidLimit(foundLimit) && extracted[1] > 0) foundLimit = extracted[1];
                    }
                }
            }

            boolean changed = false;
            if (isValidSpeed(foundSpeed)) {
                sLastSpeedKmh = foundSpeed;
                sLastSpeedTs = System.currentTimeMillis();
                changed = true;
            }
            if (isValidLimit(foundLimit)) {
                sLastLimitKmh = foundLimit;
                sLastLimitTs = System.currentTimeMillis();
                publishStatusIfChanged(STATUS_READY);
                changed = true;
            }
            if (changed) {
                checkOverspeedAndAlert();
                publishLatest();
            }
        } catch (Throwable ignored) {
        }
    }

    private static int[] tryExtractFromRemoteViews(Context ctx, RemoteViews rv) {
        try {
            FrameLayout container = new FrameLayout(ctx);
            View inflated = rv.apply(ctx, container);
            if (inflated == null) return null;
            return extractSpeedAndLimit(inflated, ctx);
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static void extractFromView(View root, Context ctx) {
        if (root == null) return;
        int[] vals = extractSpeedAndLimit(root, ctx);
        if (vals == null) return;
        boolean changed = false;
        if (vals[0] >= 0 && vals[0] <= 260) {
            sLastSpeedKmh = vals[0];
            sLastSpeedTs = System.currentTimeMillis();
            changed = true;
        }
        if (vals[1] >= 20 && vals[1] <= 160) {
            sLastLimitKmh = vals[1];
            sLastLimitTs = System.currentTimeMillis();
            publishStatusIfChanged(STATUS_READY);
            changed = true;
        }
        if (changed) {
            checkOverspeedAndAlert();
            publishLatest();
        }
    }

    private static int[] extractSpeedAndLimit(View root, Context ctx) {
        int[] out = new int[]{-1, -1};
        scanView(root, out);
        return out;
    }

    private static void scanView(View v, int[] out) {
        if (v == null) return;
        if (v instanceof TextView) {
            TextView tv = (TextView) v;
            CharSequence cs = tv.getText();
            if (cs != null) {
                String text = cs.toString().trim();
                Integer num = parseFirstNumber(text);
                if (num != null) {
                    String entry = safeResourceEntryName(v);
                    if (matchesAny(entry, LIMIT_ID_NAMES)) {
                        if (isValidLimit(num)) out[1] = num;
                    } else if (matchesAny(entry, SPEED_ID_NAMES)) {
                        if (isValidSpeed(num)) out[0] = num;
                    } else if (entry != null) {
                        String low = entry.toLowerCase(Locale.ROOT);
                        if (low.contains("limit") || low.contains("max") || low.contains("sign")) {
                            if (out[1] == -1 && isValidLimit(num)) out[1] = num;
                        } else if (low.contains("current") || low.contains("cur_speed") || (low.contains("speed") && !low.contains("unit"))) {
                            if (out[0] == -1 && isValidSpeed(num)) out[0] = num;
                        }
                    }
                    if (out[1] == -1) {
                        Integer lim = parseLimitFromText(text);
                        if (isValidLimit(lim)) out[1] = lim;
                    }
                    if (out[0] == -1) {
                        Integer spd = parseSpeedFromText(text);
                        if (isValidSpeed(spd)) out[0] = spd;
                    }
                }
            }
        }
        if (v instanceof ViewGroup) {
            ViewGroup vg = (ViewGroup) v;
            int n = vg.getChildCount();
            for (int i = 0; i < n; i++) {
                scanView(vg.getChildAt(i), out);
            }
        }
    }

    private static String safeResourceEntryName(View v) {
        int id = v.getId();
        if (id == View.NO_ID) return null;
        try {
            if (v.getResources() != null) {
                return v.getResources().getResourceEntryName(id);
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private static boolean matchesAny(String name, String[] targets) {
        if (name == null) return false;
        for (String t : targets) {
            if (t.equalsIgnoreCase(name)) return true;
        }
        return false;
    }

    public static Integer parseLimitFromText(String text) {
        if (text == null || text.isEmpty()) return null;
        Matcher m = LIMIT_TEXT_PATTERN.matcher(text);
        if (m.find()) {
            try {
                int v = Integer.parseInt(m.group(1));
                if (isValidLimit(v)) return v;
            } catch (Throwable ignored) {
            }
        }
        Matcher km = KMH_PATTERN.matcher(text);
        Integer best = null;
        while (km.find()) {
            try {
                int v = Integer.parseInt(km.group(1));
                if (isValidLimit(v) && (v % 5 == 0)) {
                    best = v;
                }
            } catch (Throwable ignored) {
            }
        }
        return best;
    }

    public static Integer parseSpeedFromText(String text) {
        if (text == null || text.isEmpty()) return null;
        Matcher m = SPEED_TEXT_PATTERN.matcher(text);
        if (m.find()) {
            try {
                int v = Integer.parseInt(m.group(1));
                if (isValidSpeed(v)) return v;
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    private static Integer parseFirstNumber(String text) {
        if (text == null || text.isEmpty()) return null;
        Matcher m = NUMBER_PATTERN.matcher(text);
        if (m.find()) {
            try {
                return Integer.parseInt(m.group());
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    private static Integer readNumericExtra(Intent intent, String[] keys) {
        return readNumericFromBundle(intent.getExtras(), keys);
    }

    private static Integer readNumericFromBundle(Bundle b, String[] keys) {
        if (b == null) return null;
        for (String k : keys) {
            if (!b.containsKey(k)) continue;
            Object obj = b.get(k);
            if (obj instanceof Integer) return (Integer) obj;
            if (obj instanceof Long) return ((Long) obj).intValue();
            if (obj instanceof Float) return Math.round((Float) obj);
            if (obj instanceof Double) return (int) Math.round((Double) obj);
            if (obj instanceof String) {
                Integer p = parseFirstNumber((String) obj);
                if (p != null) return p;
            }
        }
        return null;
    }

    private static void appendCharSeq(StringBuilder sb, CharSequence cs) {
        if (cs != null && cs.length() > 0) {
            sb.append(cs).append(' ');
        }
    }

    private static boolean isValidSpeed(Integer v) {
        return v != null && v >= 0 && v <= 260;
    }

    private static boolean isValidLimit(Integer v) {
        return v != null && v >= 20 && v <= 160;
    }

    private static void publishLatest() {
        try {
            VietmapSpeed.publishReading(sLastSpeedKmh, sLastLimitKmh);
        } catch (Throwable ignored) {
        }
    }

    private static void log(String msg) {
        try {
            android.util.Log.i("WazeBridge", msg);
            DiagLog.INSTANCE.add(msg);
        } catch (Throwable ignored) {
        }
    }
}
