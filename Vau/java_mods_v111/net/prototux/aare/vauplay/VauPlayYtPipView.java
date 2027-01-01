package net.prototux.aare.vauplay;

import android.app.ActivityOptions;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.SurfaceTexture;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.lang.reflect.Method;

import net.prototux.aare.launch.AppLauncher;

/**
 * Native YouTube APP PiP overlay mounted at CarRuntime.Layered (topmost full-screen layer
 * above ALL dashboards, VIP 3 frames, Split-screen tiles, AppDrawer, and Launcher).
 *
 * Uses hardware View.setX/setY (zero Compose re-layout during drag) and full container
 * dimensions (0 .. parentW - pipW, 0 .. parentH - pipH) so it drags smoothly across
 * every edge, divider, and Launcher button without stalling.
 */
public final class VauPlayYtPipView extends FrameLayout {
    private static final String TAG = "VauPlayYtPip";
    private static final String PREFS = "vauplay_yt_pip_prefs";
    private static final String K_X = "pip_x";
    private static final String K_Y = "pip_y";
    private static final String K_W = "pip_w";
    private static final String K_H = "pip_h";
    private static final int YT_PIP_SLOT = 99;

    private static final String[] YT_PACKAGES = new String[] {
            "com.google.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube",
            "com.vanced.android.youtube",
            "com.google.android.apps.youtube.music"
    };

    private final boolean globalWindowMode;
    private final float density;
    private final int dpi;
    private final FrameLayout windowBox;
    private final TextureView textureView;
    private final TextView statusLabel;
    private final TextView openDirectBtn;
    private final LinearLayout fallbackBox;

    private AppLauncher launcher;
    private Surface activeSurface;
    private String activePkg;
    private boolean pipVisible = false;
    private boolean startedOnSlot = false;
    private boolean pointerCaptured = false;
    private int zoomTier = 0;

    private float pipX;
    private float pipY;
    private int pipW;
    private int pipH;

    public VauPlayYtPipView(Context context) {
        this(context, false);
    }

    public VauPlayYtPipView(Context context, boolean globalWindowMode) {
        super(context);
        this.globalWindowMode = globalWindowMode;
        this.density = context.getResources().getDisplayMetrics().density;
        this.dpi = Math.max(160, Math.round(context.getResources().getDisplayMetrics().densityDpi * 0.85f));
        setClipChildren(false);
        setClipToPadding(false);
        if (!globalWindowMode && Build.VERSION.SDK_INT >= 21) {
            setElevation(32f * density);
            setZ(32f * density);
        }

        SharedPreferences sp = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        int defW = (int) (300f * density);
        int defH = (int) (200f * density);
        this.pipW = Math.max((int) (190f * density), sp.getInt(K_W, defW));
        this.pipH = Math.max((int) (130f * density), sp.getInt(K_H, defH));
        this.pipX = sp.getFloat(K_X, 20f * density);
        this.pipY = sp.getFloat(K_Y, 44f * density);

        windowBox = new FrameLayout(context);
        windowBox.setContentDescription("YouTube PiP");
        if (Build.VERSION.SDK_INT >= 21) {
            windowBox.setElevation(24f * density);
        }
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xFF0F172A);
        bg.setCornerRadius(10f * density);
        bg.setStroke(Math.max(2, (int) (1.5f * density)), 0x9938BDF8);
        windowBox.setBackground(bg);
        int bp = Math.max(2, (int) (1.5f * density));
        windowBox.setPadding(bp, bp, bp, bp);

        LinearLayout col = new LinearLayout(context);
        col.setOrientation(LinearLayout.VERTICAL);

        // Drag header bar
        LinearLayout header = new LinearLayout(context);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setBackgroundColor(0xF0111827);
        int hp = (int) (6f * density);
        header.setPadding(hp * 2, 0, hp, 0);

