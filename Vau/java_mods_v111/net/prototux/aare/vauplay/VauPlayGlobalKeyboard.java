package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.Application;
import android.app.Dialog;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewTreeObserver;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.lang.ref.WeakReference;
import java.util.WeakHashMap;

/**
 * Global floating Vietnamese virtual keyboard usable across ALL screens, dialogs,
 * and overlays of VauPlay Auto (both classic EditText and Jetpack Compose TextField).
 * Installed once in AareApp.onCreate().
 */
public final class VauPlayGlobalKeyboard {

    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static volatile boolean sInstalled = false;
    private static WeakReference<ViewGroup> sActiveRoot = new WeakReference<>(null);
    private static WeakReference<View> sActivePanel = new WeakReference<>(null);
    private static WeakReference<View> sCurrentTarget = new WeakReference<>(null);
    private static final WeakHashMap<View, ViewTreeObserver.OnGlobalFocusChangeListener> sListeners = new WeakHashMap<>();

    private VauPlayGlobalKeyboard() {}

    public static synchronized void install(Application app) {
        if (sInstalled || app == null) return;
        sInstalled = true;
        try {
            app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                @Override public void onActivityCreated(Activity activity, Bundle savedInstanceState) {
                    attachToActivity(activity);
                }
                @Override public void onActivityStarted(Activity activity) {
                    attachToActivity(activity);
                }
                @Override public void onActivityResumed(Activity activity) {
                    attachToActivity(activity);
                }
                @Override public void onActivityPaused(Activity activity) {
                    if (isOpen()) {
                        ViewGroup root = sActiveRoot.get();
                        if (root != null && root.getContext() == activity) {
                            hide();
                        }
                    }
                }
                @Override public void onActivityStopped(Activity activity) {}
                @Override public void onActivitySaveInstanceState(Activity activity, Bundle outState) {}
                @Override public void onActivityDestroyed(Activity activity) {}
            });
        } catch (Throwable ignored) {}
    }

    public static void attachToActivity(Activity activity) {
        if (activity == null || activity.getWindow() == null) return;
        attachToRoot(activity.getWindow().getDecorView());
    }

    public static void attachToDialog(Dialog dialog) {
        if (dialog == null || dialog.getWindow() == null) return;
        attachToRoot(dialog.getWindow().getDecorView());
    }

    public static void attachToRoot(final View rootView) {
        if (rootView == null) return;
        synchronized (sListeners) {
            if (sListeners.containsKey(rootView)) return;
            ViewTreeObserver.OnGlobalFocusChangeListener listener = new ViewTreeObserver.OnGlobalFocusChangeListener() {
                @Override
                public void onGlobalFocusChanged(View oldFocus, final View newFocus) {
                    if (newFocus == null) return;
                    // Ignore inline destination search overlay EditText (already embeds its own keyboard)
                    if ("vau_dest_et".equals(newFocus.getTag())) return;
                    // Ignore touches inside the floating keyboard itself
                    View panel = sActivePanel.get();
                    if (panel != null && isDescendant(newFocus, panel)) return;

                    if (isEditableInput(newFocus)) {
                        UI.post(new Runnable() {
                            @Override public void run() {
                                if (newFocus.isAttachedToWindow() && newFocus.hasFocus()) {
                                    showForView(newFocus);
                                }
                            }
                        });
                    }
                }
            };
            try {
                rootView.getViewTreeObserver().addOnGlobalFocusChangeListener(listener);
                sListeners.put(rootView, listener);
            } catch (Throwable ignored) {}
        }
    }

    private static boolean isEditableInput(View v) {
        if (v == null) return false;
        if (v instanceof EditText) return v.isEnabled();
        try {
            String cls = v.getClass().getName();
            // Do NOT hijack AndroidComposeView globally unless it explicitly reports being a text editor
            if (v.onCheckIsTextEditor() && !cls.contains("WebView")) {
                return true;
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private static boolean isDescendant(View child, View ancestor) {
        View cur = child;
        while (cur != null) {
            if (cur == ancestor) return true;
            if (cur.getParent() instanceof View) {
                cur = (View) cur.getParent();
            } else {
                break;
            }
        }
        return false;
    }

    public static boolean isOpen() {
        View panel = sActivePanel.get();
        return panel != null && panel.getParent() != null && panel.getVisibility() == View.VISIBLE;
    }

    public static void hide() {
        View panel = sActivePanel.get();
        ViewGroup root = sActiveRoot.get();
        if (panel != null) {
            try {
                if (root != null) {
                    root.removeView(panel);
                } else if (panel.getParent() instanceof ViewGroup) {
                    ((ViewGroup) panel.getParent()).removeView(panel);
                }
            } catch (Throwable ignored) {}
        }
        sActivePanel = new WeakReference<>(null);
        sActiveRoot = new WeakReference<>(null);
        sCurrentTarget = new WeakReference<>(null);
    }

    public static void showForView(final View target) {
        if (target == null) return;
        View curTarget = sCurrentTarget.get();
        if (isOpen() && curTarget == target) return;

        ViewGroup root = resolveRoot(target);
        if (root == null) return;

        hide();

        final Context ctx = root.getContext();
        final float d = ctx.getResources().getDisplayMetrics().density;

        // Suppress system soft keyboard cleanly so only VauPlay virtual keyboard appears
        if (target instanceof EditText) {
            EditText et = (EditText) target;
            if (Build.VERSION.SDK_INT >= 21) {
                try { et.setShowSoftInputOnFocus(false); } catch (Throwable ignored) {}
            }
        }
        try {
            InputMethodManager imm = (InputMethodManager) ctx.getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null && target.getWindowToken() != null) {
                imm.hideSoftInputFromWindow(target.getWindowToken(), 0);
            }
        } catch (Throwable ignored) {}

        LinearLayout shell = new LinearLayout(ctx);
        shell.setOrientation(LinearLayout.VERTICAL);
        shell.setClickable(true);
        shell.setElevation(18f * d);
        GradientDrawable shellBg = new GradientDrawable();
        shellBg.setColor(0xF50B1120);
        shellBg.setCornerRadius(16f * d);
        shellBg.setStroke(Math.max(1, Math.round(1.2f * d)), 0x6638BDF8);
        shell.setBackground(shellBg);
        int sp = Math.round(6f * d);
        shell.setPadding(sp, Math.round(4f * d), sp, sp);

        // Compact header strip with label + close button
        LinearLayout hdr = new LinearLayout(ctx);
        hdr.setOrientation(LinearLayout.HORIZONTAL);
        hdr.setGravity(Gravity.CENTER_VERTICAL);
        hdr.setPadding(Math.round(8f * d), Math.round(2f * d), Math.round(4f * d), Math.round(4f * d));

        TextView title = new TextView(ctx);
        title.setText("⌨ Bàn phím ảo VauPlay");
        title.setTextColor(0xFF93C5FD);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        hdr.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        TextView closeTv = new TextView(ctx);
        closeTv.setText("✕");
        closeTv.setTextColor(Color.WHITE);
        closeTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        closeTv.setTypeface(Typeface.DEFAULT_BOLD);
        closeTv.setGravity(Gravity.CENTER);
        GradientDrawable closeBg = new GradientDrawable();
        closeBg.setColor(0x44EF4444);
        closeBg.setCornerRadius(8f * d);
        closeTv.setBackground(closeBg);
        closeTv.setPadding(Math.round(10f * d), Math.round(3f * d), Math.round(10f * d), Math.round(3f * d));
        closeTv.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { hide(); }
        });
        hdr.addView(closeTv);
        shell.addView(hdr, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        VauPlayVirtualKeyboardView kb = new VauPlayVirtualKeyboardView(ctx);
        kb.setBackground(null);
        VauPlayVirtualKeyboardView.Listener listener = new VauPlayVirtualKeyboardView.Listener() {
            @Override public void onSubmit(String text) {
                hide();
            }
            @Override public void onCloseKeyboard() {
                hide();
            }
        };
        if (target instanceof EditText) {
            kb.bind((EditText) target, listener);
        } else {
            kb.bindEditor(target, listener);
        }
        shell.addView(kb, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        int availW = root.getWidth() > 0 ? root.getWidth() : ctx.getResources().getDisplayMetrics().widthPixels;
        int panelW = Math.min(Math.round(620f * d), Math.round(availW * 0.96f));
        if (panelW < Math.round(280f * d)) panelW = ViewGroup.LayoutParams.MATCH_PARENT;

        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(panelW, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        lp.bottomMargin = Math.round(10f * d);

        try {
            root.addView(shell, lp);
            sActiveRoot = new WeakReference<>(root);
            sActivePanel = new WeakReference<View>(shell);
            sCurrentTarget = new WeakReference<>(target);
        } catch (Throwable ignored) {}
    }

    private static ViewGroup resolveRoot(View target) {
        View rv = target.getRootView();
        if (rv instanceof ViewGroup) {
            View content = rv.findViewById(android.R.id.content);
            if (content instanceof ViewGroup) return (ViewGroup) content;
            return (ViewGroup) rv;
        }
        return null;
    }
}
