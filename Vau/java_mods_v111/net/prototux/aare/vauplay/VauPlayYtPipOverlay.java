package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.os.Build;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.view.Display;
import android.view.Gravity;
import android.view.WindowManager;

/**
 * Global persistent floating YouTube App PiP controller.
 * Uses full display metrics (WindowMetrics / getRealMetrics) and FLAG_LAYOUT_NO_LIMITS
 * so the window can drag freely across every pixel of the display without clamping to
 * smaller phone insets or split frames.
 */
public final class VauPlayYtPipOverlay {
    private static final String PREFS = "vauplay_yt_pip_prefs";
    private static final String K_X = "pip_x";
    private static final String K_Y = "pip_y";
    private static final String K_W = "pip_w";
    private static final String K_H = "pip_h";

    private static volatile WindowManager sWm;
    private static volatile WindowManager.LayoutParams sParams;
    private static volatile VauPlayYtPipView sView;
    private static volatile boolean sShowing = false;

    private VauPlayYtPipOverlay() {
    }

    public static boolean canUseSystemOverlay(Context ctx) {
        if (ctx == null) return false;
        if (Build.VERSION.SDK_INT < 23) return true;
        try {
            return Settings.canDrawOverlays(ctx);
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static int getDisplayIdSafe(Context ctx) {
        if (ctx == null) return 0;
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                Display d = ctx.getDisplay();
                if (d != null) return d.getDisplayId();
            } catch (Throwable ignored) {
            }
        }
        try {
            WindowManager wm = (WindowManager) ctx.getSystemService(Context.WINDOW_SERVICE);
            if (wm != null) {
                @SuppressWarnings("deprecation")
                Display d = wm.getDefaultDisplay();
                if (d != null) return d.getDisplayId();
            }
        } catch (Throwable ignored) {
        }
        return 0;
    }

    private static int[] getRealDisplaySize(Context ctx, WindowManager wm) {
        if (Build.VERSION.SDK_INT >= 30 && wm != null) {
            try {
                Rect b = wm.getCurrentWindowMetrics().getBounds();
                if (b != null && b.width() > 0 && b.height() > 0) {
                    return new int[] { b.width(), b.height() };
                }
            } catch (Throwable ignored) {
            }
        }
        if (wm != null) {
            try {
                DisplayMetrics real = new DisplayMetrics();
                @SuppressWarnings("deprecation")
                Display d = wm.getDefaultDisplay();
                if (d != null) {
                    d.getRealMetrics(real);
                    if (real.widthPixels > 0 && real.heightPixels > 0) {
                        return new int[] { real.widthPixels, real.heightPixels };
                    }
                }
            } catch (Throwable ignored) {
            }
        }
        DisplayMetrics dm = ctx.getResources().getDisplayMetrics();
        return new int[] { Math.max(1, dm.widthPixels), Math.max(1, dm.heightPixels) };
    }

    public static boolean isShowing() {
        return sShowing && sView != null;
    }

    public static synchronized boolean show(Context ctx, String pkg) {
        return show(ctx, pkg, 0, 0);
    }

    public static synchronized boolean show(Context ctx, String pkg, int viewW, int viewH) {
        if (ctx == null || pkg == null || !canUseSystemOverlay(ctx)) return false;
        // If hosted on a car Presentation / secondary display, stay inside CarRuntime.Layered
        // so the PiP renders on the car display itself instead of the phone screen.
        if (getDisplayIdSafe(ctx) != Display.DEFAULT_DISPLAY) return false;

        Context hostCtx = ctx.getApplicationContext();
        WindowManager wm = (WindowManager) ctx.getSystemService(Context.WINDOW_SERVICE);
        if (wm == null) wm = (WindowManager) hostCtx.getSystemService(Context.WINDOW_SERVICE);
        if (wm == null) return false;

        int[] sz = getRealDisplaySize(ctx, wm);
        int sw = sz[0];
        int sh = sz[1];
        // If host car view has meaningfully different bounds/aspect from WM display,
        // keep in-app CarRuntime.Layered mode so dragging spans 100% of the exact car viewport.
        if (viewW > 100 && viewH > 100) {
            if (Math.abs(viewW - sw) > sw * 0.15f || Math.abs(viewH - sh) > sh * 0.15f) {
                return false;
            }
        }

        if (sShowing && sView != null) {
            return true;
        }

        DisplayMetrics dm = ctx.getResources().getDisplayMetrics();
        float density = dm.density;
        SharedPreferences sp = hostCtx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        int defW = (int) (300f * density);
        int defH = (int) (200f * density);
        int w = Math.max((int) (190f * density), Math.min((int) (sw * 0.94f), sp.getInt(K_W, defW)));
        int h = Math.max((int) (130f * density), Math.min((int) (sh * 0.88f), sp.getInt(K_H, defH)));
        int x = Math.max(0, Math.min(Math.max(0, sw - w), Math.round(sp.getFloat(K_X, 20f * density))));
        int y = Math.max(0, Math.min(Math.max(0, sh - h), Math.round(sp.getFloat(K_Y, 44f * density))));

        int type = Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                w,
                h,
                type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN
                        | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS
                        | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED,
                PixelFormat.TRANSLUCENT
        );
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = x;
        lp.y = y;

        VauPlayYtPipView v = new VauPlayYtPipView(hostCtx, true);
        try {
            wm.addView(v, lp);
            sWm = wm;
            sParams = lp;
            sView = v;
            sShowing = true;
            v.startGlobalMode(pkg, w, h);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static synchronized void updateBounds(int x, int y, int w, int h) {
        if (!sShowing || sWm == null || sView == null || sParams == null) return;
        int[] sz = getRealDisplaySize(sView.getContext(), sWm);
        int sw = sz[0];
        int sh = sz[1];
        float density = sView.getResources().getDisplayMetrics().density;
        int minW = (int) (190f * density);
        int minH = (int) (130f * density);
        int nw = Math.max(minW, Math.min((int) (sw * 0.96f), w));
        int nh = Math.max(minH, Math.min((int) (sh * 0.90f), h));
        int nx = Math.max(0, Math.min(Math.max(0, sw - nw), x));
        int ny = Math.max(0, Math.min(Math.max(0, sh - nh), y));

        sParams.x = nx;
        sParams.y = ny;
        sParams.width = nw;
        sParams.height = nh;
        try {
            sWm.updateViewLayout(sView, sParams);
        } catch (Throwable ignored) {
        }
    }

    public static synchronized int getX() {
        return sParams != null ? sParams.x : 0;
    }

    public static synchronized int getY() {
        return sParams != null ? sParams.y : 0;
    }

    public static synchronized int getW() {
        return sParams != null ? sParams.width : 0;
    }

    public static synchronized int getH() {
        return sParams != null ? sParams.height : 0;
    }

    public static synchronized void hide() {
        sShowing = false;
        VauPlayYtPipView v = sView;
        WindowManager wm = sWm;
        sView = null;
        sWm = null;
        sParams = null;
        if (v != null) {
            try {
                v.shutdownEmbedded();
            } catch (Throwable ignored) {
            }
            if (wm != null) {
                try {
                    wm.removeViewImmediate(v);
                } catch (Throwable ignored) {
                }
            }
        }
    }
}
