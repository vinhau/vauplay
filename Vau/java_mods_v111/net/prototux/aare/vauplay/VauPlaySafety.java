package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.ActivityOptions;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.hardware.display.DisplayManager;
import android.media.AudioManager;
import android.os.Build;
import android.os.Bundle;
import android.view.Display;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.Toast;

/**
 * Shared safety helpers for VauPlay Auto v1.3.0:
 * - Safe app launching on VirtualDisplay with DisplayManager validation
 * - Safe AudioManager volume adjustment fallback
 * - Show-when-locked / turn-screen-on handling for car projection activities
 * - Dialog/Window IME focus flags fix for VirtualDisplay virtual keyboard
 */
public final class VauPlaySafety {

    private VauPlaySafety() {}

    public static boolean launchAppSafely(Context context, String packageName, int targetDisplayId) {
        if (context == null || packageName == null || packageName.trim().isEmpty()) {
            return false;
        }
        try {
            Intent intent = context.getPackageManager().getLaunchIntentForPackage(packageName);
            if (intent == null) {
                Toast.makeText(context, "Khong mo duoc ung dung: " + packageName, Toast.LENGTH_SHORT).show();
                return false;
            }
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);

            Bundle options = null;
            if (Build.VERSION.SDK_INT >= 26 && targetDisplayId > Display.DEFAULT_DISPLAY) {
                DisplayManager dm = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE);
                Display display = dm != null ? dm.getDisplay(targetDisplayId) : null;
                if (display != null) {
                    ActivityOptions ao = ActivityOptions.makeBasic();
                    ao.setLaunchDisplayId(targetDisplayId);
                    options = ao.toBundle();
                }
            }
            if (options != null) {
                context.startActivity(intent, options);
            } else {
                context.startActivity(intent);
            }
            return true;
        } catch (SecurityException se) {
            Toast.makeText(context, "Thieu quyen mo ung dung", Toast.LENGTH_SHORT).show();
            return false;
        } catch (ActivityNotFoundException anfe) {
            Toast.makeText(context, "Khong tim thay ung dung: " + packageName, Toast.LENGTH_SHORT).show();
            return false;
        } catch (Throwable t) {
            Toast.makeText(context, "Loi mo ung dung", Toast.LENGTH_SHORT).show();
            return false;
        }
    }

    public static void safeAdjustVolume(Context context, int direction) {
        if (context == null) return;
        try {
            AudioManager am = (AudioManager) context.getSystemService(Context.AUDIO_SERVICE);
            if (am != null) {
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC, direction, AudioManager.FLAG_SHOW_UI);
            }
        } catch (Throwable ignored) {
        }
    }

    public static boolean isActivityAlive(Activity activity, View anchor) {
        if (activity == null) return false;
        if (activity.isFinishing()) return false;
        if (Build.VERSION.SDK_INT >= 17 && activity.isDestroyed()) return false;
        return anchor == null || anchor.getWindowToken() != null;
    }

    public static void applyShowWhenLocked(Activity activity) {
        if (activity == null) return;
        try {
            if (Build.VERSION.SDK_INT >= 27) {
                activity.setShowWhenLocked(true);
                activity.setTurnScreenOn(true);
            } else {
                Window w = activity.getWindow();
                if (w != null) {
                    w.addFlags(
                            WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                                    | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
                    );
                }
            }
        } catch (Throwable ignored) {
        }
    }

    public static void fixDialogImeFocus(Window window) {
        if (window == null) return;
        try {
            window.clearFlags(
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                            | WindowManager.LayoutParams.FLAG_ALT_FOCUSABLE_IM
            );
            window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        } catch (Throwable ignored) {
        }
    }

    public static void showKeyboardSafely(View target) {
        if (target == null) return;
        try {
            target.requestFocus();
            Context ctx = target.getContext();
            InputMethodManager imm = (InputMethodManager) ctx.getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null) {
                imm.showSoftInput(target, InputMethodManager.SHOW_IMPLICIT);
            }
        } catch (Throwable ignored) {
        }
    }
}