        TextView title = new TextView(context);
        title.setText("\u25B6 YouTube PiP");
        title.setTextColor(Color.WHITE);
        title.setTextSize(11f);
        title.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        title.setSingleLine(true);
        header.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        header.addView(makeBarBtn(context, "\u2197", "Mở toàn màn hình app YouTube", 0x3838BDF8, new OnClickListener() {
            @Override
            public void onClick(View v) {
                String pkg = resolveInstalledYouTubePackage(getContext());
                if (pkg != null) {
                    launchYouTubeApp(getContext(), pkg);
                    closePip();
                }
            }
        }));
        header.addView(makeBarBtn(context, "\u2212", "Thu nhỏ PiP", 0x38FFFFFF, new OnClickListener() {
            @Override
            public void onClick(View v) {
                stepSize(-1);
            }
        }));
        header.addView(makeBarBtn(context, "+", "Phóng to PiP", 0x38FFFFFF, new OnClickListener() {
            @Override
            public void onClick(View v) {
                stepSize(1);
            }
        }));
        header.addView(makeBarBtn(context, "\u21BB", "Khởi động lại YouTube PiP", 0x38FFFFFF, new OnClickListener() {
            @Override
            public void onClick(View v) {
                restartEmbeddedYouTube();
            }
        }));
        header.addView(makeBarBtn(context, "\u00D7", "Đóng PiP", 0xE6DC2626, new OnClickListener() {
            @Override
            public void onClick(View v) {
                closePip();
            }
        }));

