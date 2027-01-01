package net.prototux.aare.vauplay;

import android.app.ActivityOptions;
import android.app.Notification;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.hardware.display.DisplayManager;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.service.notification.StatusBarNotification;
import android.view.Display;
import android.widget.RemoteViews;
import android.widget.Toast;

import java.lang.reflect.Method;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import net.prototux.aare.ui.car.CarUiState;

/**
 * Central real-time Navigation snapshot & control store for VauPlay Auto:
 * - Unifies Android Auto Trip + PhoneGuidance + Notification (subText/ETA/actions)
 * - Controls navigation voice mute/unmute
 * - Cancels turn-by-turn navigation cleanly (PendingIntent action + state reset)
 * - Dispatches destination searches inside the VirtualDisplay map slot & manages history
 */
public final class VauPlayNavDataStore {

    public static final class NavSnapshot {
        public boolean active;
        public int dir = VauPlayNavArrowView.DIR_STRAIGHT;
        public Bitmap arrowBmp;
        public String distVal = "";
        public String distUnit = "";
        public String street = "Chưa dẫn đường";
        public String minutesVal = "--";
        public String minutesLabel = "phút";
        public String kmVal = "--";
        public String kmLabel = "km còn lại";
        public String etaClock = "--:--";
        public String etaLabel = "đến lúc";
        public String navAppLabel = "Google Maps";
        public String activeQuery = "";
        public boolean voiceMuted;
    }

    private static final String PREFS = "vauplay_nav_store";
    private static final String KEY_MUTED = "nav_voice_muted";
    private static final String KEY_HISTORY = "nav_search_history";
    private static final int MAX_HISTORY = 6;

