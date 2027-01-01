package net.prototux.aare.vauplay;

import android.content.ContentResolver;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;

import java.lang.reflect.Method;

import net.prototux.aare.DiagLog;

/**
 * Automatically enables Android Developer Options (development_settings_enabled + adb_enabled)
 * when connecting to a car (ProjectionService session start), and disables Developer Options
 * 2 minutes (120,000 ms) after disconnecting from the car.
 */
public final class VauPlayDevAutoManager {
    private static final String TAG = "VauDevAuto";
    private static final String PREFS = "vauplay_dev_auto";
    private static final String KEY_ENABLED = "auto_dev_options";
    private static final long DELAY_OFF_MS = 120_000L; // 2 minutes

    private static volatile Handler sHandler;
    private static volatile Runnable sPendingOff;
    private static volatile Context sAppCtx;
    private static volatile boolean sWasCarConnected = false;

    private VauPlayDevAutoManager() {
    }

    private static Handler main() {
        Handler h = sHandler;
        if (h == null) {
            h = new Handler(Looper.getMainLooper());
            sHandler = h;
        }
        return h;
    }

    public static boolean isEnabled(Context ctx) {
        if (ctx == null) return true;
        return ctx.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .getBoolean(KEY_ENABLED, true);
    }

    public static void setEnabled(Context ctx, boolean enabled) {
        if (ctx == null) return;
        ctx.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit()
                .putBoolean(KEY_ENABLED, enabled)
                .apply();
        if (!enabled) {
            cancelPendingOff();
        }
    }

    public static void cancelPendingOff() {
        Runnable r = sPendingOff;
        if (r != null) {
            main().removeCallbacks(r);
            sPendingOff = null;
        }
    }

    /**
     * Called when an Android Auto car session connects.
     */
    public static void onCarConnected(Context rawCtx) {
        if (rawCtx == null) return;
        final Context ctx = rawCtx.getApplicationContext();
        sAppCtx = ctx;
        sWasCarConnected = true;
        cancelPendingOff();
        if (!isEnabled(ctx)) return;

        new Thread(new Runnable() {
            @Override
            public void run() {
                boolean ok = applyDeveloperOptions(ctx, true);
                log("onCarConnected -> developer options ON (ok=" + ok + ")");
            }
        }, "vau-dev-on").start();
    }

    /**
     * Called when the Android Auto car session ends / ProjectionService stops.
     * Schedules Developer Options shutoff 2 minutes later if still disconnected.
     */
    public static void onCarDisconnected(Context rawCtx) {
        if (rawCtx == null) return;
        if (!sWasCarConnected) return;
        sWasCarConnected = false;
        final Context ctx = rawCtx.getApplicationContext();
        sAppCtx = ctx;
        if (!isEnabled(ctx)) return;

        cancelPendingOff();
        Runnable task = new Runnable() {
            @Override
            public void run() {
                sPendingOff = null;
                if (!isEnabled(ctx)) return;
                if (isCarStillConnected(ctx)) {
                    log("2-min timer skipped: car reconnected");
                    return;
                }
                new Thread(new Runnable() {
                    @Override
                    public void run() {
                        boolean ok = applyDeveloperOptions(ctx, false);
                        log("2-min post-exit -> developer options OFF (ok=" + ok + ")");
                    }
                }, "vau-dev-off").start();
            }
        };
        sPendingOff = task;
        main().postDelayed(task, DELAY_OFF_MS);
        log("onCarDisconnected -> scheduled developer options OFF in 120s");
    }

    public static boolean isDeveloperOptionsOn(Context ctx) {
        if (ctx == null) return false;
        try {
            return Settings.Global.getInt(ctx.getContentResolver(), "development_settings_enabled", 0) == 1;
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static boolean applyDeveloperOptions(Context ctx, boolean on) {
        if (ctx == null) return false;
        int val = on ? 1 : 0;
        ContentResolver cr = ctx.getContentResolver();
        try {
            if (!on) {
                Settings.Global.putInt(cr, "adb_wifi_enabled", 0);
                Settings.Global.putInt(cr, "adb_enabled", 0);
            }
            Settings.Global.putInt(cr, "development_settings_enabled", val);
            if (on) {
                Settings.Global.putInt(cr, "adb_enabled", 1);
            }
            return isDeveloperOptionsOn(ctx) == on;
        } catch (Throwable sec) {
            // Fallback via root / AdbBridge / Shizuku shell if WRITE_SECURE_SETTINGS wasn't granted
            String cmd = on
                    ? "settings put global development_settings_enabled 1 && settings put global adb_enabled 1"
                    : "settings put global adb_wifi_enabled 0; settings put global adb_enabled 0; settings put global development_settings_enabled 0";
            if (trySuShell(cmd)) {
                return isDeveloperOptionsOn(ctx) == on;
            }
            log("applyDeveloperOptions failed (grant WRITE_SECURE_SETTINGS): " + sec.getMessage());
            return false;
        }
    }

    private static boolean trySuShell(String cmd) {
        try {
            Process p = Runtime.getRuntime().exec(new String[]{"su", "-c", cmd});
            return p.waitFor() == 0;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static boolean isCarStillConnected(Context ctx) {
        try {
            Class<?> svcCls = Class.forName("net.prototux.aare.service.ProjectionService");
            Object comp = svcCls.getField("Companion").get(null);
            Method m = comp.getClass().getMethod("carNear", Context.class);
            Object res = m.invoke(comp, ctx);
            if (Boolean.TRUE.equals(res)) return true;
        } catch (Throwable ignored) {
        }
        return false;
    }

    private static void log(String msg) {
        try {
            Log.i(TAG, msg);
            DiagLog.INSTANCE.add("[DevAuto] " + msg);
        } catch (Throwable ignored) {
        }
    }
}
