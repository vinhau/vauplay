package net.prototux.aare.ui;

import android.app.Activity;
import android.content.Context;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.WindowManager;

import java.lang.reflect.Field;
import java.lang.reflect.Method;

/**
 * Ported from TPlayAuto 2.1.8 Full (no Lite/Firebase dependencies).
 * Transparent helper activity that wakes over the lock screen and lets
 * ProjectionService upgrade foreground microphone permission cleanly.
 */
public final class VoiceWakeActivity extends Activity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            getWindow().addFlags(
                    WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                            | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
            );
        }
        try {
            Class<?> svc = Class.forName("net.prototux.aare.service.ProjectionService");
            Field instField = svc.getField("INSTANCE");
            Object inst = instField.get(null);
            if (inst != null) {
                Method m = svc.getMethod("upgradeForeground", Context.class);
                m.invoke(inst, this);
            }
        } catch (Throwable ignored) {
        }
        new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!isFinishing()) {
                    finish();
                    overridePendingTransition(0, 0);
                }
            }
        }, 250L);
    }
}