    private static final Pattern PAT_DIST = Pattern.compile("(\\d+(?:[.,]\\d+)?)\\s*(km|m|mi|ft|yd)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern PAT_HM = Pattern.compile("(\\d+)\\s*(?:giờ|gio|h|hr|hrs)\\s*(\\d+)?\\s*(?:phút|phut|min|m)?", Pattern.CASE_INSENSITIVE);
    private static final Pattern PAT_MIN = Pattern.compile("(\\d+)\\s*(?:phút|phut|mins?|p\\b)", Pattern.CASE_INSENSITIVE);
    private static final Pattern PAT_CLOCK = Pattern.compile("\\b(\\d{1,2}:\\d{2})(?:\\s*(AM|PM))?\\b", Pattern.CASE_INSENSITIVE);

    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static final List<Runnable> LISTENERS = new ArrayList<>();

    private static volatile boolean sVoiceMuted = false;
    private static volatile boolean sPrefsLoaded = false;
    private static volatile boolean sNavPermsChecked = false;
    private static volatile boolean sPlaybackCallbackRegistered = false;
    private static volatile boolean sHiddenApiBypassed = false;
    private static volatile Handler sAudioHandler = null;
    private static volatile boolean sTempMusicMutedForGuidance = false;
    private static volatile int sSavedMusicVol = -1;
    private static volatile android.media.AudioFocusRequest sNavMuteFocusReq = null;
    private static volatile boolean sPrivSinkActive = false;
    private static volatile Object sPrivPolicyHandle = null;
    private static volatile android.os.ParcelFileDescriptor sPrivPipe = null;
    private static volatile Thread sPrivDrainThread = null;
    private static final int GUIDANCE_POLICY_KEY = 0x56415512;
    private static final Runnable RESTORE_MUSIC_RUNNABLE = new Runnable() {
        @Override public void run() { restoreTempMusicMute(null); }
    };
    private static final Runnable ABANDON_NAV_FOCUS_RUNNABLE = new Runnable() {
        @Override public void run() { abandonNavMuteFocus(null); }
    };
    private static volatile Context sAppCtx = null;

    private static volatile String sNotifKey = "";
    private static volatile String sNotifPkg = "";
    private static volatile String sNotifTitle = "";
    private static volatile String sNotifText = "";
    private static volatile String sNotifSubText = "";
    private static volatile boolean sNotifIsNavCategory = false;
    private static volatile long sNotifPostedAt = 0L;
    private static volatile PendingIntent sCancelAction = null;
    private static volatile String sCancelledFingerprint = "";
    private static volatile String sCancelledPkg = "";
    private static volatile long sCancelledAt = 0L;

    private static volatile String sManualQuery = "";
    private static volatile long sManualQueryAt = 0L;
    private static volatile long sLastLiveScanAt = 0L;

    // Live Waze Mod Binder telemetry (from com.waze.gw.WazeModDataService via VauPlayWazeSpeedBridge)
    private static volatile boolean sWmNavigating = false;
    private static volatile int sWmTurn = 0;
    private static volatile int sWmTurnDistM = -1;
    private static volatile int sWmExitNum = 0;
    private static volatile String sWmNextStreet = "";
    private static volatile String sWmCurStreet = "";
    private static volatile String sWmEtaClock = "";
    private static volatile int sWmEtaMin = -1;
    private static volatile int sWmRemM = -1;
    private static volatile long sWmUpdatedAt = 0L;

    private VauPlayNavDataStore() {}

    public static void ensurePrefs(Context ctx) {
        if (ctx != null && sAppCtx == null) {
            sAppCtx = ctx.getApplicationContext();
        }
        if (!sPrefsLoaded && ctx != null) {
            try {
                SharedPreferences sp = ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
                sVoiceMuted = sp.getBoolean(KEY_MUTED, false);
                sPrefsLoaded = true;
            } catch (Throwable ignored) {
            }
        }
        if (ctx != null) {
            ensurePlaybackSilencer(ctx);
            syncPrivilegedGuidanceSink(ctx);
            ensureNavNotificationPermissions(ctx);
        }
    }

    /**
     * Auto-grants POST_NOTIFICATIONS + POST_NOTIFICATION appop via AdbBridge once per process
     * for all installed navigation apps (especially official Google Maps which ships denied on some phones).
     */
    private static void ensureNavNotificationPermissions(final Context ctx) {
        if (sNavPermsChecked || ctx == null) return;
        sNavPermsChecked = true;
        final Context app = ctx.getApplicationContext();
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                    Object inst = adbCls.getField("INSTANCE").get(null);
                    Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
                    PackageManager pm = app.getPackageManager();
                    String[] pkgs = {
                            "com.google.android.apps.maps",
                            "org.ungoogled.android.apps.maps.microg1",
                            "com.chisadin.linhtinh",
                            "com.chisadin.wazemod",
                            "com.waze"
                    };
                    for (String pkg : pkgs) {
                        try {
                            pm.getPackageInfo(pkg, 0);
                        } catch (Throwable notInstalled) {
                            continue;
                        }
                        String cmd = "pm grant " + pkg + " android.permission.POST_NOTIFICATIONS 2>/dev/null; "
                                + "appops set " + pkg + " POST_NOTIFICATION allow 2>/dev/null";
                        shellM.invoke(inst, app, cmd, 2500L);
                        android.util.Log.i("VauPlayNavDataStore", "ensured POST_NOTIFICATIONS for " + pkg);
                    }
                } catch (Throwable t) {
                    android.util.Log.w("VauPlayNavDataStore", "ensureNavNotifPerms err: " + t.getMessage());
                }
            }
        }, "vau-nav-perms");
        t.setDaemon(true);
        t.start();
    }

    public static boolean isVoiceMutedFast() {
        return sVoiceMuted;
    }

    private static void ensureHiddenApiExempt() {
        if (sHiddenApiBypassed) return;
        sHiddenApiBypassed = true;
        try {
            Class<?> cls = Class.forName("org.lsposed.hiddenapibypass.HiddenApiBypass");
            cls.getMethod("addHiddenApiExemptions", String[].class)
                    .invoke(null, (Object) new String[]{"Landroid/media/", "Landroid/media/audiopolicy/"});
        } catch (Throwable ignored) {
        }
    }

    private static Handler getAudioHandler() {
        if (sAudioHandler != null) return sAudioHandler;
        synchronized (VauPlayNavDataStore.class) {
            if (sAudioHandler == null) {
                android.os.HandlerThread ht = new android.os.HandlerThread(
                        "VauPlayNavSilencer", android.os.Process.THREAD_PRIORITY_URGENT_AUDIO);
                ht.start();
                sAudioHandler = new Handler(ht.getLooper());
            }
        }
        return sAudioHandler;
    }

    private static void ensurePlaybackSilencer(Context ctx) {
        if (sPlaybackCallbackRegistered || ctx == null || Build.VERSION.SDK_INT < 26) return;
        final Context app = ctx.getApplicationContext();
        sAppCtx = app;
        ensureHiddenApiExempt();
        try {
            final AudioManager am = (AudioManager) app.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            sPlaybackCallbackRegistered = true;
            Handler ah = getAudioHandler();
            am.registerAudioPlaybackCallback(new AudioManager.AudioPlaybackCallback() {
                @Override
                public void onPlaybackConfigChanged(List<android.media.AudioPlaybackConfiguration> configs) {
                    handleAudioPlaybackChanged(app, am, configs);
                }
            }, ah);
        } catch (Throwable ignored) {
        }
    }

    private static void syncPrivilegedGuidanceSink(final Context ctx) {
        if (ctx == null || Build.VERSION.SDK_INT < 29) return;
        if (!sVoiceMuted || VauPlayAudioGain.isCarAudioActive()) {
            stopPrivilegedGuidanceSink();
            return;
        }
        if (sPrivSinkActive) return;
        getAudioHandler().post(new Runnable() {
            @Override
            public void run() {
                if (!sVoiceMuted || sPrivSinkActive || VauPlayAudioGain.isCarAudioActive()) return;
                Context app = ctx.getApplicationContext();
                try {
                    Class<?> cmCls = Class.forName("net.prototux.aare.audio.CaptureMethods");
                    Object cmInst = cmCls.getField("INSTANCE").get(null);
                    boolean hasPolicy = Boolean.TRUE.equals(cmCls.getMethod("audioPolicyAvailable", Context.class).invoke(cmInst, app));
                    if (hasPolicy) {
                        AudioManager am = (AudioManager) app.getSystemService(Context.AUDIO_SERVICE);
                        Class<?> apcCls = Class.forName("net.prototux.aare.audio.AudioPolicyCapture");
                        Object apcInst = apcCls.getField("INSTANCE").get(null);
                        Object handle = apcCls.getMethod("open", Context.class, AudioManager.class, int[].class, int.class, int.class, Looper.class, Context.class)
                                .invoke(apcInst, app, am, new int[]{12, 16}, 16000, 1, getAudioHandler().getLooper(), null);
                        if (handle != null) {
                            sPrivPolicyHandle = handle;
                            sPrivSinkActive = true;
                            final android.media.AudioRecord rec = (android.media.AudioRecord) handle.getClass().getMethod("getRecord").invoke(handle);
                            rec.startRecording();
                            Thread t = new Thread(new Runnable() {
                                @Override public void run() {
                                    byte[] buf = new byte[1024];
                                    while (sPrivSinkActive && sVoiceMuted && !VauPlayAudioGain.isCarAudioActive()) {
                                        try {
                                            if (rec.read(buf, 0, buf.length) < 0) break;
                                        } catch (Throwable ignored) { break; }
                                    }
                                    stopPrivilegedGuidanceSink();
                                }
                            }, "VauPlayGuidanceSink");
                            t.setDaemon(true);
                            sPrivDrainThread = t;
                            t.start();
                            return;
                        }
                    }
                    boolean hasShizuku = Boolean.TRUE.equals(cmCls.getMethod("shizukuAvailable").invoke(cmInst));
                    if (hasShizuku) {
                        Class<?> saCls = Class.forName("net.prototux.aare.audio.ShellAudio");
                        Object saInst = saCls.getField("INSTANCE").get(null);
                        final Object svc = saCls.getMethod("acquire", Context.class).invoke(saInst, app);
                        if (svc != null) {
                            final android.os.ParcelFileDescriptor pfd = (android.os.ParcelFileDescriptor) svc.getClass()
                                    .getMethod("startPolicy", int.class, int.class, int.class, int[].class)
                                    .invoke(svc, GUIDANCE_POLICY_KEY, 16000, 1, new int[]{12, 16});
                            if (pfd != null) {
                                sPrivPipe = pfd;
                                sPrivSinkActive = true;
                                Thread t = new Thread(new Runnable() {
                                    @Override public void run() {
                                        try (java.io.FileInputStream fis = new android.os.ParcelFileDescriptor.AutoCloseInputStream(pfd)) {
                                            byte[] buf = new byte[1024];
                                            while (sPrivSinkActive && sVoiceMuted && !VauPlayAudioGain.isCarAudioActive()) {
                                                if (fis.read(buf) < 0) break;
                                            }
                                        } catch (Throwable ignored) {
                                        } finally {
                                            try { svc.getClass().getMethod("stopPolicy", int.class).invoke(svc, GUIDANCE_POLICY_KEY); } catch (Throwable ignored) {}
                                            try { Class.forName("net.prototux.aare.audio.ShellAudio").getMethod("release").invoke(Class.forName("net.prototux.aare.audio.ShellAudio").getField("INSTANCE").get(null)); } catch (Throwable ignored) {}
                                            sPrivSinkActive = false;
                                        }
                                    }
                                }, "VauPlayShizukuSink");
                                t.setDaemon(true);
                                sPrivDrainThread = t;
                                t.start();
                            }
                        }
                    }
                } catch (Throwable ignored) {
                }
            }
        });
    }

    private static void stopPrivilegedGuidanceSink() {
        sPrivSinkActive = false;
        Object h = sPrivPolicyHandle;
        sPrivPolicyHandle = null;
        if (h != null) {
            try { h.getClass().getMethod("close").invoke(h); } catch (Throwable ignored) {}
        }
        android.os.ParcelFileDescriptor pfd = sPrivPipe;
        sPrivPipe = null;
        if (pfd != null) {
            try { pfd.close(); } catch (Throwable ignored) {}
        }
    }

    private static boolean isGuidanceAttr(android.media.AudioAttributes attr) {
        if (attr == null) return false;
        int usage = attr.getUsage();
        if (usage == android.media.AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE || usage == 16) {
            return true;
        }
        int ct = attr.getContentType();
        return ct == android.media.AudioAttributes.CONTENT_TYPE_SPEECH
                && usage != android.media.AudioAttributes.USAGE_MEDIA
                && usage != android.media.AudioAttributes.USAGE_VOICE_COMMUNICATION
                && usage != android.media.AudioAttributes.USAGE_GAME;
    }

    private static void handleAudioPlaybackChanged(Context ctx, AudioManager am, List<android.media.AudioPlaybackConfiguration> configs) {
        if (am == null || configs == null || Build.VERSION.SDK_INT < 26) return;
        if (!sVoiceMuted) {
            restoreTempMusicMute(am);
            abandonNavMuteFocus(am);
            stopPrivilegedGuidanceSink();
            return;
        }
        syncPrivilegedGuidanceSink(ctx);
        boolean navPlaying = false;
        for (android.media.AudioPlaybackConfiguration cfg : configs) {
            if (cfg == null) continue;
            android.media.AudioAttributes attr = cfg.getAudioAttributes();
            if (!isGuidanceAttr(attr)) continue;
            int pState = -1;
            try {
                Object st = cfg.getClass().getMethod("getPlayerState").invoke(cfg);
                if (st instanceof Integer) pState = (Integer) st;
            } catch (Throwable ignored) {
            }
            if (pState == 2 || pState == -1) {
                navPlaying = true;
                try {
                    Object proxy = cfg.getClass().getMethod("getPlayerProxy").invoke(cfg);
                    if (proxy != null) {
                        proxy.getClass().getMethod("setVolume", float.class).invoke(proxy, 0.0f);
                    }
                } catch (Throwable ignored) {
                }
            }
        }
        if (navPlaying) {
            suppressExternalGuidanceBurst(am);
        } else {
            restoreTempMusicMute(am);
        }
    }

    private static void suppressExternalGuidanceBurst(AudioManager am) {
        if (am == null || Build.VERSION.SDK_INT < 26) return;
        Handler ah = getAudioHandler();
        try {
            android.media.AudioAttributes attrs = new android.media.AudioAttributes.Builder()
                    .setUsage(android.media.AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
                    .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build();
            android.media.AudioFocusRequest req = new android.media.AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE)
                    .setAudioAttributes(attrs)
                    .setWillPauseWhenDucked(true)
                    .build();
            sNavMuteFocusReq = req;
            am.requestAudioFocus(req);
            ah.removeCallbacks(ABANDON_NAV_FOCUS_RUNNABLE);
            ah.postDelayed(ABANDON_NAV_FOCUS_RUNNABLE, 1100L);
        } catch (Throwable ignored) {
        }
        if (sPrivSinkActive || VauPlayAudioGain.isCarAudioActive()) {
            restoreTempMusicMute(am);
            return;
        }
        try {
            if (!sTempMusicMutedForGuidance) {
                int curVol = am.getStreamVolume(AudioManager.STREAM_MUSIC);
                if (curVol > 0) {
                    sSavedMusicVol = curVol;
                }
                sTempMusicMutedForGuidance = true;
            }
            if (!am.isStreamMute(AudioManager.STREAM_MUSIC)) {
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_MUTE, 0);
            }
            if (am.getStreamVolume(AudioManager.STREAM_MUSIC) > 0) {
                am.setStreamVolume(AudioManager.STREAM_MUSIC, 0, 0);
            }
            ah.removeCallbacks(RESTORE_MUSIC_RUNNABLE);
            ah.postDelayed(RESTORE_MUSIC_RUNNABLE, 1900L);
        } catch (Throwable ignored) {
        }
    }

    private static void abandonNavMuteFocus(AudioManager amIn) {
        try {
            AudioManager am = amIn;
            if (am == null && sAppCtx != null) {
                am = (AudioManager) sAppCtx.getSystemService(Context.AUDIO_SERVICE);
            }
            if (am != null && Build.VERSION.SDK_INT >= 26 && sNavMuteFocusReq != null) {
                am.abandonAudioFocusRequest(sNavMuteFocusReq);
            }
        } catch (Throwable ignored) {
        }
    }

    private static void restoreTempMusicMute(AudioManager amIn) {
        if (!sTempMusicMutedForGuidance) return;
        sTempMusicMutedForGuidance = false;
        int restoreVol = sSavedMusicVol;
        sSavedMusicVol = -1;
        try {
            AudioManager am = amIn;
            if (am == null && sAppCtx != null) {
                am = (AudioManager) sAppCtx.getSystemService(Context.AUDIO_SERVICE);
            }
            if (am != null) {
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_UNMUTE, 0);
                if (restoreVol > 0 && am.getStreamVolume(AudioManager.STREAM_MUSIC) == 0) {
                    am.setStreamVolume(AudioManager.STREAM_MUSIC, restoreVol, 0);
                }
            }
        } catch (Throwable ignored) {
        }
    }

    public static synchronized void addListener(Runnable r) {
        if (r != null && !LISTENERS.contains(r)) LISTENERS.add(r);
    }

    public static synchronized void removeListener(Runnable r) {
        LISTENERS.remove(r);
    }

    public static void notifyListeners() {
        final Runnable[] copy;
        synchronized (VauPlayNavDataStore.class) {
            if (LISTENERS.isEmpty()) return;
            copy = LISTENERS.toArray(new Runnable[0]);
        }
        UI.post(new Runnable() {
            @Override
            public void run() {
                for (Runnable r : copy) {
                    try { r.run(); } catch (Throwable ignored) {}
                }
            }
        });
    }

    public static boolean isVoiceMuted(Context ctx) {
        ensurePrefs(ctx);
        return sVoiceMuted;
    }

    public static void toggleVoiceMuted(Context ctx) {
        ensurePrefs(ctx);
        boolean next = !sVoiceMuted;
        sVoiceMuted = next;
        try {
            if (ctx != null) {
                ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                        .edit().putBoolean(KEY_MUTED, next).apply();
                AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
                if (next) {
                    try {
                        java.lang.reflect.Field f = VauPlayLuxAiOrb.class.getDeclaredField("sTts");
                        f.setAccessible(true);
                        Object tts = f.get(null);
                        if (tts instanceof android.speech.tts.TextToSpeech) {
                            ((android.speech.tts.TextToSpeech) tts).stop();
                        }
                    } catch (Throwable ignored) {}
                    syncPrivilegedGuidanceSink(ctx);
                    if (am != null) {
                        suppressExternalGuidanceBurst(am);
                    }
                    Toast.makeText(ctx, "Đã tắt giọng nói dẫn đường", Toast.LENGTH_SHORT).show();
                } else {
                    stopPrivilegedGuidanceSink();
                    restoreTempMusicMute(am);
                    abandonNavMuteFocus(am);
                    Toast.makeText(ctx, "Đã bật giọng nói dẫn đường", Toast.LENGTH_SHORT).show();
                }
            }
        } catch (Throwable ignored) {
        }
        notifyListeners();
    }

    public static void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null) return;
        try {
            Notification n = sbn.getNotification();
            if (n == null) return;
            String pkg = sbn.getPackageName();
            if (!isKnownNavPackage(pkg)) return;
            ingestNavNotification(sbn, false);
        } catch (Throwable ignored) {
        }
    }

    private static boolean isBackgroundServiceNotification(Notification n, String title, String text, String sub) {
        if (n == null) return true;
        String ch = "";
        try {
            if (Build.VERSION.SDK_INT >= 26 && n.getChannelId() != null) {
                ch = n.getChannelId().toLowerCase(Locale.ROOT);
            }
        } catch (Throwable ignored) {}
        if (ch.contains("wazemod_bubble") || ch.contains("close_waze") || ch.contains("keep_alive") || ch.contains("keepalive")) {
            return true;
        }
        String low = (title + " " + text + " " + sub).toLowerCase(Locale.ROOT);
        if (low.contains("đang hoạt động dưới nền") || low.contains("dang hoat dong duoi nen")
                || low.contains("dịch vụ định vị waze mod") || low.contains("dich vu dinh vi waze mod")
                || low.contains("running in the background")) {
            return true;
        }
        // Generic CATEGORY_SERVICE notification with zero distance/duration/clock is not a route
        if (Notification.CATEGORY_SERVICE.equals(n.category)) {
            if (!PAT_DIST.matcher(low).find() && !PAT_MIN.matcher(low).find() && !PAT_CLOCK.matcher(low).find()) {
                return true;
            }
        }
        return false;
    }

    private static String extractRemoteViewsText(Notification n) {
        if (n == null || sAppCtx == null) return "";
        RemoteViews[] candidates = {n.bigContentView, n.headsUpContentView, n.contentView};
        StringBuilder sb = new StringBuilder();
        for (RemoteViews rv : candidates) {
            if (rv == null) continue;
            try {
                android.widget.FrameLayout container = new android.widget.FrameLayout(sAppCtx);
                android.view.View inflated = rv.apply(sAppCtx, container);
                collectTextRecursive(inflated, sb);
                if (sb.length() > 0) break;
            } catch (Throwable ignored) {}
        }
        return sb.toString().trim();
    }

    private static void collectTextRecursive(android.view.View v, StringBuilder sb) {
        if (v == null) return;
        if (v instanceof android.widget.TextView) {
            CharSequence cs = ((android.widget.TextView) v).getText();
            if (cs != null) {
                String t = cs.toString().trim();
                if (!t.isEmpty() && t.length() <= 120) {
                    if (sb.length() > 0) sb.append(" · ");
                    sb.append(t);
                }
            }
        } else if (v instanceof android.view.ViewGroup) {
            android.view.ViewGroup vg = (android.view.ViewGroup) v;
            for (int i = 0; i < vg.getChildCount(); i++) {
                collectTextRecursive(vg.getChildAt(i), sb);
            }
        }
    }

    private static boolean ingestNavNotification(StatusBarNotification sbn, boolean silent) {
        try {
            Notification n = sbn.getNotification();
            if (n == null) return false;
            String pkg = sbn.getPackageName();
            if (!isKnownNavPackage(pkg)) return false;

            Bundle ex = n.extras;
            String title = ex != null ? charSeqStr(ex.getCharSequence(Notification.EXTRA_TITLE)) : "";
            String text = ex != null ? charSeqStr(ex.getCharSequence(Notification.EXTRA_TEXT)) : "";
            String sub = ex != null ? charSeqStr(ex.getCharSequence(Notification.EXTRA_SUB_TEXT)) : "";
            String big = ex != null ? charSeqStr(ex.getCharSequence(Notification.EXTRA_BIG_TEXT)) : "";
            String info = ex != null ? charSeqStr(ex.getCharSequence(Notification.EXTRA_INFO_TEXT)) : "";

            // Ignore Waze Mod keep-alive / foreground service notifications so they NEVER wipe live Maps routes!
            if (isBackgroundServiceNotification(n, title, text, sub)) {
                return false;
            }

            String combinedSub = joinNonEmpty(" · ", sub, info, big);
            if (!PAT_DIST.matcher(title + " " + text + " " + combinedSub).find()
                    && !PAT_MIN.matcher(title + " " + text + " " + combinedSub).find()) {
                String rvText = extractRemoteViewsText(n);
                if (!rvText.isEmpty()) {
                    combinedSub = joinNonEmpty(" · ", combinedSub, rvText);
                    if (title.isEmpty()) title = rvText;
                }
            }

            String fp = pkg + "|" + title + "|" + text + "|" + combinedSub;
            long now = System.currentTimeMillis();
            if ((now - sCancelledAt) < 12000L && fp.equals(sCancelledFingerprint)) {
                return false;
            }
            if (!fp.equals(sCancelledFingerprint)) {
                // New route or different package arrived — lift cancellation suppression immediately
                sCancelledFingerprint = "";
                if (!pkg.equals(sCancelledPkg)) {
                    sCancelledAt = 0L;
                    sCancelledPkg = "";
                }
            }

            PendingIntent cancelPi = null;
            if (n.actions != null) {
                for (Notification.Action act : n.actions) {
                    if (isRouteExitAction(n, act)) {
                        cancelPi = act.actionIntent;
                        break;
                    }
                }
            }

            sNotifKey = sbn.getKey() != null ? sbn.getKey() : "";
            sNotifPkg = pkg;
            sNotifTitle = title;
            sNotifText = text;
            sNotifSubText = combinedSub;
            sNotifIsNavCategory = Notification.CATEGORY_NAVIGATION.equals(n.category)
                    || (n.flags & Notification.FLAG_ONGOING_EVENT) != 0;
            sNotifPostedAt = System.currentTimeMillis();
            sCancelAction = cancelPi;
            android.util.Log.i("VauPlayNavDataStore", "notif pkg=" + pkg + " cat=" + n.category + " title=" + title + " text=" + text + " sub=" + combinedSub);
            if (!silent) notifyListeners();
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static void maybeScanLiveNotifications() {
        long now = System.currentTimeMillis();
        if (now - sLastLiveScanAt < 1500L) return;
        sLastLiveScanAt = now;
        try {
            Class<?> cnl = Class.forName("net.prototux.aare.notify.CarNotificationListener");
            StatusBarNotification[] live = (StatusBarNotification[]) cnl.getMethod("getLiveNotifications").invoke(null);
            if (live == null) return;
            for (StatusBarNotification sbn : live) {
                if (sbn != null && isKnownNavPackage(sbn.getPackageName())) {
                    ingestNavNotification(sbn, true);
                }
            }
        } catch (Throwable ignored) {}
    }

    public static void onNotificationRemoved(StatusBarNotification sbn) {
        if (sbn == null) return;
        String pkg = sbn.getPackageName();
        String key = sbn.getKey();
        if ((key != null && key.equals(sNotifKey)) || (pkg != null && pkg.equals(sNotifPkg))) {
            clearCachedNotification();
            notifyListeners();
        }
    }

    private static void clearCachedNotification() {
        sNotifKey = "";
        sNotifTitle = "";
        sNotifText = "";
        sNotifSubText = "";
        sCancelAction = null;
    }

    public static boolean updateFromWazeMod(boolean navigating, int turn, int turnDistM, int exitNum,
                                            String nextStreet, String curStreet,
                                            String etaClock, int etaMin, int remM) {
        String nNext = nextStreet != null ? nextStreet.trim() : "";
        String nCur = curStreet != null ? curStreet.trim() : "";
        String nEta = etaClock != null ? etaClock.trim() : "";
        long now = System.currentTimeMillis();

        if (!navigating) {
            boolean wasActive = sWmNavigating;
            sWmNavigating = false;
            sWmTurn = 0;
            sWmTurnDistM = -1;
            sWmExitNum = 0;
            sWmNextStreet = "";
            sWmCurStreet = nCur;
            sWmEtaClock = "";
            sWmEtaMin = -1;
            sWmRemM = -1;
            sWmUpdatedAt = now;
            if (sCancelledFingerprint.startsWith("wazemod|")) {
                sCancelledFingerprint = "";
            }
            if (wasActive) {
                notifyListeners();
                return true;
            }
            return false;
        }

        String fp = "wazemod|" + nNext + "|" + nEta + "|" + (remM / 100);
        if ((now - sCancelledAt) < 12000L && fp.equals(sCancelledFingerprint)) {
            return false;
        }
        if (!fp.equals(sCancelledFingerprint) && sCancelledFingerprint.startsWith("wazemod|")) {
            sCancelledFingerprint = "";
            if (isWazePkg(sCancelledPkg)) {
                sCancelledAt = 0L;
                sCancelledPkg = "";
            }
        }

        boolean changed = !sWmNavigating
                || sWmTurn != turn
                || sWmTurnDistM != turnDistM
                || sWmExitNum != exitNum
                || !sWmNextStreet.equals(nNext)
                || !sWmEtaClock.equals(nEta)
                || sWmEtaMin != etaMin
                || sWmRemM != remM;

        sWmNavigating = true;
        sWmTurn = turn;
        sWmTurnDistM = turnDistM;
        sWmExitNum = exitNum;
        sWmNextStreet = nNext;
        sWmCurStreet = nCur;
        sWmEtaClock = nEta;
        sWmEtaMin = etaMin;
        sWmRemM = remM;
        sWmUpdatedAt = now;

        if (changed) {
            notifyListeners();
        }
        return changed;
    }

    private static boolean isRouteExitAction(Notification n, Notification.Action act) {
        if (n == null || act == null || act.actionIntent == null) return false;
        String ch = "";
        try {
            if (Build.VERSION.SDK_INT >= 26 && n.getChannelId() != null) {
                ch = n.getChannelId().toLowerCase(Locale.ROOT);
            }
        } catch (Throwable ignored) {}
        if (ch.contains("close_waze") || ch.contains("wazemod_bubble") || ch.contains("keep_alive") || ch.contains("keepalive")) {
            return false;
        }
        String at = act.title != null ? act.title.toString().trim().toLowerCase(Locale.ROOT) : "";
        if (at.isEmpty()) return false;
        // STRICTLY block app-closing actions (e.g. Waze Mod CLOSE_WAZE_CHANNEL "Tắt")
        boolean isCloseApp = at.contains("tắt waze") || at.contains("tat waze")
                || at.contains("close waze") || at.contains("đóng waze") || at.contains("dong waze")
                || at.equals("tắt") || at.equals("tat") || at.equals("close") || at.equals("đóng") || at.equals("dong");
        if (isCloseApp) return false;
        return at.contains("thoát chế độ") || at.contains("thoat che do")
                || at.contains("thoát") || at.contains("thoat")
                || at.contains("exit")
                || at.contains("dừng") || at.contains("dung")
                || at.contains("hủy") || at.contains("huỷ") || at.contains("huy")
                || at.contains("cancel")
                || at.contains("stop")
                || at.contains("kết thúc") || at.contains("ket thuc")
                || at.contains("end route")
                || at.contains("đóng chỉ đường") || at.contains("dong chi duong");
    }

    private static boolean sendPendingIntentBgAllowed(Context ctx, PendingIntent pi) {
        if (pi == null) return false;
        try {
            if (Build.VERSION.SDK_INT >= 34) {
                ActivityOptions ao = ActivityOptions.makeBasic();
                ao.setPendingIntentBackgroundActivityStartMode(
                        ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED);
                pi.send(ctx, 0, null, null, null, null, ao.toBundle());
                return true;
            }
        } catch (Throwable t) {
            android.util.Log.w("VauPlayNavDataStore", "pi.send(bgAllowed) err: " + t.getMessage());
        }
        try {
            pi.send();
            return true;
        } catch (Throwable t) {
            android.util.Log.w("VauPlayNavDataStore", "pi.send() err: " + t.getMessage());
            return false;
        }
    }

    private static boolean isWazePkg(String pkg) {
        if (pkg == null) return false;
        String low = pkg.toLowerCase(Locale.ROOT);
        return low.contains("waze") || low.contains("chisadin");
    }

    /**
     * Cancels active Waze Mod navigation cleanly WITHOUT closing Waze Mod:
     * Opens the bottom ETA drawer and taps btnStopNav ("Huỷ") on Waze Mod's own VirtualDisplay,
     * adapting automatically to both dock-shown (2640x979) and dock-hidden (2640x1216) display heights.
     */
    private static void cancelWazeModRouteViaAdb(final Context ctx) {
        if (ctx == null) return;
        final Context app = ctx.getApplicationContext();
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                    Object inst = adbCls.getField("INSTANCE").get(null);
                    Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);

                    // 1) Find Waze Mod's VirtualDisplay ID
                    String actOut = String.valueOf(shellM.invoke(inst, app,
                            "dumpsys activity activities | grep -E 'Display #|topResumedActivity='", 2000L));
                    int wazeDisp = -1;
                    int curDisp = -1;
                    for (String line : actOut.split("\n")) {
                        Matcher md = Pattern.compile("Display #(\\d+)").matcher(line);
                        if (md.find()) {
                            curDisp = safeInt(md.group(1), -1);
                        } else if (curDisp > 0 && curDisp != 90000
                                && (line.contains("com.chisadin.linhtinh") || line.contains("com.chisadin.wazemod") || line.contains("com.waze"))) {
                            wazeDisp = curDisp;
                            break;
                        }
                    }
                    if (wazeDisp <= 0) {
                        android.util.Log.w("VauPlayNavDataStore", "cancelWazeMod: no active Waze display found");
                        return;
                    }

                    // 2) Query exact VirtualDisplay width x height (handles both 2640x979 and 2640x1216)
                    int dispW = 2640;
                    int dispH = 979;
                    String dispOut = String.valueOf(shellM.invoke(inst, app,
                            "dumpsys display | grep -E 'displayId " + wazeDisp + ",'", 2000L));
                    Matcher mSz = Pattern.compile("real\\s+(\\d+)\\s*x\\s*(\\d+)").matcher(dispOut);
                    if (mSz.find()) {
                        dispW = safeInt(mSz.group(1), dispW);
                        dispH = safeInt(mSz.group(2), dispH);
                    }

                    int barX = Math.round(dispW * 0.50f);
                    int barY = Math.max(40, dispH - Math.round(dispH * 0.04f));
                    // Verified against Waze Mod UI dump: btnStopNav [1584,900][1754,979] on 2640x979
                    int huyX = Math.round(dispW * 0.632f);
                    int huyY = Math.max(40, dispH - 39);

                    android.util.Log.i("VauPlayNavDataStore",
                            "cancelWazeMod disp=" + wazeDisp + " " + dispW + "x" + dispH
                                    + " bar=(" + barX + "," + barY + ") huy=(" + huyX + "," + huyY + ")");

                    // 3) Tap ETA bar to open route sheet, wait, then tap Huỷ (btnStopNav)
                    shellM.invoke(inst, app, "input -d " + wazeDisp + " tap " + barX + " " + barY, 1500L);
                    Thread.sleep(550L);
                    shellM.invoke(inst, app, "input -d " + wazeDisp + " tap " + huyX + " " + huyY, 1500L);
                    android.util.Log.i("VauPlayNavDataStore", "cancelWazeMod tapped btnStopNav done");
                } catch (Throwable ex) {
                    android.util.Log.w("VauPlayNavDataStore", "cancelWazeMod err: " + ex.getMessage());
                }
            }
        }, "vau-cancel-waze");
        t.setDaemon(true);
        t.start();
    }

    public static void cancelNavigation(final Context ctx) {
        final boolean wasWmNavigating = sWmNavigating;
        final String cachedPkg = sNotifPkg;
        final String curMain = getCurrentMainPkg();

        if (!sNotifPkg.isEmpty() || !sNotifTitle.isEmpty() || !sNotifText.isEmpty()) {
            sCancelledFingerprint = sNotifPkg + "|" + sNotifTitle + "|" + sNotifText + "|" + sNotifSubText;
            sCancelledPkg = sNotifPkg;
        } else if (wasWmNavigating) {
            sCancelledFingerprint = "wazemod|" + sWmNextStreet + "|" + sWmEtaClock + "|" + (sWmRemM / 100);
            sCancelledPkg = "com.chisadin.linhtinh";
        } else {
            sCancelledFingerprint = "";
            sCancelledPkg = curMain != null ? curMain : "";
        }
        sCancelledAt = System.currentTimeMillis();

        // 1) Fire cached route-cancel PendingIntent with BG activity start allowed on API 34+
        boolean sentRouteExit = false;
        PendingIntent pi = sCancelAction;
        if (pi != null) {
            boolean ok = sendPendingIntentBgAllowed(ctx, pi);
            android.util.Log.i("VauPlayNavDataStore", "cancelNav cachedPI pkg=" + cachedPkg + " ok=" + ok);
            if (ok) sentRouteExit = true;
        }

        // 2) Scan ALL active notifications across Google Maps / microG Maps / Vietmap / Waze
        //    STRICTLY fire route-only cancel actions — NEVER fire CLOSE_WAZE_CHANNEL / "Tắt"!
        String activeRoutePkg = cachedPkg;
        try {
            Class<?> cnl = Class.forName("net.prototux.aare.notify.CarNotificationListener");
            StatusBarNotification[] live = (StatusBarNotification[]) cnl.getMethod("getLiveNotifications").invoke(null);
            if (live != null) {
                for (StatusBarNotification sbn : live) {
                    if (sbn == null || sbn.getNotification() == null) continue;
                    String pkg = sbn.getPackageName();
                    if (!isKnownNavPackage(pkg)) continue;
                    Notification n = sbn.getNotification();
                    if (isBackgroundServiceNotification(n, "", "", "")) continue;
                    if (n.actions == null) continue;
                    for (Notification.Action act : n.actions) {
                        if (isRouteExitAction(n, act)) {
                            boolean ok = sendPendingIntentBgAllowed(ctx, act.actionIntent);
                            android.util.Log.i("VauPlayNavDataStore",
                                    "cancelNav livePI pkg=" + pkg + " title=" + act.title + " ok=" + ok);
                            if (ok) {
                                sentRouteExit = true;
                                activeRoutePkg = pkg;
                            }
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        }

        // 3) Waze Mod has NO notification route-cancel action (only CLOSE_WAZE "Tắt" which kills the app).
        //    Cancel Waze Mod's route via VirtualDisplay ETA bar -> btnStopNav ("Huỷ") when Waze Mod is the active nav app!
        if ((isWazePkg(curMain) && (wasWmNavigating || !sentRouteExit)) || (wasWmNavigating && !sentRouteExit)) {
            cancelWazeModRouteViaAdb(ctx);
        }

        // 4) Safeguard: if canceling a route inside Waze Mod / Maps ever closes its Activity,
        //    verify after 500ms via AdbBridge and relaunch back cleanly (ZERO black screen!).
        final String restorePkg = (curMain != null && !curMain.isEmpty() && !VauPlayVip3State.isYoutubePkg(curMain))
                ? curMain
                : ((activeRoutePkg != null && !activeRoutePkg.isEmpty()) ? activeRoutePkg : "com.chisadin.linhtinh");
        if (ctx != null && !VauPlayVip3State.isYoutubePkg(restorePkg)) {
            VauPlayBackController.ensureAppVisibleAfterDelay(ctx, restorePkg, 500L);
        }

        clearCachedNotification();
        sWmNavigating = false;
        sWmTurn = 0;
        sWmTurnDistM = -1;
        sWmExitNum = 0;
        sWmNextStreet = "";
        sWmEtaClock = "";
        sWmEtaMin = -1;
        sWmRemM = -1;
        sWmUpdatedAt = 0L;
        sManualQuery = "";
        sManualQueryAt = 0L;
        if (ctx != null) {
            Toast.makeText(ctx, "Đã hủy dẫn đường", Toast.LENGTH_SHORT).show();
        }
        notifyListeners();
    }

    public static NavSnapshot extract(Context ctx, CarUiState state) {
        ensurePrefs(ctx);
        NavSnapshot out = new NavSnapshot();
        out.voiceMuted = sVoiceMuted;
        out.navAppLabel = VauPlayDualNavSwipeView.resolveNavOnlyLabel(state);
        if ((System.currentTimeMillis() - sManualQueryAt) < 120000L && !sManualQuery.isEmpty()) {
            out.activeQuery = sManualQuery;
        }

        // Check cancellation suppression window (scoped to the cancelled app so switching apps works instantly!)
        String curMainPkg = getCurrentMainPkg();
        long cancelAge = System.currentTimeMillis() - sCancelledAt;
        boolean justCancelled = cancelAge < 4500L
                && (sCancelledPkg.isEmpty() || curMainPkg == null || curMainPkg.isEmpty() || curMainPkg.equals(sCancelledPkg));

        // Actively scan live notifications if we don't have a fresh route notification yet
        if (!justCancelled && (System.currentTimeMillis() - sNotifPostedAt) > 2500L) {
            maybeScanLiveNotifications();
        }

        // 1) Try Android Auto CarApp Trip first
        if (state != null) {
            try {
                Object trip = state.getClass().getMethod("getTrip").invoke(state);
                if (trip != null && !justCancelled) {
                    fillFromTrip(trip, state, out);
                }
            } catch (Throwable ignored) {
            }
        }

        // 2) Overlay / fallback with PhoneGuidance
        if (!out.active && state != null && !justCancelled) {
            try {
                Object pg = state.getClass().getMethod("getPhoneGuidance").invoke(state);
                if (pg != null) {
                    fillFromPhoneGuidance(pg, state, out);
                }
            } catch (Throwable ignored) {
            }
        }

        // 2b) Fallback / Live Waze Mod Binder telemetry (yields to foreground Maps/microG Maps if it has a live nav notification!)
        boolean fromWazeMod = false;
        boolean curIsOtherMapsWithLiveNotif = curMainPkg != null && !curMainPkg.isEmpty()
                && !isWazePkg(curMainPkg)
                && curMainPkg.equals(sNotifPkg)
                && (System.currentTimeMillis() - sNotifPostedAt) < 120000L
                && (!sNotifSubText.isEmpty() || !sNotifText.isEmpty() || !sNotifTitle.isEmpty());
        if (!out.active && !justCancelled && !curIsOtherMapsWithLiveNotif && sWmNavigating && (System.currentTimeMillis() - sWmUpdatedAt) < 45000L) {
            fillFromWazeMod(out);
            fromWazeMod = out.active;
        }

        // 3) Supplement ETA/minutes/km from cached live StatusBarNotification if still missing
        if (!justCancelled && (System.currentTimeMillis() - sNotifPostedAt) < 300000L
                && (!sNotifSubText.isEmpty() || !sNotifText.isEmpty() || !sNotifTitle.isEmpty())) {
            // Parse sNotifSubText FIRST so total remaining km (e.g. "45 km") is never overwritten by turn distance ("1,2 km" in title)!
            if (!sNotifSubText.isEmpty()) {
                parseMetricsFromBlob(sNotifSubText, out);
            }
            String blob = joinNonEmpty(" · ", sNotifSubText, sNotifText, sNotifTitle);
            parseMetricsFromBlob(blob, out);
            if (!out.active && (!sNotifTitle.isEmpty() || !sNotifText.isEmpty())) {
                String lowBlob = blob.toLowerCase(Locale.ROOT);
                boolean hasTurnVerb = lowBlob.contains("rẽ") || lowBlob.contains("re ")
                        || lowBlob.contains("đi thẳng") || lowBlob.contains("quay đầu")
                        || lowBlob.contains("vòng xuyến") || lowBlob.contains("giữ bên")
                        || lowBlob.contains("vào đường") || lowBlob.contains("hướng về")
                        || lowBlob.contains("turn ") || lowBlob.contains("head ")
                        || lowBlob.contains("keep ") || lowBlob.contains("exit ");
                if (sNotifIsNavCategory || hasTurnVerb
                        || PAT_DIST.matcher(blob).find() || PAT_MIN.matcher(blob).find() || PAT_CLOCK.matcher(blob).find()) {
                    out.active = true;
                    if (out.distVal.isEmpty()) {
                        extractPrimaryDistance(joinNonEmpty(" ", sNotifTitle, sNotifText), out);
                    }
                    if ("Chưa dẫn đường".equals(out.street) || out.street.isEmpty()) {
                        out.street = cleanStreetText(!sNotifText.isEmpty() ? sNotifText : sNotifTitle);
                    }
                    if (sNotifPkg.contains("waze") || sNotifPkg.contains("chisadin")) {
                        out.navAppLabel = "Waze";
                    } else if (sNotifPkg.contains("microg")) {
                        out.navAppLabel = "microG Maps";
                    } else if (sNotifPkg.contains("apps.maps")) {
                        out.navAppLabel = "Google Maps";
                    }
                }
            }
        }

        // 4) If user just searched via Search Pill or Robot AI and Maps is starting route, show immediate connecting status
        if (!out.active && !out.activeQuery.isEmpty() && (System.currentTimeMillis() - sManualQueryAt) < 60000L) {
            out.active = true;
            out.distVal = "...";
            out.distUnit = "";
            out.street = "Đang tìm lộ trình tới " + out.activeQuery;
        }

        if (state != null && out.active && !fromWazeMod) {
            Bitmap[] bmpOut = new Bitmap[1];
            out.dir = VauPlayNavArrowView.resolveDirection(state, bmpOut);
            out.arrowBmp = bmpOut[0];
            if (out.dir == VauPlayNavArrowView.DIR_STRAIGHT && !"Chưa dẫn đường".equals(out.street)) {
                int p = VauPlayNavArrowView.parseDirectionFromText(normalizeSimple(out.street));
                if (p != -1) out.dir = p;
            }
        }

        if (!out.active) {
            out.street = "Chạm để tìm điểm đến";
            out.minutesVal = "--";
            out.kmVal = "--";
            out.etaClock = "--:--";
        }
        return out;
    }

    private static void fillFromWazeMod(NavSnapshot out) {
        if (!sWmNavigating) return;
        out.active = true;
        out.navAppLabel = "Waze";

        if (sWmTurnDistM >= 1000) {
            out.distVal = formatDecimal(sWmTurnDistM / 1000.0);
            out.distUnit = "km";
        } else if (sWmTurnDistM >= 0) {
            out.distVal = String.valueOf(sWmTurnDistM);
            out.distUnit = "m";
        } else {
            out.distVal = "";
            out.distUnit = "";
        }

        String st = !sWmNextStreet.isEmpty() ? sWmNextStreet : sWmCurStreet;
        if (sWmExitNum > 0) {
            String prefix = "Lối ra " + sWmExitNum;
            out.street = st.isEmpty() ? prefix : (prefix + " · " + st);
        } else if (!st.isEmpty()) {
            out.street = st;
        } else {
            out.street = "Đang dẫn đường";
        }

        if (sWmEtaMin >= 0) {
            out.minutesVal = String.valueOf(Math.max(1, sWmEtaMin));
        }
        if (sWmRemM >= 0) {
            out.kmVal = formatDecimal(sWmRemM / 1000.0);
            out.kmLabel = "km còn lại";
        }
        if (!sWmEtaClock.isEmpty()) {
            out.etaClock = sWmEtaClock;
        }
        out.dir = mapWazeModTurn(sWmTurn, sWmExitNum, st);
    }

    private static int mapWazeModTurn(int turn, int exitNum, String streetHint) {
        if (exitNum > 0 || turn == 12 || turn == 19 || turn == 20) {
            return VauPlayNavArrowView.DIR_ROUNDABOUT;
        }
        switch (turn) {
            case 2:
            case 6:
                return VauPlayNavArrowView.DIR_LEFT;
            case 3:
            case 7:
                return VauPlayNavArrowView.DIR_RIGHT;
            case 4:
            case 10:
            case 13:
            case 15:
                return VauPlayNavArrowView.DIR_SLIGHT_LEFT;
            case 5:
            case 11:
            case 14:
            case 16:
                return VauPlayNavArrowView.DIR_SLIGHT_RIGHT;
            case 8:
                return VauPlayNavArrowView.DIR_UTURN;
            case 1:
            case 17:
                return VauPlayNavArrowView.DIR_STRAIGHT;
            default:
                if (streetHint != null && !streetHint.isEmpty()) {
                    int parsed = VauPlayNavArrowView.parseDirectionFromText(normalizeSimple(streetHint));
                    if (parsed != -1) return parsed;
                }
                return VauPlayNavArrowView.DIR_STRAIGHT;
        }
    }

    private static void fillFromTrip(Object trip, CarUiState state, NavSnapshot out) {
        try {
            Object stepsObj = trip.getClass().getMethod("getSteps").invoke(trip);
            Object step0 = (stepsObj instanceof List && !((List<?>) stepsObj).isEmpty()) ? ((List<?>) stepsObj).get(0) : null;

            Object stepEsts = trip.getClass().getMethod("getStepTravelEstimates").invoke(trip);
            Object est0 = (stepEsts instanceof List && !((List<?>) stepEsts).isEmpty()) ? ((List<?>) stepEsts).get(0) : null;

            Object destEsts = trip.getClass().getMethod("getDestinationTravelEstimates").invoke(trip);
            Object destEst = (destEsts instanceof List && !((List<?>) destEsts).isEmpty()) ? ((List<?>) destEsts).get(0) : null;

            if (step0 == null && destEst == null) return;
            out.active = true;

            // Step remaining distance
            if (est0 != null) {
                Object remDist = est0.getClass().getMethod("getRemainingDistance").invoke(est0);
                fillDistanceObj(remDist, out);
            }

            // Road / Cue
            String roadStr = "";
            if (step0 != null) {
                Object road = step0.getClass().getMethod("getRoad").invoke(step0);
                if (road != null) roadStr = road.toString().trim();
                if (roadStr.isEmpty()) {
                    Object cue = step0.getClass().getMethod("getCue").invoke(step0);
                    if (cue != null) roadStr = cue.toString().trim();
                }
            }
            if (roadStr.isEmpty()) {
                Object curRoad = trip.getClass().getMethod("getCurrentRoad").invoke(trip);
                if (curRoad != null) roadStr = curRoad.toString().trim();
            }
            if (!roadStr.isEmpty()) out.street = roadStr;

            // Destination ETA, Minutes, Remaining KM
            if (destEst != null) {
                Object remTimeSecObj = destEst.getClass().getMethod("getRemainingTimeSeconds").invoke(destEst);
                if (remTimeSecObj instanceof Number) {
                    long sec = ((Number) remTimeSecObj).longValue();
                    if (sec >= 0) {
                        long mins = Math.max(1L, Math.round(sec / 60.0));
                        out.minutesVal = String.valueOf(mins);
                    }
                }
                Object totalDist = destEst.getClass().getMethod("getRemainingDistance").invoke(destEst);
                fillDestDistanceObj(totalDist, out);

                Object arrival = destEst.getClass().getMethod("getArrivalTimeAtDestination").invoke(destEst);
                if (arrival != null) {
                    Object msObj = arrival.getClass().getMethod("getTimeSinceEpochMillis").invoke(arrival);
                    if (msObj instanceof Number) {
                        long ms = ((Number) msObj).longValue();
                        if (ms > 0) {
                            out.etaClock = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date(ms));
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static void fillFromPhoneGuidance(Object pg, CarUiState state, NavSnapshot out) {
        try {
            String primary = safeCallStr(pg, "getPrimary");
            String secondary = safeCallStr(pg, "getSecondary");
            String detail = safeCallStr(pg, "getDetail");
            String instruction = safeCallStr(pg, "getInstruction");
            if (primary.isEmpty() && secondary.isEmpty() && detail.isEmpty()) return;

            out.active = true;
            // Distance from PG.getDistance()
            try {
                Object distObj = pg.getClass().getMethod("getDistance").invoke(pg);
                if (distObj != null) {
                    double dVal = ((Number) distObj.getClass().getMethod("getValue").invoke(distObj)).doubleValue();
                    Object unitObj = distObj.getClass().getMethod("getUnit").invoke(distObj);
                    String unitName = unitObj != null ? unitObj.toString() : "METERS";
                    formatDistanceValue(dVal, unitName, out);
                }
            } catch (Throwable ignored) {
            }
            if (out.distVal.isEmpty()) {
                extractPrimaryDistance(primary + " " + secondary, out);
            }

            String bestStreet = !instruction.isEmpty() ? instruction
                    : (!secondary.isEmpty() && !PAT_MIN.matcher(secondary).find() ? secondary : primary);
            bestStreet = cleanStreetText(bestStreet);
            if (!bestStreet.isEmpty()) out.street = bestStreet;

            // Parse minutes, total km, ETA from detail + secondary + primary
            parseMetricsFromBlob(joinNonEmpty(" · ", detail, secondary, primary), out);
        } catch (Throwable ignored) {
        }
    }

    private static void fillDistanceObj(Object dist, NavSnapshot out) {
        if (dist == null) return;
        try {
            double v = ((Number) dist.getClass().getMethod("getDisplayDistance").invoke(dist)).doubleValue();
            int u = ((Number) dist.getClass().getMethod("getDisplayUnit").invoke(dist)).intValue();
            // Distance.UNIT_METERS=1, UNIT_KILOMETERS=2/3, UNIT_MILES=4, UNIT_FEET=6, UNIT_YARDS=7
            if (u == 2 || u == 3) {
                out.distVal = formatDecimal(v);
                out.distUnit = "km";
            } else if (u == 4 || u == 5) {
                out.distVal = formatDecimal(v);
                out.distUnit = "mi";
            } else {
                out.distVal = String.valueOf(Math.round(v));
                out.distUnit = "m";
            }
        } catch (Throwable ignored) {
        }
    }

    private static void fillDestDistanceObj(Object dist, NavSnapshot out) {
        if (dist == null) return;
        try {
            double v = ((Number) dist.getClass().getMethod("getDisplayDistance").invoke(dist)).doubleValue();
            int u = ((Number) dist.getClass().getMethod("getDisplayUnit").invoke(dist)).intValue();
            if (u == 1) {
                out.kmVal = formatDecimal(v / 1000.0);
                out.kmLabel = "km còn lại";
            } else {
                out.kmVal = formatDecimal(v);
                out.kmLabel = "km còn lại";
            }
        } catch (Throwable ignored) {
        }
    }

    private static void formatDistanceValue(double val, String unitName, NavSnapshot out) {
        if ("KILOMETERS".equals(unitName)) {
            out.distVal = formatDecimal(val);
            out.distUnit = "km";
        } else if ("MILES".equals(unitName)) {
            out.distVal = formatDecimal(val);
            out.distUnit = "mi";
        } else {
            out.distVal = String.valueOf(Math.round(val));
            out.distUnit = "m";
        }
    }

    private static void extractPrimaryDistance(String txt, NavSnapshot out) {
        if (txt == null) return;
        Matcher m = PAT_DIST.matcher(txt);
        if (m.find()) {
            out.distVal = m.group(1);
            out.distUnit = m.group(2).toLowerCase(Locale.ROOT);
        }
    }

    private static void parseMetricsFromBlob(String blob, NavSnapshot out) {
        if (blob == null || blob.isEmpty()) return;

        // 1) Duration (e.g. "1 giờ 15 phút" or "44 phút" or "19 min")
        if ("--".equals(out.minutesVal)) {
            Matcher mHm = PAT_HM.matcher(blob);
            if (mHm.find()) {
                int h = safeInt(mHm.group(1), 0);
                int mins = safeInt(mHm.group(2), 0);
                int total = h * 60 + mins;
                if (total > 0) out.minutesVal = String.valueOf(total);
            } else {
                Matcher mMin = PAT_MIN.matcher(blob);
                if (mMin.find()) {
                    out.minutesVal = mMin.group(1);
                }
            }
        }

        // 2) ETA Clock (e.g. "17:53" or "5:36 PM")
        if ("--:--".equals(out.etaClock)) {
            Matcher mClk = PAT_CLOCK.matcher(blob);
            while (mClk.find()) {
                String t = mClk.group(1);
                if (mClk.group(2) != null) {
                    // Convert 12h AM/PM if present
                    t = convertTo24h(t, mClk.group(2));
                }
                out.etaClock = t;
            }
        }

        // 3) Remaining total km (usually the "km" token in detail string)
        if ("--".equals(out.kmVal)) {
            Matcher mDist = PAT_DIST.matcher(blob);
            String fallbackKm = null;
            while (mDist.find()) {
                String num = mDist.group(1);
                String unit = mDist.group(2).toLowerCase(Locale.ROOT);
                if ("km".equals(unit)) {
                    fallbackKm = num.replace('.', ',');
                }
            }
            if (fallbackKm != null) {
                out.kmVal = fallbackKm;
            }
        }
    }

    /** Called by VauPlayLuxAiOrb when navigation is started via Robot AI voice command. */
    public static void onVoiceNavStarted(Context ctx, String rawQuery, String navPkg) {
        if (rawQuery == null) return;
        String query = rawQuery.trim();
        if (query.isEmpty()) return;
        sCancelledAt = 0L;
        sCancelledFingerprint = "";
        sManualQuery = query;
        sManualQueryAt = System.currentTimeMillis();
        if (navPkg != null && !navPkg.isEmpty()) {
            sNotifPkg = navPkg;
        }
        if (ctx != null) saveHistory(ctx, query);
        notifyListeners();
    }

    /**
     * Searches & starts navigation directly inside the Map VirtualDisplay slot (and AA Runtime if connected).
     */
    public static void navigateToQuery(final Context ctx, final String rawQuery) {
        if (ctx == null || rawQuery == null) return;
        final String query = rawQuery.trim();
        if (query.isEmpty()) return;

        sCancelledAt = 0L;
        sCancelledFingerprint = "";
        sManualQuery = query;
        sManualQueryAt = System.currentTimeMillis();
        saveHistory(ctx, query);

        // If YouTube was in fullscreen on MAP_HUD, switch back to Map so user sees navigation immediately!
        switchBackToMapIfNeeded(ctx);

        // Launch navigation intent on Map VirtualDisplay slot!
        String navPkg = VauPlayDualNavSwipeView.resolveNavOnlyPkg(getCurrentMainPkg());
        final int targetSlot = VauPlayDualNavSwipeView.slotForPackage(navPkg);

        boolean launchedDisplay = false;
        try {
            Object launcher = VauPlayBackController.getLastLauncher();
            if (launcher != null) {
                Intent built = buildNavIntent(ctx, navPkg, query);
                String uriStr = built.getDataString();
                if (uriStr != null) {
                    Object res = launcher.getClass()
                            .getMethod("startView", int.class, String.class, String.class)
                            .invoke(launcher, targetSlot, uriStr, navPkg);
                    if (res instanceof Boolean && (Boolean) res) {
                        launchedDisplay = true;
                    }
                }
            }
            if (!launchedDisplay) {
                int displayId = VauPlayBackController.getSlotDisplayId(targetSlot);
                if (displayId > 0) {
                    launchedDisplay = launchNavIntentOnDisplay(ctx, navPkg, query, displayId);
                }
            }
        } catch (Throwable ignored) {
        }

        if (!launchedDisplay) {
            // Try CarRuntime.navigateTo (connects AA nav or Android Intent) without breaking MAP_HUD screen
            try {
                Intent navIntent = buildNavIntent(ctx, navPkg, query);
                navIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(navIntent);
            } catch (Throwable ignored) {
                try {
                    Object rt = VauPlayVip3State.getCarRuntime();
                    if (rt != null) {
                        rt.getClass().getMethod("navigateTo", String.class).invoke(rt, query);
                    }
                } catch (Throwable ignored2) {
                }
            }
        }
        notifyListeners();
    }

    private static int findDisplayIdForSlot(String pkg, int slot) {
        return VauPlayBackController.getSlotDisplayId(slot);
    }

    private static boolean launchNavIntentOnDisplay(Context ctx, String navPkg, String query, int displayId) {
        try {
            if (Build.VERSION.SDK_INT < 26) return false;
            DisplayManager dm = (DisplayManager) ctx.getSystemService(Context.DISPLAY_SERVICE);
            Display disp = dm != null ? dm.getDisplay(displayId) : null;
            if (disp == null) return false;

            Intent i = buildNavIntent(ctx, navPkg, query);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            ActivityOptions ao = ActivityOptions.makeBasic();
            ao.setLaunchDisplayId(displayId);
            ctx.startActivity(i, ao.toBundle());
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static Intent buildNavIntent(Context ctx, String navPkg, String query) {
        String encoded = Uri.encode(query);
        if (navPkg != null && (navPkg.contains("waze") || navPkg.contains("chisadin"))) {
            Intent wi = new Intent(Intent.ACTION_VIEW, Uri.parse("waze://?q=" + encoded + "&navigate=yes"));
            wi.setPackage(navPkg);
            if (wi.resolveActivity(ctx.getPackageManager()) != null) return wi;
        }
        if ("com.google.android.apps.maps".equals(navPkg) || "org.ungoogled.android.apps.maps.microg1".equals(navPkg)) {
            Intent gi = new Intent(Intent.ACTION_VIEW, Uri.parse("google.navigation:q=" + encoded));
            gi.setPackage(navPkg);
            if (gi.resolveActivity(ctx.getPackageManager()) != null) return gi;
        }
        Intent geo = new Intent(Intent.ACTION_VIEW, Uri.parse("geo:0,0?q=" + encoded));
        if (navPkg != null && !navPkg.isEmpty()) geo.setPackage(navPkg);
        return geo;
    }

    private static void switchBackToMapIfNeeded(Context ctx) {
        try {
            VauPlayVip3State.closeMapHudYoutube();
            String main = getCurrentMainPkg();
            if (VauPlayVip3State.isYoutubePkg(main)) {
                String navPkg = VauPlayDualNavSwipeView.resolveNavOnlyPkg(null);
                Object rt = VauPlayVip3State.getCarRuntime();
                if (rt != null) {
                    Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                    if (actions != null) {
                        actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, navPkg);
                    }
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static String getCurrentMainPkg() {
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt != null) {
                Object ui = rt.getClass().getMethod("getUi").invoke(rt);
                if (ui instanceof CarUiState) return ((CarUiState) ui).getDashboardNavPkg();
            }
        } catch (Throwable ignored) {
        }
        return "";
    }

    public static List<String> getSearchHistory(Context ctx) {
        List<String> list = new ArrayList<>();
        if (ctx == null) return list;
        try {
            SharedPreferences sp = ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String raw = sp.getString(KEY_HISTORY, "");
            if (raw != null && !raw.isEmpty()) {
                for (String p : raw.split("\n")) {
                    String t = p.trim();
                    if (!t.isEmpty()) list.add(t);
                }
            }
        } catch (Throwable ignored) {
        }
        return list;
    }

    private static void saveHistory(Context ctx, String query) {
        if (ctx == null || query.isEmpty()) return;
        try {
            List<String> cur = getSearchHistory(ctx);
            cur.remove(query);
            cur.add(0, query);
            while (cur.size() > MAX_HISTORY) cur.remove(cur.size() - 1);
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < cur.size(); i++) {
                if (i > 0) sb.append('\n');
                sb.append(cur.get(i));
            }
            ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                    .edit().putString(KEY_HISTORY, sb.toString()).apply();
        } catch (Throwable ignored) {
        }
    }

    private static boolean isKnownNavPackage(String pkg) {
        if (pkg == null) return false;
        String low = pkg.toLowerCase(Locale.ROOT);
        return low.equals("com.google.android.apps.maps")
                || low.equals("org.ungoogled.android.apps.maps.microg1")
                || low.contains("apps.maps")
                || low.equals("com.waze")
                || low.equals("com.chisadin.linhtinh")
                || low.equals("com.chisadin.wazemod")
                || low.startsWith("vn.vietmap")
                || low.startsWith("com.vietmap")
                || low.equals("com.here.app.maps");
    }

    private static String cleanStreetText(String s) {
        if (s == null) return "";
        String t = PAT_DIST.matcher(s).replaceAll("").replaceAll("\\s+", " ").trim();
        t = t.replaceAll("^[·\\-,\\s]+|[·\\-,\\s]+$", "");
        return t.isEmpty() ? s.trim() : t;
    }

    private static String safeCallStr(Object o, String m) {
        try {
            Object v = o.getClass().getMethod(m).invoke(o);
            return v != null ? v.toString().trim() : "";
        } catch (Throwable ignored) {
            return "";
        }
    }

    private static String charSeqStr(CharSequence cs) {
        return cs != null ? cs.toString().trim() : "";
    }

    private static String joinNonEmpty(String sep, String... parts) {
        StringBuilder sb = new StringBuilder();
        for (String p : parts) {
            if (p != null && !p.isEmpty()) {
                if (sb.length() > 0) sb.append(sep);
                sb.append(p);
            }
        }
        return sb.toString();
    }

    private static String formatDecimal(double v) {
        if (v >= 100.0) return String.valueOf(Math.round(v));
        String s = String.format(Locale.US, "%.1f", v);
        if (s.endsWith(".0")) s = s.substring(0, s.length() - 2);
        return s.replace('.', ',');
    }

    private static int safeInt(String s, int fallback) {
        if (s == null || s.isEmpty()) return fallback;
        try { return Integer.parseInt(s); } catch (Throwable ignored) { return fallback; }
    }

    private static String convertTo24h(String hm, String ampm) {
        try {
            String[] ps = hm.split(":");
            int h = Integer.parseInt(ps[0]);
            String ap = ampm.toUpperCase(Locale.ROOT);
            if ("PM".equals(ap) && h < 12) h += 12;
            if ("AM".equals(ap) && h == 12) h = 0;
            return String.format(Locale.US, "%02d:%s", h, ps[1]);
        } catch (Throwable ignored) {
            return hm;
        }
    }

    private static String normalizeSimple(String s) {
        if (s == null) return "";
        String nfd = java.text.Normalizer.normalize(s.toLowerCase(Locale.ROOT), java.text.Normalizer.Form.NFD);
        return nfd.replaceAll("\\p{InCombiningDiacriticalMarks}+", "").replace('\u0111', 'd');
    }
}