        OnTouchListener dragTouchListener = new OnTouchListener() {
            private float downRawX, downRawY, startX, startY;

            @Override
            public boolean onTouch(View v, MotionEvent event) {
                int a = event.getActionMasked();
                if (a == MotionEvent.ACTION_DOWN) {
                    if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
                    downRawX = event.getRawX();
                    downRawY = event.getRawY();
                    if (VauPlayYtPipView.this.globalWindowMode) {
                        startX = VauPlayYtPipOverlay.getX();
                        startY = VauPlayYtPipOverlay.getY();
                    } else {
                        startX = pipX;
                        startY = pipY;
                    }
                    return true;
                } else if (a == MotionEvent.ACTION_MOVE) {
                    pipX = startX + (event.getRawX() - downRawX);
                    pipY = startY + (event.getRawY() - downRawY);
                    clampAndApplyPositionOnly();
                    return true;
                } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                    saveBounds();
                    if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(false);
                    return true;
                }
                return false;
            }
        };
        header.setOnTouchListener(dragTouchListener);

        col.addView(header, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, (int) (30f * density)));

        // Content container: live TextureView VirtualDisplay + fallback status card
        FrameLayout contentHolder = new FrameLayout(context);
        contentHolder.setBackgroundColor(0xFF0B1120);

        textureView = new TextureView(context);
        textureView.setSurfaceTextureListener(new TextureView.SurfaceTextureListener() {
            @Override
            public void onSurfaceTextureAvailable(SurfaceTexture st, int width, int height) {
                releaseActiveSurface();
                activeSurface = new Surface(st);
                if (pipVisible) {
                    startEmbeddedYouTube(width, height);
                }
            }

            @Override
            public void onSurfaceTextureSizeChanged(SurfaceTexture st, int width, int height) {
                if (startedOnSlot && launcher != null && width > 32 && height > 32) {
                    final Surface s = activeSurface != null ? activeSurface : new Surface(st);
                    activeSurface = s;
                    final int w = width;
                    final int h = height;
                    new Thread(new Runnable() {
                        @Override
                        public void run() {
                            try {
                                launcher.resize(s, w, h, dpi, YT_PIP_SLOT);
                            } catch (Throwable t) {
                                Log.w(TAG, "resize failed", t);
                            }
                        }
                    }).start();
                }
            }

            @Override
            public boolean onSurfaceTextureDestroyed(SurfaceTexture st) {
                stopEmbeddedYouTube();
                releaseActiveSurface();
                return true;
            }

            @Override
            public void onSurfaceTextureUpdated(SurfaceTexture st) {
            }
        });

        final int touchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        textureView.setOnTouchListener(new OnTouchListener() {
            private long downTimeMs = 0L;

            @Override
            public boolean onTouch(View v, MotionEvent event) {
                if (!startedOnSlot || launcher == null) return false;
                if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
                int action = event.getActionMasked();
                long now = SystemClock.uptimeMillis();
                if (action == MotionEvent.ACTION_DOWN) {
                    downTimeMs = now;
                }
                final long dt = downTimeMs > 0L ? downTimeMs : now;
                try {
                    launcher.touch(dt, now, action, event.getX(), event.getY(), 0, YT_PIP_SLOT);
                } catch (Throwable ignored) {
                }
                if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                    if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(false);
                }
                return true;
            }
        });

        fallbackBox = new LinearLayout(context);
        fallbackBox.setOrientation(LinearLayout.VERTICAL);
        fallbackBox.setGravity(Gravity.CENTER);
        int fp = (int) (12f * density);
        fallbackBox.setPadding(fp, fp, fp, fp);
        fallbackBox.setBackgroundColor(0xE60F172A);
        // Allow dragging even by grabbing the fallback body area!
        fallbackBox.setOnTouchListener(dragTouchListener);

        statusLabel = new TextView(context);
        statusLabel.setText("\u25B6  Đang mở app YouTube…");
        statusLabel.setTextColor(0xF0FFFFFF);
        statusLabel.setTextSize(11f);
        statusLabel.setGravity(Gravity.CENTER);
        fallbackBox.addView(statusLabel, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        openDirectBtn = new TextView(context);
        openDirectBtn.setText("Mở app YouTube trực tiếp");
        openDirectBtn.setTextColor(Color.WHITE);
        openDirectBtn.setTextSize(11f);
        openDirectBtn.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        openDirectBtn.setGravity(Gravity.CENTER);
        GradientDrawable btnBg = new GradientDrawable();
        btnBg.setColor(0xFFDC2626);
        btnBg.setCornerRadius(14f * density);
        openDirectBtn.setBackground(btnBg);
        int bpx = (int) (14f * density);
        int bpy = (int) (6f * density);
        openDirectBtn.setPadding(bpx, bpy, bpx, bpy);
        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        btnLp.topMargin = (int) (10f * density);
        openDirectBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                String pkg = resolveInstalledYouTubePackage(getContext());
                if (pkg != null) {
                    launchYouTubeApp(getContext(), pkg);
                    closePip();
                } else {
                    Toast.makeText(getContext(), "Chưa cài đặt ứng dụng YouTube", Toast.LENGTH_SHORT).show();
                }
            }
        });
        openDirectBtn.setVisibility(GONE);
        fallbackBox.addView(openDirectBtn, btnLp);

        contentHolder.addView(textureView, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        contentHolder.addView(fallbackBox, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        col.addView(contentHolder, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        windowBox.addView(col, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // Bottom-right corner resize grip (◢)
        ResizeGripView grip = new ResizeGripView(context, density);
        grip.setContentDescription("Kéo để phóng to thu nhỏ YouTube PiP");
        FrameLayout.LayoutParams gripLp = new FrameLayout.LayoutParams((int) (26f * density), (int) (26f * density));
        gripLp.gravity = Gravity.BOTTOM | Gravity.END;
        grip.setOnTouchListener(new OnTouchListener() {
            private float downRawX, downRawY;
            private int startW, startH;

            @Override
            public boolean onTouch(View v, MotionEvent event) {
                int a = event.getActionMasked();
                if (a == MotionEvent.ACTION_DOWN) {
                    if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
                    downRawX = event.getRawX();
                    downRawY = event.getRawY();
                    if (VauPlayYtPipView.this.globalWindowMode) {
                        startW = VauPlayYtPipOverlay.getW();
                        startH = VauPlayYtPipOverlay.getH();
                    } else {
                        startW = pipW;
                        startH = pipH;
                    }
                    return true;
                } else if (a == MotionEvent.ACTION_MOVE) {
                    pipW = startW + Math.round(event.getRawX() - downRawX);
                    pipH = startH + Math.round(event.getRawY() - downRawY);
                    clampAndApply();
                    return true;
                } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                    saveBounds();
                    if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(false);
                    return true;
                }
                return false;
            }
        });
        windowBox.addView(grip, gripLp);

        if (globalWindowMode) {
            addView(windowBox, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            windowBox.setVisibility(VISIBLE);
        } else {
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(pipW, pipH);
            lp.gravity = Gravity.TOP | Gravity.START;
            addView(windowBox, lp);
            windowBox.setX(pipX);
            windowBox.setY(pipY);
            windowBox.setVisibility(GONE);
        }
        int _unused = touchSlop;
    }

    private void closePip() {
        if (globalWindowMode) {
            VauPlayYtPipOverlay.hide();
        }
        post(new Runnable() {
            @Override
            public void run() {
                VauPlayVip3State.setYtPipVisible(false);
            }
        });
    }

    public void startGlobalMode(String pkg, int w, int h) {
        this.activePkg = pkg;
        this.pipW = w;
        this.pipH = h;
        this.pipVisible = true;
        windowBox.setVisibility(VISIBLE);
        fallbackBox.setVisibility(VISIBLE);
        openDirectBtn.setVisibility(GONE);
        statusLabel.setText("\u25B6  Đang mở app YouTube…");
        if (textureView.isAvailable()) {
            if (activeSurface == null) {
                activeSurface = new Surface(textureView.getSurfaceTexture());
            }
            startEmbeddedYouTube(textureView.getWidth(), textureView.getHeight());
        }
    }

    public void shutdownEmbedded() {
        this.pipVisible = false;
        stopEmbeddedYouTube();
        releaseActiveSurface();
        if (launcher != null) {
            final AppLauncher al = launcher;
            launcher = null;
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        al.release();
                    } catch (Throwable ignored) {
                    }
                }
            }).start();
        }
    }

    public static String resolveInstalledYouTubePackage(Context ctx) {
        if (ctx == null) return null;
        PackageManager pm = ctx.getPackageManager();
        for (String pkg : YT_PACKAGES) {
            try {
                Intent i = pm.getLaunchIntentForPackage(pkg);
                if (i != null) return pkg;
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    public static boolean launchYouTubeApp(Context ctx, String pkg) {
        if (ctx == null || pkg == null) return false;
        PackageManager pm = ctx.getPackageManager();
        Intent intent = pm.getLaunchIntentForPackage(pkg);
        if (intent == null) {
            Toast.makeText(ctx, "Không mở được app YouTube (" + pkg + ")", Toast.LENGTH_SHORT).show();
            return false;
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);

        if (Build.VERSION.SDK_INT >= 24) {
            try {
                ActivityOptions opts = ActivityOptions.makeBasic();
                int sw = ctx.getResources().getDisplayMetrics().widthPixels;
                int sh = ctx.getResources().getDisplayMetrics().heightPixels;
                int w = Math.round(sw * 0.50f);
                int h = Math.round(sh * 0.60f);
                int left = Math.max(16, sw - w - 24);
                int top = Math.max(36, sh - h - 72);
                opts.setLaunchBounds(new Rect(left, top, left + w, top + h));
                try {
                    Method m = ActivityOptions.class.getMethod("setLaunchWindowingMode", int.class);
                    m.invoke(opts, 5);
                } catch (Throwable ignored) {
                }
                ctx.startActivity(intent, opts.toBundle());
                return true;
            } catch (Throwable t) {
                Log.w(TAG, "freeform launch fallback to normal", t);
            }
        }

        try {
            ctx.startActivity(intent);
            return true;
        } catch (Throwable t) {
            Toast.makeText(ctx, "Không mở được app YouTube: " + t.getMessage(), Toast.LENGTH_SHORT).show();
            return false;
        }
    }

    private TextView makeBarBtn(Context ctx, String txt, String desc, int bgColor, OnClickListener listener) {
        TextView b = new TextView(ctx);
        b.setText(txt);
        b.setContentDescription(desc);
        b.setTextColor(Color.WHITE);
        b.setTextSize(11.5f);
        b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        b.setGravity(Gravity.CENTER);
        GradientDrawable d = new GradientDrawable();
        d.setColor(bgColor);
        d.setCornerRadius(10f * density);
        b.setBackground(d);
        int sz = (int) (22f * density);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(sz, sz);
        lp.leftMargin = (int) (4f * density);
        b.setLayoutParams(lp);
        b.setOnClickListener(listener);
        return b;
    }

    private void stepSize(int dir) {
        zoomTier = Math.max(0, Math.min(2, zoomTier + dir));
        int parentW = getContainerWidth();
        int parentH = getContainerHeight();
        if (zoomTier == 0) {
            pipW = Math.min((int) (240f * density), (int) (parentW * 0.42f));
            pipH = (int) (160f * density);
        } else if (zoomTier == 1) {
            pipW = Math.min((int) (340f * density), (int) (parentW * 0.62f));
            pipH = (int) (220f * density);
        } else {
            pipW = Math.min((int) (parentW * 0.90f), (int) (540f * density));
            pipH = Math.min((int) (parentH * 0.80f), (int) (pipW * 0.64f));
        }
        clampAndApply();
        saveBounds();
    }

    public void setPipVisible(boolean visible) {
        if (globalWindowMode) return;
        if (visible) {
            if (VauPlayYtPipOverlay.isShowing()) {
                windowBox.setVisibility(GONE);
                return;
            }
            final String forced = VauPlayVip3State.getYtPipPkg();
            final String pkg = (forced != null && !forced.isEmpty()) ? forced : resolveInstalledYouTubePackage(getContext());
            if (pkg == null) {
                Toast.makeText(getContext(), "Chưa cài đặt ứng dụng YouTube trên máy", Toast.LENGTH_SHORT).show();
                post(new Runnable() {
                    @Override
                    public void run() {
                        VauPlayVip3State.setYtPipVisible(false);
                    }
                });
                return;
            }
            boolean bridgeReady = false;
            try {
                bridgeReady = AppLauncher.Companion.available(getContext());
            } catch (Throwable ignored) {
            }
            if (!bridgeReady) {
                launchYouTubeApp(getContext(), pkg);
                Toast.makeText(getContext(), "Mở YouTube (phát video rồi chuyển app để thu PiP nổi)", Toast.LENGTH_SHORT).show();
                post(new Runnable() {
                    @Override
                    public void run() {
                        VauPlayVip3State.setYtPipVisible(false);
                    }
                });
                return;
            }

            // Only promote to WindowManager when container matches real physical display;
            // otherwise run directly inside CarRuntime.Layered across ALL screens & Launcher.
            if (VauPlayYtPipOverlay.show(getContext(), pkg, getWidth(), getHeight())) {
                this.pipVisible = false;
                windowBox.setVisibility(GONE);
                return;
            }

            if (this.pipVisible) return;
            this.activePkg = pkg;
            this.pipVisible = true;
            windowBox.setVisibility(VISIBLE);
            fallbackBox.setVisibility(VISIBLE);
            openDirectBtn.setVisibility(GONE);
            statusLabel.setText("\u25B6  Đang khởi động app YouTube…");
            bringToFront();
            clampAndApply();
            if (textureView.isAvailable()) {
                if (activeSurface == null) {
                    activeSurface = new Surface(textureView.getSurfaceTexture());
                }
                startEmbeddedYouTube(textureView.getWidth(), textureView.getHeight());
            }
        } else {
            if (VauPlayYtPipOverlay.isShowing()) {
                VauPlayYtPipOverlay.hide();
            }
            if (!this.pipVisible) return;
            this.pipVisible = false;
            windowBox.setVisibility(GONE);
            stopEmbeddedYouTube();
        }
    }

    private void restartEmbeddedYouTube() {
        stopEmbeddedYouTube();
        if (textureView.isAvailable()) {
            if (activeSurface == null) {
                activeSurface = new Surface(textureView.getSurfaceTexture());
            }
            startEmbeddedYouTube(textureView.getWidth(), textureView.getHeight());
        }
    }

    private void startEmbeddedYouTube(final int w, final int h) {
        final String pkg = activePkg != null ? activePkg : resolveInstalledYouTubePackage(getContext());
        final Surface s = activeSurface;
        if (pkg == null || s == null || w < 32 || h < 32) return;

        fallbackBox.setVisibility(VISIBLE);
        openDirectBtn.setVisibility(GONE);
        statusLabel.setText("\u25B6  Đang mở app YouTube…");

        if (launcher == null) {
            try {
                launcher = new AppLauncher(getContext().getApplicationContext());
            } catch (Throwable t) {
                Log.e(TAG, "AppLauncher init failed", t);
                showFallbackError("Không khởi tạo được AppLauncher");
                return;
            }
        }
        final AppLauncher al = launcher;
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    boolean ok = al.connect();
                    if (!ok) {
                        postFallbackError("Chưa kết nối ADB/Shizuku bridge để nhúng YouTube PiP");
                        return;
                    }
                    int res = al.start(s, w, h, dpi, pkg, true, YT_PIP_SLOT);
                    if (res >= 0) {
                        startedOnSlot = true;
                        post(new Runnable() {
                            @Override
                            public void run() {
                                fallbackBox.setVisibility(GONE);
                            }
                        });
                    } else {
                        postFallbackError("Không mở được YouTube trong PiP (mã " + res + ")");
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "startEmbeddedYouTube failed", t);
                    postFallbackError("Lỗi mở app YouTube PiP");
                }
            }
        }).start();
    }

    private void postFallbackError(final String msg) {
        post(new Runnable() {
            @Override
            public void run() {
                showFallbackError(msg);
            }
        });
    }

    private void showFallbackError(String msg) {
        startedOnSlot = false;
        statusLabel.setText(msg);
        openDirectBtn.setVisibility(VISIBLE);
        fallbackBox.setVisibility(VISIBLE);
    }

    private void stopEmbeddedYouTube() {
        startedOnSlot = false;
        final AppLauncher al = launcher;
        final boolean keepRunning = VauPlayVip3State.isYtPipVisible();
        if (al != null) {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        if (keepRunning) {
                            al.detach(YT_PIP_SLOT);
                        } else {
                            al.stopSlot(YT_PIP_SLOT);
                        }
                    } catch (Throwable ignored) {
                    }
                }
            }).start();
        }
    }

    private void releaseActiveSurface() {
        if (activeSurface != null) {
            try {
                activeSurface.release();
            } catch (Throwable ignored) {
            }
            activeSurface = null;
        }
    }

    private int getContainerWidth() {
        int w = getWidth();
        if (w <= 0 && getParent() instanceof View) {
            w = ((View) getParent()).getWidth();
        }
        return w > 0 ? w : getResources().getDisplayMetrics().widthPixels;
    }

    private int getContainerHeight() {
        int h = getHeight();
        if (h <= 0 && getParent() instanceof View) {
            h = ((View) getParent()).getHeight();
        }
        return h > 0 ? h : getResources().getDisplayMetrics().heightPixels;
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        if (!globalWindowMode && w > 0 && h > 0) clampAndApply();
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        super.onLayout(changed, left, top, right, bottom);
        if (!globalWindowMode && (right - left) > 0 && (bottom - top) > 0) {
            clampAndApplyPositionOnly();
        }
    }

    private void clampAndApplyPositionOnly() {
        if (globalWindowMode) {
            VauPlayYtPipOverlay.updateBounds(Math.round(pipX), Math.round(pipY), pipW, pipH);
            pipX = VauPlayYtPipOverlay.getX();
            pipY = VauPlayYtPipOverlay.getY();
            pipW = VauPlayYtPipOverlay.getW();
            pipH = VauPlayYtPipOverlay.getH();
            return;
        }
        int parentW = getContainerWidth();
        int parentH = getContainerHeight();
        if (parentW > 0) {
            pipX = Math.max(0f, Math.min(Math.max(0f, parentW - pipW), pipX));
        }
        if (parentH > 0) {
            pipY = Math.max(0f, Math.min(Math.max(0f, parentH - pipH), pipY));
        }
        windowBox.setX(pipX);
        windowBox.setY(pipY);
    }

    private void clampAndApply() {
        if (globalWindowMode) {
            clampAndApplyPositionOnly();
            return;
        }
        int parentW = getContainerWidth();
        int parentH = getContainerHeight();
        int minW = (int) (190f * density);
        int minH = (int) (130f * density);
        int maxW = parentW > 0 ? Math.max(minW, (int) (parentW * 0.96f)) : (int) (540f * density);
        int maxH = parentH > 0 ? Math.max(minH, (int) (parentH * 0.90f)) : (int) (420f * density);

        pipW = Math.max(minW, Math.min(maxW, pipW));
        pipH = Math.max(minH, Math.min(maxH, pipH));

        FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) windowBox.getLayoutParams();
        if (lp == null || lp.width != pipW || lp.height != pipH || lp.leftMargin != 0 || lp.topMargin != 0) {
            if (lp == null) {
                lp = new FrameLayout.LayoutParams(pipW, pipH);
            } else {
                lp.width = pipW;
                lp.height = pipH;
                lp.leftMargin = 0;
                lp.topMargin = 0;
            }
            lp.gravity = Gravity.TOP | Gravity.START;
            windowBox.setLayoutParams(lp);
        }
        clampAndApplyPositionOnly();
    }

    private void saveBounds() {
        getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit()
                .putFloat(K_X, pipX)
                .putFloat(K_Y, pipY)
                .putInt(K_W, pipW)
                .putInt(K_H, pipH)
                .apply();
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        return false;
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        if (globalWindowMode) return super.dispatchTouchEvent(ev);
        if (!pipVisible) {
            pointerCaptured = false;
            return false;
        }
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            float x = ev.getX();
            float y = ev.getY();
            float wl = windowBox.getX();
            float wt = windowBox.getY();
            float wr = wl + Math.max(pipW, windowBox.getWidth());
            float wb = wt + Math.max(pipH, windowBox.getHeight());
            float tol = 8f * density;
            boolean inside = x >= wl - tol && x <= wr + tol && y >= wt - tol && y <= wb + tol;
            pointerCaptured = inside;
            if (!inside) return false;
            if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
            return super.dispatchTouchEvent(ev);
        }
        if (!pointerCaptured) return false;
        boolean handled = super.dispatchTouchEvent(ev);
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            pointerCaptured = false;
        }
        return handled;
    }

    @Override
    protected void onDetachedFromWindow() {
        super.onDetachedFromWindow();
        if (!globalWindowMode) {
            shutdownEmbedded();
        }
    }

    private static final class ResizeGripView extends View {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float density;

        ResizeGripView(Context ctx, float density) {
            super(ctx);
            this.density = density;
            paint.setColor(0xEE38BDF8);
            paint.setStrokeWidth(2.2f * density);
            paint.setStrokeCap(Paint.Cap.ROUND);
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth();
            float h = getHeight();
            float pad = 4f * density;
            canvas.drawLine(w - pad - 13f * density, h - pad, w - pad, h - pad - 13f * density, paint);
            canvas.drawLine(w - pad - 6f * density, h - pad, w - pad, h - pad - 6f * density, paint);
        }
    }
}
