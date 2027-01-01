package net.prototux.aare.vauplay;

import android.Manifest;
import android.app.Activity;
import android.app.ActivityOptions;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Point;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.display.DisplayManager;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.Display;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.animation.AlphaAnimation;
import android.view.animation.Animation;
import android.view.animation.ScaleAnimation;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.lang.ref.WeakReference;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * LuxCar Floating AI Assistant Orb + Full Vietnamese Voice Engine + Speed-Alert Banner (v1.4.4).
 *
 * Key behaviors:
 * - Split-screen voice command ("chia đôi màn hình" / "chia màn hình") -> CarRuntime.getActions().openSplitKeepLayout().
 * - Navigation priority: Google Maps FIRST -> fallback Waze / Waze Mod (com.chisadin.linhtinh / wazemod / waze).
 * - Music search priority: YouTube / YouTube Morphe (com.google.android.youtube, app.morphe.android.youtube, revanced, rvx).
 * - Zero-delay endpointing (500/350/250ms) + immediate execution in onPartialResults & onResults.
 * - Top status pill sits cleanly BELOW the clock (topMargin = 62dp).
 * - Hosts LuxCar speed-limit / camera / overspeed warning pill pushed by VauPlayWazeSpeedBridge.
 */
public final class VauPlayLuxAiOrb {
    private static final String TAG = "LuxAiOrb";
    private static final String PREFS = "vauplay_lux_ai";
    private static final String KEY_DOCK_RIGHT = "orb_dock_right";
    private static final String KEY_Y_FRAC = "orb_y_frac";
    private static final String KEY_GEMINI_KEY = "gemini_api_key";
    private static final String KEY_NOTES = "quick_note";
    private static final String KEY_ORB_ENABLED = "orb_enabled";
    private static final String KEY_TTS_ENABLED = "tts_enabled";

    private static final int REQ_RECORD_AUDIO = 0x5742;
    private static final Pattern VOL_PCT_PATTERN = Pattern.compile("(\\d{1,3})\\s*(?:%|phan tram)?");
    private static final Pattern CALC_PATTERN = Pattern.compile("(\\d+(?:[.,]\\d+)?)\\s*(cong|\\+|tru|-|nhan|x|\\*|chia|/)\\s*(\\d+(?:[.,]\\d+)?)");

    private static final String PKG_GMAPS = "com.google.android.apps.maps";
    private static final String[] WAZE_PKGS = {
            "com.chisadin.linhtinh",
            "com.chisadin.wazemod",
            "com.waze"
    };
    private static final String[] YT_PKGS = {
            "com.google.android.youtube",
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube"
    };
    private static final String[] YT_MUSIC_PKGS = {
            "com.google.android.apps.youtube.music",
            "app.morphe.android.apps.youtube.music",
            "app.revanced.android.apps.youtube.music"
    };

    private static volatile Handler sMain = null;
    private static volatile WeakReference<Activity> sActivityRef = null;
    private static volatile FrameLayout sRootOverlay = null;
    private static volatile FrameLayout sOrbWrap = null;
    private static volatile RobotOrbView sOrbGlyph = null;
    private static volatile LinearLayout sStatusPillBox = null;
    private static volatile TextView sStatusPill = null;
    private static volatile TextView sAlertPill = null;
    private static volatile TextToSpeech sTts = null;
    private static volatile boolean sTtsReady = false;
    private static volatile SpeechRecognizer sRecognizer = null;
    private static volatile boolean sListening = false;
    private static volatile boolean sHandledThisSession = false;
    private static volatile String sLastPartial = "";
    private static volatile boolean sDockedRight = true;
    private static volatile float sYFrac = 0.74f;

    private static final Runnable HIDE_PILL_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            hideStatusPill();
        }
    };

    private static final Runnable HIDE_ALERT_RUNNABLE = new Runnable() {
        @Override
        public void run() {
            hideAlertPill();
        }
    };

    private VauPlayLuxAiOrb() {
    }

    private static Handler main() {
        Handler h = sMain;
        if (h == null) {
            h = new Handler(Looper.getMainLooper());
            sMain = h;
        }
        return h;
    }

    public static void attach(final Activity activity) {
        if (activity == null) return;
        sActivityRef = new WeakReference<>(activity);
        main().post(new Runnable() {
            @Override
            public void run() {
                buildOverlay(activity);
            }
        });
    }

    public static void detach(Activity activity) {
        stopListening();
        WeakReference<Activity> ref = sActivityRef;
        if (ref != null && ref.get() == activity) {
            sActivityRef = null;
        }
        final FrameLayout overlay = sRootOverlay;
        sRootOverlay = null;
        sOrbWrap = null;
        sOrbGlyph = null;
        sStatusPillBox = null;
        sStatusPill = null;
        sAlertPill = null;
        TextToSpeech tts = sTts;
        sTts = null;
        sTtsReady = false;
        if (tts != null) {
            try {
                tts.stop();
                tts.shutdown();
            } catch (Throwable ignored) {
            }
        }
        if (overlay != null && overlay.getParent() instanceof ViewGroup) {
            try {
                ((ViewGroup) overlay.getParent()).removeView(overlay);
            } catch (Throwable ignored) {
            }
        }
    }

    public static boolean triggerVoiceFromCarVoice() {
        WeakReference<Activity> ref = sActivityRef;
        final Activity act = ref != null ? ref.get() : null;
        if (act == null || act.isFinishing()) return false;
        main().post(new Runnable() {
            @Override
            public void run() {
                toggleListening(act);
            }
        });
        return true;
    }

    /**
     * Called by VauPlayWazeSpeedBridge to display LuxCar overspeed / camera warnings.
     */
    public static void showSpeedAlert(final String text, final boolean danger, final long durationMs) {
        final TextView pill = sAlertPill;
        if (pill == null || text == null || text.isEmpty()) return;
        main().post(new Runnable() {
            @Override
            public void run() {
                WeakReference<Activity> ref = sActivityRef;
                Activity act = ref != null ? ref.get() : null;
                float d = act != null ? act.getResources().getDisplayMetrics().density : 2f;
                main().removeCallbacks(HIDE_ALERT_RUNNABLE);
                pill.setText(text);
                GradientDrawable bg = new GradientDrawable();
                bg.setColor(danger ? 0xE8B91C1C : 0xE8B45309);
                bg.setCornerRadius(dp(d, 99));
                bg.setStroke(Math.max(1, dp(d, 1.5f)), danger ? 0xFFFCA5A5 : 0xFFFDE68A);
                pill.setBackground(bg);
                if (pill.getVisibility() != View.VISIBLE) {
                    pill.setVisibility(View.VISIBLE);
                }
                if (durationMs > 0) {
                    main().postDelayed(HIDE_ALERT_RUNNABLE, durationMs);
                }
            }
        });
    }

    private static void hideAlertPill() {
        final TextView pill = sAlertPill;
        if (pill == null) return;
        main().post(new Runnable() {
            @Override
            public void run() {
                main().removeCallbacks(HIDE_ALERT_RUNNABLE);
                pill.setVisibility(View.GONE);
            }
        });
    }

    public static boolean isFloatingOrbEnabled(Context ctx) {
        if (ctx == null) return true;
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(KEY_ORB_ENABLED, true);
    }

    public static void setFloatingOrbEnabled(Context ctx, boolean enabled) {
        if (ctx == null) return;
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_ORB_ENABLED, enabled).apply();
        final FrameLayout orbWrap = sOrbWrap;
        if (orbWrap != null) {
            main().post(new Runnable() {
                @Override
                public void run() {
                    orbWrap.setVisibility(enabled ? View.VISIBLE : View.GONE);
                }
            });
        }
    }

    public static boolean isTtsEnabled(Context ctx) {
        if (ctx == null) return true;
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(KEY_TTS_ENABLED, true);
    }

    public static void setTtsEnabled(Context ctx, boolean enabled) {
        if (ctx == null) return;
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_TTS_ENABLED, enabled).apply();
    }

    private static volatile Object sFocusRequest = null;

    public static void speak(final Context ctx, final String text) {
        if (ctx == null || text == null || text.trim().isEmpty()) return;
        if (!isTtsEnabled(ctx)) return;
        String clean = text.replace("✓", "").replace("🎙", "").replace("⚠", "").replace("📷", "").replace("🚦", "").trim();
        if (clean.isEmpty()) return;
        final String toSpeak = clean;
        final Context appCtx = ctx.getApplicationContext();
        try {
            requestDuckFocus(appCtx);
            if (sTts != null && sTtsReady) {
                sTts.speak(toSpeak, TextToSpeech.QUEUE_FLUSH, null, "vau_tts");
                return;
            }
            if (sTts == null) {
                sTts = new TextToSpeech(appCtx, new TextToSpeech.OnInitListener() {
                    @Override
                    public void onInit(int status) {
                        if (status == TextToSpeech.SUCCESS && sTts != null) {
                            try {
                                sTts.setLanguage(new Locale("vi", "VN"));
                                sTts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                                    @Override
                                    public void onStart(String utteranceId) {
                                    }

                                    @Override
                                    public void onDone(String utteranceId) {
                                        abandonDuckFocus(appCtx);
                                    }

                                    @Override
                                    public void onError(String utteranceId) {
                                        abandonDuckFocus(appCtx);
                                    }
                                });
                                sTtsReady = true;
                                sTts.speak(toSpeak, TextToSpeech.QUEUE_FLUSH, null, "vau_tts");
                            } catch (Throwable ignored) {
                            }
                        }
                    }
                });
            }
        } catch (Throwable ignored) {
        }
    }

    private static void requestDuckFocus(Context ctx) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            if (Build.VERSION.SDK_INT >= 26) {
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build();
                AudioFocusRequest req = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                        .setAudioAttributes(attrs)
                        .setWillPauseWhenDucked(false)
                        .build();
                sFocusRequest = req;
                am.requestAudioFocus(req);
            } else {
                am.requestAudioFocus(null, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK);
            }
        } catch (Throwable ignored) {
        }
    }

    private static void abandonDuckFocus(Context ctx) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            if (Build.VERSION.SDK_INT >= 26 && sFocusRequest instanceof AudioFocusRequest) {
                am.abandonAudioFocusRequest((AudioFocusRequest) sFocusRequest);
            } else {
                am.abandonAudioFocus(null);
            }
        } catch (Throwable ignored) {
        }
    }

    public static void runSampleCommand(Activity act, String sampleCommand) {
        if (act == null || sampleCommand == null) return;
        executeCommandImmediately(act, sampleCommand);
    }

    private static void buildOverlay(final Activity activity) {
        if (activity == null || activity.isFinishing()) return;
        ViewGroup content = activity.findViewById(android.R.id.content);
        if (content == null) return;

        if (sRootOverlay != null && sRootOverlay.getParent() instanceof ViewGroup) {
            ((ViewGroup) sRootOverlay.getParent()).removeView(sRootOverlay);
        }

        SharedPreferences sp = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        sDockedRight = sp.getBoolean(KEY_DOCK_RIGHT, true);
        sYFrac = Math.max(0.15f, Math.min(0.75f, sp.getFloat(KEY_Y_FRAC, 0.74f)));
        boolean orbVisible = sp.getBoolean(KEY_ORB_ENABLED, true);

        final FrameLayout container = new FrameLayout(activity);
        container.setClipChildren(false);
        container.setClipToPadding(false);

        final float density = activity.getResources().getDisplayMetrics().density;
        final int orbSize = dp(density, 48);

        // 1) Top-Center AI Status Pill with glowing ✦ badge (positioned below clock at 62dp)
        final LinearLayout pillBox = new LinearLayout(activity);
        pillBox.setOrientation(LinearLayout.HORIZONTAL);
        pillBox.setGravity(Gravity.CENTER_VERTICAL);
        pillBox.setVisibility(View.GONE);
        pillBox.setPadding(dp(density, 12), dp(density, 7), dp(density, 15), dp(density, 7));
        GradientDrawable pillBg = new GradientDrawable();
        pillBg.setColor(0xF00B111E);
        pillBg.setCornerRadius(dp(density, 99));
        pillBg.setStroke(Math.max(1, dp(density, 1.4f)), 0xFF38BDF8);
        pillBox.setBackground(pillBg);
        pillBox.setElevation(dp(density, 14));
        pillBox.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                stopListening();
                hideStatusPill();
            }
        });

        RobotOrbView miniStar = new RobotOrbView(activity, true);
        LinearLayout.LayoutParams mlp = new LinearLayout.LayoutParams(dp(density, 28), dp(density, 28));
        mlp.rightMargin = dp(density, 8);
        pillBox.addView(miniStar, mlp);

        final TextView pill = new TextView(activity);
        pill.setTextColor(Color.WHITE);
        pill.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        pill.setTypeface(Typeface.DEFAULT_BOLD);
        pill.setGravity(Gravity.CENTER_VERTICAL);
        pill.setSingleLine(false);
        pill.setMaxLines(2);
        pill.setMaxWidth(Math.round(activity.getResources().getDisplayMetrics().widthPixels * 0.65f));
        pillBox.addView(pill, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        ));

        FrameLayout.LayoutParams pillLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        pillLp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        pillLp.topMargin = dp(density, 62);
        container.addView(pillBox, pillLp);

        // 2) Speed / Camera Warning Banner (right below AI pill)
        final TextView alertPill = new TextView(activity);
        alertPill.setVisibility(View.GONE);
        alertPill.setTextColor(Color.WHITE);
        alertPill.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        alertPill.setTypeface(Typeface.DEFAULT_BOLD);
        alertPill.setGravity(Gravity.CENTER);
        alertPill.setPadding(dp(density, 14), dp(density, 6), dp(density, 14), dp(density, 6));
        alertPill.setElevation(dp(density, 13));
        alertPill.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                hideAlertPill();
            }
        });
        FrameLayout.LayoutParams alertLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        alertLp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        alertLp.topMargin = dp(density, 108);
        container.addView(alertPill, alertLp);

        // 3) Draggable Floating Animated Blinking Robot AI Orb (enlarged 68dp in v1.5.6)
        final int robotOrbSize = dp(density, 68);
        final FrameLayout orbWrap = new FrameLayout(activity);
        orbWrap.setElevation(dp(density, 12));
        orbWrap.setBackground(null);
        orbWrap.setClipChildren(false);
        orbWrap.setContentDescription("Trợ lý Robot AI");
        orbWrap.setVisibility(orbVisible ? View.VISIBLE : View.GONE);

        final RobotOrbView orbGlyph = new RobotOrbView(activity, false);
        orbWrap.addView(orbGlyph, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        final FrameLayout.LayoutParams orbLp = new FrameLayout.LayoutParams(robotOrbSize, robotOrbSize);
        orbLp.gravity = Gravity.TOP | Gravity.START;
        container.addView(orbWrap, orbLp);

        positionOrb(activity, orbWrap, robotOrbSize, density);
        attachOrbTouch(activity, orbWrap, robotOrbSize, density);

        content.addView(container, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        sRootOverlay = container;
        sOrbWrap = orbWrap;
        sOrbGlyph = orbGlyph;
        sStatusPillBox = pillBox;
        sStatusPill = pill;
        sAlertPill = alertPill;
        log("AI robot orb v1.5.5 attached");
    }

    private static final class RobotOrbView extends View {
        private final boolean mMini;
        private final Paint mP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF mRect = new RectF();
        private boolean mListening = false;
        private float mBlink = 0f; // 0 = open eyes, 1 = closed eyes
        private float mPulse = 0f; // 0..1 gentle breathing halo
        private boolean mAttached = false;
        private final Handler mUi = new Handler(Looper.getMainLooper());
        private int mTick = 0;

        private final Runnable mAnimLoop = new Runnable() {
            @Override public void run() {
                if (!mAttached) return;
                mTick++;
                // Gentle pulse wave (faster when listening)
                double speed = mListening ? 0.28 : 0.09;
                mPulse = (float) (0.5 + 0.5 * Math.sin(mTick * speed));
                // Natural eye blink every ~2.8s (140ms closed)
                int cycle = mTick % 56;
                if (cycle == 48 || cycle == 49 || cycle == 50) {
                    mBlink = 1f;
                } else if (cycle == 47 || cycle == 51) {
                    mBlink = 0.5f;
                } else {
                    mBlink = 0f;
                }
                invalidate();
                mUi.postDelayed(this, 50L);
            }
        };

        RobotOrbView(Context ctx, boolean mini) {
            super(ctx);
            mMini = mini;
        }

        void setListening(boolean listening) {
            mListening = listening;
            invalidate();
        }

        @Override protected void onAttachedToWindow() {
            super.onAttachedToWindow();
            mAttached = true;
            mUi.removeCallbacks(mAnimLoop);
            mUi.post(mAnimLoop);
        }

        @Override protected void onDetachedFromWindow() {
            mAttached = false;
            mUi.removeCallbacks(mAnimLoop);
            super.onDetachedFromWindow();
        }

        @Override protected void onDraw(Canvas c) {
            super.onDraw(c);
            float w = getWidth();
            float h = getHeight();
            if (w <= 2 || h <= 2) return;
            float cx = w * 0.5f;
            float cy = h * 0.52f;
            float s = Math.min(w, h);

            // 1) Outer breathing glow halo
            int haloAlpha = Math.round((mListening ? 115 : 55) + mPulse * (mListening ? 90 : 75));
            mP.setStyle(Paint.Style.FILL);
            mP.setColor(Color.argb(haloAlpha, mListening ? 0 : 56, mListening ? 229 : 189, 248));
            float haloR = s * (0.43f + mPulse * 0.06f);
            c.drawCircle(cx, cy, haloR, mP);

            // 2) Antenna stalk + glowing tip
            float antTopY = cy - s * 0.39f;
            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeWidth(Math.max(1.5f, s * 0.042f));
            mP.setStrokeCap(Paint.Cap.ROUND);
            mP.setColor(0xFF93C5FD);
            c.drawLine(cx, cy - s * 0.23f, cx, antTopY + s * 0.04f, mP);
            mP.setStyle(Paint.Style.FILL);
            int tipAlpha = Math.round(160 + mPulse * 95);
            mP.setColor(Color.argb(tipAlpha, mListening ? 255 : 56, mListening ? 255 : 229, 255));
            c.drawCircle(cx, antTopY + s * 0.02f, s * (0.055f + (mListening ? mPulse * 0.018f : 0f)), mP);

            // 3) Blue headset ear cups
            float earW = s * 0.11f;
            float earH = s * 0.22f;
            float earY = cy - earH * 0.45f;
            mP.setColor(mListening ? 0xFF00E5FF : 0xFF38BDF8);
            mRect.set(cx - s * 0.36f, earY, cx - s * 0.36f + earW, earY + earH);
            c.drawRoundRect(mRect, earW * 0.6f, earW * 0.6f, mP);
            mRect.set(cx + s * 0.36f - earW, earY, cx + s * 0.36f, earY + earH);
            c.drawRoundRect(mRect, earW * 0.6f, earW * 0.6f, mP);

            // 4) White/silver rounded robot head
            float headW = s * 0.58f;
            float headH = s * 0.46f;
            mRect.set(cx - headW * 0.5f, cy - headH * 0.46f, cx + headW * 0.5f, cy + headH * 0.54f);
            mP.setColor(0xFFF1F5F9);
            c.drawRoundRect(mRect, headH * 0.42f, headH * 0.42f, mP);
            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeWidth(Math.max(1f, s * 0.026f));
            mP.setColor(mListening ? 0xFFFFFFFF : 0xFF7DD3FC);
            c.drawRoundRect(mRect, headH * 0.42f, headH * 0.42f, mP);

            // 5) Dark glass visor
            float vW = headW * 0.78f;
            float vH = headH * 0.58f;
            mRect.set(cx - vW * 0.5f, cy - vH * 0.40f, cx + vW * 0.5f, cy + vH * 0.60f);
            mP.setStyle(Paint.Style.FILL);
            mP.setColor(0xFF0B1120);
            c.drawRoundRect(mRect, vH * 0.44f, vH * 0.44f, mP);

            // 6) Glowing blinking cyan eyes
            float eyeDx = vW * 0.24f;
            float eyeY = cy + vH * 0.04f;
            float eyeOpenH = vH * 0.34f;
            float eyeCurH = Math.max(Math.max(1.5f, s * 0.03f), eyeOpenH * (1f - mBlink * 0.85f));
            float eyeW = vW * 0.17f;
            mP.setColor(mListening ? 0xFF67E8F9 : 0xFF38BDF8);
            mRect.set(cx - eyeDx - eyeW * 0.5f, eyeY - eyeCurH * 0.5f, cx - eyeDx + eyeW * 0.5f, eyeY + eyeCurH * 0.5f);
            c.drawRoundRect(mRect, eyeW * 0.5f, eyeW * 0.5f, mP);
            mRect.set(cx + eyeDx - eyeW * 0.5f, eyeY - eyeCurH * 0.5f, cx + eyeDx + eyeW * 0.5f, eyeY + eyeCurH * 0.5f);
            c.drawRoundRect(mRect, eyeW * 0.5f, eyeW * 0.5f, mP);

            // 7) Subtle smile arc when not blinking
            if (!mMini && mBlink < 0.8f) {
                mP.setStyle(Paint.Style.STROKE);
                mP.setStrokeWidth(Math.max(1.2f, s * 0.025f));
                mP.setColor(mListening ? 0xFFFFFFFF : 0xFF7DD3FC);
                mRect.set(cx - vW * 0.16f, cy + vH * 0.16f, cx + vW * 0.16f, cy + vH * 0.40f);
                c.drawArc(mRect, 18f, 144f, false, mP);
            }
        }
    }

    private static GradientDrawable makeOrbDrawable(float density, boolean listening) {
        int[] colors = listening
                ? new int[]{0xFF00E5FF, 0xFF7C3AED}
                : new int[]{0xEC0A84FF, 0xEC5B21B6};
        GradientDrawable gd = new GradientDrawable(GradientDrawable.Orientation.TL_BR, colors);
        gd.setShape(GradientDrawable.OVAL);
        gd.setStroke(Math.max(2, dp(density, listening ? 2.5f : 1.6f)),
                listening ? 0xFFFFFFFF : 0xCC7DD3FC);
        return gd;
    }

    private static void positionOrb(Activity activity, View orb, int orbSize, float density) {
        DisplayMetrics dm = activity.getResources().getDisplayMetrics();
        int edgePad = dp(density, 6);
        int maxH = Math.max(orbSize + edgePad * 2, dm.heightPixels);
        int y = Math.round(sYFrac * maxH) - orbSize / 2;
        y = Math.max(dp(density, 56), Math.min(maxH - orbSize - dp(density, 84), y));
        int x = sDockedRight ? (dm.widthPixels - orbSize - edgePad) : edgePad;
        orb.setX(x);
        orb.setY(y);
    }

    private static void attachOrbTouch(final Activity activity, final View orb, final int orbSize, final float density) {
        final float touchSlop = ViewConfiguration.get(activity).getScaledTouchSlop();
        orb.setOnTouchListener(new View.OnTouchListener() {
            float downRawX, downRawY, startX, startY;
            boolean dragging = false;

            @Override
            public boolean onTouch(View v, MotionEvent ev) {
                int action = ev.getActionMasked();
                if (action == MotionEvent.ACTION_DOWN) {
                    downRawX = ev.getRawX();
                    downRawY = ev.getRawY();
                    startX = v.getX();
                    startY = v.getY();
                    dragging = false;
                    return true;
                }
                if (action == MotionEvent.ACTION_MOVE) {
                    float dx = ev.getRawX() - downRawX;
                    float dy = ev.getRawY() - downRawY;
                    if (!dragging && (Math.abs(dx) > touchSlop || Math.abs(dy) > touchSlop)) {
                        dragging = true;
                    }
                    if (dragging) {
                        DisplayMetrics dm = activity.getResources().getDisplayMetrics();
                        float nx = Math.max(0, Math.min(dm.widthPixels - orbSize, startX + dx));
                        float ny = Math.max(dp(density, 44), Math.min(dm.heightPixels - orbSize - dp(density, 72), startY + dy));
                        v.setX(nx);
                        v.setY(ny);
                    }
                    return true;
                }
                if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                    if (dragging) {
                        DisplayMetrics dm = activity.getResources().getDisplayMetrics();
                        float center = v.getX() + orbSize / 2f;
                        sDockedRight = center >= dm.widthPixels / 2f;
                        sYFrac = Math.max(0.15f, Math.min(0.75f, (v.getY() + orbSize / 2f) / Math.max(1f, dm.heightPixels)));
                        int edgePad = dp(density, 6);
                        float targetX = sDockedRight ? (dm.widthPixels - orbSize - edgePad) : edgePad;
                        v.animate().x(targetX).setDuration(140).start();
                        activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                                .edit()
                                .putBoolean(KEY_DOCK_RIGHT, sDockedRight)
                                .putFloat(KEY_Y_FRAC, sYFrac)
                                .apply();
                    } else {
                        toggleListening(activity);
                    }
                    dragging = false;
                    return true;
                }
                return false;
            }
        });
    }

    public static void toggleListening(final Activity activity) {
        if (activity == null || activity.isFinishing()) return;
        if (sListening) {
            stopListening();
            hideStatusPill();
            return;
        }
        if (Build.VERSION.SDK_INT >= 23 &&
                activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            try {
                activity.requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_RECORD_AUDIO);
            } catch (Throwable ignored) {
            }
            showStatusPill("Cần cấp quyền Micro để ra lệnh giọng nói", 2200L);
            return;
        }
        startListening(activity);
    }

    private static void startListening(final Activity activity) {
        stopListening();
        sHandledThisSession = false;
        sLastPartial = "";

        if (!SpeechRecognizer.isRecognitionAvailable(activity)) {
            showStatusPill("Máy chưa có dịch vụ giọng nói Google", 2000L);
            return;
        }

        try {
            SpeechRecognizer sr = SpeechRecognizer.createSpeechRecognizer(activity);
            sRecognizer = sr;
            sr.setRecognitionListener(new RecognitionListener() {
                @Override
                public void onReadyForSpeech(Bundle params) {
                    setOrbListening(activity, true);
                    showStatusPill("🎙 Đang nghe...", 0L);
                }

                @Override
                public void onBeginningOfSpeech() {
                }

                @Override
                public void onRmsChanged(float rmsdB) {
                }

                @Override
                public void onBufferReceived(byte[] buffer) {
                }

                @Override
                public void onEndOfSpeech() {
                }

                @Override
                public void onError(int error) {
                    if (sHandledThisSession) return;
                    String partial = sLastPartial;
                    stopListening();
                    if (partial != null && !partial.trim().isEmpty()) {
                        sHandledThisSession = true;
                        executeCommandImmediately(activity, partial.trim());
                        return;
                    }
                    String msg = (error == SpeechRecognizer.ERROR_NO_MATCH || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT)
                            ? "Không nghe rõ, bấm lại trợ lý"
                            : "Lỗi nhận giọng nói (" + error + ")";
                    showStatusPill(msg, 1200L);
                }

                @Override
                public void onResults(Bundle results) {
                    if (sHandledThisSession) return;
                    ArrayList<String> list = results != null
                            ? results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            : null;
                    String text = firstNonBlank(list);
                    if (text == null) text = sLastPartial;
                    stopListening();
                    if (text == null || text.trim().isEmpty()) {
                        showStatusPill("Không nghe rõ", 1000L);
                        return;
                    }
                    sHandledThisSession = true;
                    executeCommandImmediately(activity, text.trim());
                }

                @Override
                public void onPartialResults(Bundle partialResults) {
                    if (sHandledThisSession) return;
                    ArrayList<String> list = partialResults != null
                            ? partialResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            : null;
                    String text = firstNonBlank(list);
                    if (text == null || text.trim().isEmpty()) return;
                    text = text.trim();
                    sLastPartial = text;
                    showStatusPill("🎙 " + text, 0L);

                    String instant = tryUnambiguousPartialCommand(activity, text);
                    if (instant != null) {
                        sHandledThisSession = true;
                        stopListening();
                        showStatusPill("✓ " + instant, 1000L);
                    }
                }

                @Override
                public void onEvent(int eventType, Bundle params) {
                }
            });

            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "vi-VN");
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "vi-VN");
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3);
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, false);
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 500L);
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 350L);
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 250L);

            sListening = true;
            setOrbListening(activity, true);
            showStatusPill("🎙 Đang nghe...", 0L);
            sr.startListening(intent);
        } catch (Throwable t) {
            stopListening();
            showStatusPill("Không mở được mic", 1400L);
            log("startListening error: " + t.getMessage());
        }
    }

    private static void stopListening() {
        sListening = false;
        final SpeechRecognizer sr = sRecognizer;
        sRecognizer = null;
        if (sr != null) {
            try {
                sr.cancel();
                sr.destroy();
            } catch (Throwable ignored) {
            }
        }
        WeakReference<Activity> ref = sActivityRef;
        Activity act = ref != null ? ref.get() : null;
        if (act != null) {
            setOrbListening(act, false);
        }
    }

    private static void setOrbListening(final Activity act, final boolean listening) {
        final FrameLayout orb = sOrbWrap;
        final RobotOrbView glyph = sOrbGlyph;
        if (orb == null) return;
        main().post(new Runnable() {
            @Override
            public void run() {
                if (glyph != null) {
                    glyph.setListening(listening);
                }
                if (listening) {
                    ScaleAnimation pulse = new ScaleAnimation(
                            1f, 1.12f, 1f, 1.12f,
                            Animation.RELATIVE_TO_SELF, 0.5f,
                            Animation.RELATIVE_TO_SELF, 0.5f
                    );
                    pulse.setDuration(420);
                    pulse.setRepeatCount(Animation.INFINITE);
                    pulse.setRepeatMode(Animation.REVERSE);
                    orb.startAnimation(pulse);
                } else {
                    orb.clearAnimation();
                }
            }
        });
    }

    private static void showStatusPill(final String text, final long autoHideMs) {
        final LinearLayout pillBox = sStatusPillBox;
        final TextView pill = sStatusPill;
        if (pillBox == null || pill == null) return;
        if (autoHideMs > 0 && text != null && text.startsWith("✓")) {
            WeakReference<Activity> ref = sActivityRef;
            Activity act = ref != null ? ref.get() : null;
            if (act != null) {
                speak(act, text);
            }
        }
        main().post(new Runnable() {
            @Override
            public void run() {
                main().removeCallbacks(HIDE_PILL_RUNNABLE);
                pill.setText(text);
                if (pillBox.getVisibility() != View.VISIBLE) {
                    pillBox.setVisibility(View.VISIBLE);
                    AlphaAnimation in = new AlphaAnimation(0f, 1f);
                    in.setDuration(120);
                    pillBox.startAnimation(in);
                }
                if (autoHideMs > 0) {
                    main().postDelayed(HIDE_PILL_RUNNABLE, autoHideMs);
                }
            }
        });
    }

    private static void hideStatusPill() {
        final LinearLayout pillBox = sStatusPillBox;
        if (pillBox == null) return;
        main().post(new Runnable() {
            @Override
            public void run() {
                main().removeCallbacks(HIDE_PILL_RUNNABLE);
                pillBox.clearAnimation();
                pillBox.setVisibility(View.GONE);
            }
        });
    }

    // -------------------------------------------------------------------------
    // LuxCar full Vietnamese voice command engine (0-delay local execution)
    // -------------------------------------------------------------------------
    private static String tryUnambiguousPartialCommand(Context ctx, String raw) {
        String q = normalize(raw);

        // Split-screen instant command
        if (equalsAny(q, "chia doi man hinh", "chia man hinh", "chia doi", "che do chia", "mo chia man hinh", "mo chia doi", "hai khung", "2 khung")) {
            if (invokeCarAction("openSplitKeepLayout")) {
                return "Đã chia đôi màn hình";
            }
        }
        if (equalsAny(q, "ve trang chu", "ve bang lai", "man hinh chinh", "trang chu")) {
            if (invokeCarAction("goHome")) {
                return "Về bảng lái";
            }
        }
        if (equalsAny(q, "mo danh sach app", "danh sach ung dung", "mo menu", "launcher")) {
            if (invokeCarAction("openLauncher")) {
                return "Mở danh sách ứng dụng";
            }
        }
        if (equalsAny(q, "che do ban dem", "bat ban dem", "bat che do toi", "giao dien toi", "che do ban ngay", "bat ban ngay", "giao dien sang", "doi giao dien")) {
            if (invokeCarAction("toggleNight")) {
                return "Đã đổi chế độ ngày/đêm";
            }
        }
        if (equalsAny(q, "tat youtube", "dong youtube", "thoat youtube", "tat ytb", "dong ytb", "tat morphe")) {
            VauPlayVip3State.closeMapHudYoutube();
            return "Đã tắt YouTube";
        }
        if (equalsAny(q, "phong to youtube", "youtube toan man hinh", "full youtube", "mo rong youtube")) {
            openYoutubeInHud(ctx, true);
            return "YouTube toàn màn hình";
        }
        if (equalsAny(q, "thu nho youtube", "vong tron youtube", "youtube nho")) {
            if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
            }
            return "Thu nhỏ vào vòng tròn";
        }
        if (equalsAny(q, "tat tieng", "tat am thanh", "im lang", "mute")) {
            adjustVolume(ctx, AudioManager.ADJUST_MUTE, 1);
            return "Đã tắt tiếng";
        }
        if (equalsAny(q, "bat tieng", "bat am thanh", "unmute")) {
            adjustVolume(ctx, AudioManager.ADJUST_UNMUTE, 1);
            return "Đã bật tiếng";
        }
        if (equalsAny(q, "tam dung", "dung nhac", "pause")) {
            sendMediaKey(ctx, KeyEvent.KEYCODE_MEDIA_PAUSE);
            return "Tạm dừng nhạc";
        }
        if (equalsAny(q, "phat tiep", "tiep tuc nhac", "resume")) {
            sendMediaKey(ctx, KeyEvent.KEYCODE_MEDIA_PLAY);
            return "Phát tiếp nhạc";
        }
        if (equalsAny(q, "bai tiep", "bai tiep theo", "qua bai", "chuyen bai", "next")) {
            sendMediaKey(ctx, KeyEvent.KEYCODE_MEDIA_NEXT);
            return "Bài tiếp theo";
        }
        if (equalsAny(q, "bai truoc", "quay lai bai", "previous")) {
            sendMediaKey(ctx, KeyEvent.KEYCODE_MEDIA_PREVIOUS);
            return "Bài trước";
        }
        if (equalsAny(q, "nghe may", "tra loi cuoc goi", "bat may")) {
            if (invokeCarAction("answerCall")) return "Đã nghe máy";
        }
        if (equalsAny(q, "tat may", "cup may", "ket thuc cuoc goi")) {
            if (invokeCarAction("endCall")) return "Đã tắt máy";
        }
        if (equalsAny(q, "an thanh dock", "an dock", "giau dock")) {
            VauPlayVip3State.setDockVisible(false);
            return "Đã ẩn thanh dock";
        }
        if (equalsAny(q, "hien thanh dock", "hien dock", "mo dock")) {
            VauPlayVip3State.setDockVisible(true);
            return "Đã hiện thanh dock";
        }
        return null;
    }

    public static void executeCommandImmediately(final Activity ctx, final String raw) {
        log("voice cmd: " + raw);
        String q = normalize(raw);

        // 1) Try instant unambiguous commands first
        String quick = tryUnambiguousPartialCommand(ctx, raw);
        if (quick != null) {
            showStatusPill("✓ " + quick, 1000L);
            return;
        }

        // 2) Flexible split-screen phrase matching
        if (containsAny(q, "chia doi", "chia man hinh", "chia 2", "chia hai")) {
            boolean ok = invokeCarAction("openSplitKeepLayout");
            showStatusPill(ok ? "✓ Đã chia đôi màn hình" : "Không thể chia đôi lúc này", 1100L);
            return;
        }

        // 3) YouTube open / mode
        if (equalsAny(q, "mo youtube", "mo ytb", "mo youtube morphe", "mo yt morphe", "mo morphe", "youtube", "youtube morphe")) {
            String pkg = openYoutubeInHud(ctx, false);
            showStatusPill(pkg != null ? ("✓ Mở " + (pkg.contains("morphe") ? "YT Morphe" : "YouTube")) : "Chưa cài YouTube", 1000L);
            return;
        }

        // 4) Speed / limit / camera / street readout (LuxCar multi-source bridge)
        if (containsAny(q, "toc do", "gioi han", "bien bao", "chay bao nhieu", "camera", "duong nao", "o dau")) {
            Integer spd = VauPlayWazeSpeedBridge.getLastSpeedKmh();
            Integer lim = VauPlayWazeSpeedBridge.getLastLimitKmh();
            String street = VauPlayWazeSpeedBridge.getLastStreet();
            StringBuilder sb = new StringBuilder();
            if (spd != null) sb.append(spd).append(" km/h");
            if (lim != null) {
                if (sb.length() > 0) sb.append(" · ");
                sb.append("Giới hạn ").append(lim);
            }
            if (street != null && !street.isEmpty() && containsAny(q, "duong nao", "o dau")) {
                if (sb.length() > 0) sb.append(" · ");
                sb.append(street);
            }
            String msg = sb.length() > 0 ? sb.toString() : "Chưa có dữ liệu tốc độ";
            showStatusPill("⚡ " + msg, 2000L);
            return;
        }

        // 5) Quick calculator (LuxCar VoiceCommand$Calculate)
        if (q.startsWith("tinh ") || q.startsWith("bang bao nhieu ") || CALC_PATTERN.matcher(q).find()) {
            String calc = tryCalculate(q);
            if (calc != null) {
                showStatusPill("= " + calc, 2500L);
                return;
            }
        }

        // 6) Quick voice note (LuxCar VoiceCommand$Note)
        String note = extractAfter(q, "ghi chu ", "nhac toi ", "luu ghi chu ");
        if (note != null) {
            ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY_NOTES, note).apply();
            showStatusPill("📝 Đã lưu: " + note, 1800L);
            return;
        }

        // 7) Time / Date
        if (containsAny(q, "may gio", "xem gio", "bay gio")) {
            String t = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date());
            showStatusPill("🕐 " + t, 1400L);
            return;
        }
        if (containsAny(q, "ngay may", "hom nay", "thu may")) {
            String d = new SimpleDateFormat("EEEE, dd/MM/yyyy", new Locale("vi", "VN")).format(new Date());
            showStatusPill("📅 " + d, 1800L);
            return;
        }

        // 8) Volume exact % or raise/lower
        if (containsAny(q, "am luong", "tang am", "giam am", "to len", "nho lai", "mo to", "nho xuong")) {
            Matcher m = VOL_PCT_PATTERN.matcher(q);
            if (containsAny(q, "dat am luong", "am luong ") && m.find()) {
                try {
                    int pct = Math.max(0, Math.min(100, Integer.parseInt(m.group(1))));
                    setVolumePercent(ctx, pct);
                    showStatusPill("🔊 Âm lượng " + pct + "%", 1000L);
                    return;
                } catch (Throwable ignored) {
                }
            }
            if (containsAny(q, "tang", "to len", "mo to")) {
                adjustVolume(ctx, AudioManager.ADJUST_RAISE, 2);
                showStatusPill("🔊 Đã tăng âm lượng", 900L);
                return;
            }
            adjustVolume(ctx, AudioManager.ADJUST_LOWER, 2);
            showStatusPill("🔉 Đã giảm âm lượng", 900L);
            return;
        }

        // 9) Music search FIRST for explicit music/YouTube phrases (before generic "tim ..."!)
        String song = extractAfter(q,
                "mo nhac ", "tim nhac ", "phat nhac ", "nghe nhac ",
                "mo bai hat ", "tim bai hat ", "phat bai hat ", "nghe bai hat ", "hat bai ",
                "mo bai ", "tim bai ", "phat bai ", "nghe bai ",
                "mo youtube ", "tim youtube ", "tim tren youtube ",
                "mo ytb ", "tim ytb ", "mo morphe ", "tim morphe ",
                "nghe ", "phat ");
        if (song != null) {
            String ytName = launchYoutubeSearch(ctx, song);
            showStatusPill(ytName != null ? ("▶ " + ytName + ": " + song) : "Không tìm thấy YouTube", 1200L);
            return;
        }

        // 10) Navigation ("tìm <địa điểm>", "tìm đường ...", "chỉ đường ...", "bắt đầu đến ..."): Google Maps FIRST -> fallback Waze / Waze Mod!
        String dest = extractAfter(q,
                "chi duong den ", "chi duong toi ", "chi duong ve ", "chi duong di ", "chi duong ",
                "dan duong den ", "dan duong toi ", "dan duong ve ", "dan duong di ", "dan duong ",
                "tim duong den ", "tim duong toi ", "tim duong ve ", "tim duong di ", "tim duong ",
                "bat dau dan duong den ", "bat dau chi duong den ", "bat dau den ", "bat dau toi ", "bat dau di ",
                "tim cho toi ", "tim dia diem ", "tim kiem ", "tim ",
                "di den ", "di toi ", "duong den ", "duong toi ");
        if (dest != null) {
            String navApp = launchNavigationGoogleMapsFirst(ctx, dest);
            showStatusPill(navApp != null ? ("🧭 " + navApp + ": " + dest) : "Không tìm thấy ứng dụng bản đồ", 1200L);
            return;
        }

        // 11) Call phone number
        String callTarget = extractAfter(q, "goi dien cho ", "goi cho ", "goi ");
        if (callTarget != null && callTarget.replaceAll("[^0-9]", "").length() >= 3) {
            String digits = callTarget.replaceAll("[^0-9+]", "");
            try {
                Intent i = new Intent(Intent.ACTION_CALL, Uri.parse("tel:" + digits));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(i);
                showStatusPill("📞 Đang gọi " + digits, 1200L);
                return;
            } catch (Throwable ignored) {
                Intent d = new Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + digits));
                d.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(d);
                showStatusPill("📞 " + digits, 1200L);
                return;
            }
        }

        // 12) Open any installed app by name
        String appName = extractAfter(q, "mo ung dung ", "mo app ", "mo ");
        if (appName != null) {
            String opened = openAppByName(ctx, appName);
            if (opened != null) {
                showStatusPill("✓ Mở " + opened, 1000L);
                return;
            }
        }

        // 13) Back
        if (equalsAny(q, "quay lai", "back", "tro ve")) {
            try {
                VauPlayVip3State.backAction().invoke();
            } catch (Throwable ignored) {
            }
            showStatusPill("← Quay lại", 800L);
            return;
        }

        // 14) Optional LuxCar Gemini AI answer; never hijack generic commands to YouTube!
        String apiKey = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY_GEMINI_KEY, "");
        if (apiKey != null && !apiKey.trim().isEmpty()) {
            showStatusPill("✦ Đang hỏi AI...", 0L);
            askGeminiAsync(apiKey.trim(), raw);
        } else {
            showStatusPill("✦ Thử nói: \"Tìm <địa điểm>\" hoặc \"Mở nhạc <bài>\"", 1800L);
        }
    }

    public static void openAppOnCarCanvas(String pkg) {
        if (pkg == null || pkg.isEmpty()) return;
        try {
            VauPlayVip3State.closeMapHudYoutube();
        } catch (Throwable ignored) {
        }
        // Auto-start Waze Mod silently in background whenever Maps opens, for live speed & camera alerts!
        if (PKG_GMAPS.equals(pkg) || "org.ungoogled.android.apps.maps.microg1".equals(pkg)) {
            WeakReference<Activity> ref = sActivityRef;
            Context c = ref != null ? ref.get() : null;
            if (c != null) {
                VauPlayWazeSpeedBridge.ensureWazeModStartedWithMaps(c);
            }
        }
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt != null) {
                Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                if (actions != null) {
                    actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, pkg);
                }
            }
        } catch (Throwable t) {
            log("openAppOnCarCanvas err: " + t.getMessage());
        }
    }

    private static String getCurrentDashboardPkg() {
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt != null) {
                Object ui = rt.getClass().getMethod("getUi").invoke(rt);
                if (ui != null) {
                    Object p = ui.getClass().getMethod("getDashboardNavPkg").invoke(ui);
                    if (p instanceof String) return (String) p;
                }
            }
        } catch (Throwable ignored) {}
        return "";
    }

    private static int findLargestVauVirtualDisplay(Context ctx) {
        if (ctx == null) return -1;
        try {
            DisplayManager dm = (DisplayManager) ctx.getSystemService(Context.DISPLAY_SERVICE);
            if (dm == null) return -1;
            int bestId = -1;
            long bestArea = -1L;
            Display[] displays = dm.getDisplays();
            if (displays == null) return -1;
            for (Display d : displays) {
                if (d == null) continue;
                int id = d.getDisplayId();
                if (id == Display.DEFAULT_DISPLAY) continue;
                String name = d.getName();
                if (name == null || (!name.contains("VauPlay") && !name.contains("aare"))) continue;
                Point pt = new Point();
                d.getRealSize(pt);
                long area = (long) pt.x * (long) pt.y;
                if (area > bestArea || (area == bestArea && id > bestId)) {
                    bestArea = area;
                    bestId = id;
                }
            }
            return bestId;
        } catch (Throwable ignored) {
            return -1;
        }
    }

    private static String shQuote(String s) {
        if (s == null) return "''";
        return "'" + s.replace("'", "'\\''") + "'";
    }

    private static void dispatchInVauPlayDisplay(final Context rawCtx, final String pkg, final Intent intent, final String amArgsTemplate) {
        if (rawCtx == null || intent == null) return;
        final Context appCtx = rawCtx.getApplicationContext();
        // Switch VauPlay's main Map HUD canvas to target package so VirtualDisplay stays in VauPlay
        openAppOnCarCanvas(pkg);

        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                int vdId = -1;
                for (int attempt = 0; attempt < 10; attempt++) {
                    vdId = findLargestVauVirtualDisplay(appCtx);
                    if (vdId > 0 && attempt >= 2) break;
                    try {
                        Thread.sleep(150L);
                    } catch (InterruptedException ignored) {
                        break;
                    }
                }
                if (vdId > 0) {
                    boolean launched = false;
                    // 1) Try AdbBridge.shell (uid=2000 owner of VirtualDisplay on Android 15)
                    try {
                        Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                        Object inst = adbCls.getField("INSTANCE").get(null);
                        Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
                        String cmd = "am start --display " + vdId + " " + amArgsTemplate;
                        Object res = shellM.invoke(inst, appCtx, cmd, 3500L);
                        String out = res != null ? res.toString() : "";
                        if (!out.contains("Error:") && !out.contains("Exception")) {
                            launched = true;
                            log("Dispatched inside VauPlay display " + vdId + " via AdbBridge: " + pkg);
                        }
                    } catch (Throwable t1) {
                        log("AdbBridge dispatch fallback: " + t1.getMessage());
                    }
                    // 2) Try ActivityOptions.setLaunchDisplayId(vdId)
                    if (!launched) {
                        try {
                            Intent i = new Intent(intent);
                            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            Bundle opts = ActivityOptions.makeBasic().setLaunchDisplayId(vdId).toBundle();
                            appCtx.startActivity(i, opts);
                            launched = true;
                            log("Dispatched inside VauPlay display " + vdId + " via ActivityOptions: " + pkg);
                        } catch (Throwable t2) {
                            log("ActivityOptions launchDisplayId err: " + t2.getMessage());
                        }
                    }
                    return; // Never jump to Display 0 when VauPlay VirtualDisplay is active
                }

                // Only fallback to Display 0 if NO VauPlay Car/Preview activity is open
                WeakReference<Activity> ref = sActivityRef;
                if (ref == null || ref.get() == null) {
                    try {
                        Intent i = new Intent(intent);
                        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        appCtx.startActivity(i);
                    } catch (Throwable ignored) {
                    }
                }
            }
        }, "vau-car-route");
        t.setDaemon(true);
        t.start();
    }

    /**
     * Navigation priority required by Operator (always kept INSIDE VauPlay):
     * Respects currently open map/nav app (Waze Mod / microG Maps / Google Maps) so user never gets
     * kicked off their chosen map; otherwise defaults Google Maps -> microG Maps -> Waze Mod.
     * Always geocodes to exact lat,lng + &mode=d / navigate=yes to auto-start turn-by-turn immediately.
     */
    public static String launchNavigationGoogleMapsFirst(final Context ctx, final String dest) {
        String curMain = getCurrentDashboardPkg();
        String chosenPkg = null;
        if ("com.chisadin.linhtinh".equals(curMain) || "com.chisadin.wazemod".equals(curMain) || "com.waze".equals(curMain)) {
            if (isInstalled(ctx, curMain)) chosenPkg = curMain;
        } else if ("org.ungoogled.android.apps.maps.microg1".equals(curMain) && isInstalled(ctx, curMain)) {
            chosenPkg = curMain;
        } else if (PKG_GMAPS.equals(curMain) && isInstalled(ctx, PKG_GMAPS)) {
            chosenPkg = PKG_GMAPS;
        }
        if (chosenPkg == null) {
            if (isInstalled(ctx, PKG_GMAPS)) chosenPkg = PKG_GMAPS;
            else if (isInstalled(ctx, "org.ungoogled.android.apps.maps.microg1")) chosenPkg = "org.ungoogled.android.apps.maps.microg1";
            else chosenPkg = findFirstInstalled(ctx, WAZE_PKGS);
        }
        if (chosenPkg == null) return null;

        final String targetPkg = chosenPkg;
        final boolean isWaze = targetPkg.contains("waze") || targetPkg.contains("chisadin");
        // Immediately notify Right Navigation Gauge (DẪN ĐƯỜNG) & switch canvas
        try {
            VauPlayNavDataStore.onVoiceNavStarted(ctx, dest, targetPkg);
        } catch (Throwable ignored) {}
        openAppOnCarCanvas(targetPkg);

        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                double lat = Double.NaN;
                double lng = Double.NaN;
                try {
                    if (android.location.Geocoder.isPresent()) {
                        android.location.Geocoder gc = new android.location.Geocoder(ctx.getApplicationContext(), new Locale("vi", "VN"));
                        @SuppressWarnings("deprecation")
                        List<android.location.Address> list = gc.getFromLocationName(dest, 1);
                        if (list != null && !list.isEmpty()) {
                            android.location.Address a = list.get(0);
                            if (a.hasLatitude() && a.hasLongitude()) {
                                lat = a.getLatitude();
                                lng = a.getLongitude();
                            }
                        }
                    }
                } catch (Throwable ignored) {}

                String uriStr;
                if (!isWaze) {
                    if (!Double.isNaN(lat) && !Double.isNaN(lng)) {
                        uriStr = String.format(Locale.US, "google.navigation:q=%.6f,%.6f&mode=d", lat, lng);
                    } else {
                        uriStr = "google.navigation:q=" + Uri.encode(dest) + "&mode=d";
                    }
                } else {
                    if (!Double.isNaN(lat) && !Double.isNaN(lng)) {
                        uriStr = String.format(Locale.US, "waze://?ll=%.6f,%.6f&navigate=yes", lat, lng);
                    } else {
                        uriStr = "waze://?q=" + Uri.encode(dest) + "&navigate=yes";
                    }
                }
                Intent nav = new Intent(Intent.ACTION_VIEW, Uri.parse(uriStr));
                nav.setPackage(targetPkg);
                String amCmd = "-f 0x10000000 -a android.intent.action.VIEW -d " + shQuote(uriStr) + " -p " + shQuote(targetPkg);
                log("nav auto-start -> " + targetPkg + " uri=" + uriStr);
                dispatchInVauPlayDisplay(ctx, targetPkg, nav, amCmd);
            }
        }, "vau-nav-autostart");
        t.setDaemon(true);
        t.start();
        if (isWaze) return "Waze Mod";
        return targetPkg.contains("microg") ? "microG Maps" : "Maps";
    }

    /**
     * Music/video search priority required by Operator (always kept INSIDE VauPlay):
     * Resolves top videoId from YouTube search HTML and launches watch?v=<id> directly
     * so YT Morphe / YouTube IMMEDIATELY AUTO-PLAYS the #1 matching song (no manual click!).
     * Falls back to MEDIA_PLAY_FROM_SEARCH, then search results page.
     */
    public static String launchYoutubeSearch(final Context ctx, final String query) {
        final String found = findFirstInstalled(ctx, new String[]{
                "app.morphe.android.youtube",
                "com.google.android.youtube",
                "app.revanced.android.youtube",
                "app.rvx.android.youtube"
        });
        final String pkg = found != null ? found : findFirstInstalled(ctx, YT_MUSIC_PKGS);
        if (pkg == null) return null;

        // Switch canvas immediately for zero perceived delay
        openAppOnCarCanvas(pkg);

        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                String videoId = fetchFirstYoutubeVideoId(query);
                if (videoId != null && !videoId.isEmpty()) {
                    String watchUrl = "https://www.youtube.com/watch?v=" + videoId;
                    Intent watchIntent = new Intent(Intent.ACTION_VIEW, Uri.parse(watchUrl));
                    watchIntent.setPackage(pkg);
                    String amCmd = "-f 0x10000000 -a android.intent.action.VIEW -d " + shQuote(watchUrl) + " -p " + shQuote(pkg);
                    log("yt auto-play top hit -> " + pkg + " vid=" + videoId);
                    dispatchInVauPlayDisplay(ctx, pkg, watchIntent, amCmd);
                    return;
                }
                // Fallback 1: official Android auto-play music intent
                try {
                    Intent playIntent = new Intent("android.media.action.MEDIA_PLAY_FROM_SEARCH");
                    playIntent.putExtra(android.app.SearchManager.QUERY, query);
                    playIntent.setPackage(pkg);
                    String amCmd = "-f 0x10000000 -a android.media.action.MEDIA_PLAY_FROM_SEARCH --es query " + shQuote(query) + " -p " + shQuote(pkg);
                    log("yt fallback MEDIA_PLAY_FROM_SEARCH -> " + pkg);
                    dispatchInVauPlayDisplay(ctx, pkg, playIntent, amCmd);
                    return;
                } catch (Throwable ignored) {}
                // Fallback 2: search results URL
                String ytUrl = "https://www.youtube.com/results?search_query=" + Uri.encode(query);
                Intent v = new Intent(Intent.ACTION_VIEW, Uri.parse(ytUrl));
                v.setPackage(pkg);
                String amCmd = "-f 0x10000000 -a android.intent.action.VIEW -d " + shQuote(ytUrl) + " -p " + shQuote(pkg);
                dispatchInVauPlayDisplay(ctx, pkg, v, amCmd);
            }
        }, "vau-yt-autoplay");
        t.setDaemon(true);
        t.start();
        return pkg.contains("morphe") ? "YT Morphe" : "YouTube";
    }

    private static String fetchFirstYoutubeVideoId(String query) {
        HttpURLConnection conn = null;
        try {
            String urlStr = "https://www.youtube.com/results?search_query=" + URLEncoder.encode(query, "UTF-8");
            conn = (HttpURLConnection) new URL(urlStr).openConnection();
            conn.setRequestMethod("GET");
            conn.setConnectTimeout(3500);
            conn.setReadTimeout(4500);
            // Desktop UA returns raw JSON ("videoId":"..."), avoiding mobile hex-escaped \x22 quotes
            conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36");
            conn.setRequestProperty("Accept-Language", "vi-VN,vi;q=0.9,en;q=0.8");
            conn.setRequestProperty("Cookie", "CONSENT=YES+cb.20210328-17-p0.en+FX+999");
            int code = conn.getResponseCode();
            if (code < 200 || code >= 300) {
                log("fetchFirstYoutubeVideoId http=" + code);
                return null;
            }
            BufferedReader br = new BufferedReader(new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8));
            // Match raw JSON, mobile \x22 hex-escaped JSON, and backslash-escaped JSON
            Pattern p = Pattern.compile("(?:\\\"|\\\\x22|\\\\\\\")videoId(?:\\\"|\\\\x22|\\\\\\\")\\s*:\\s*(?:\\\"|\\\\x22|\\\\\\\")([A-Za-z0-9_-]{11})(?:\\\"|\\\\x22|\\\\\\\")");
            String line;
            int totalRead = 0;
            while ((line = br.readLine()) != null && totalRead < 1800000) {
                totalRead += line.length();
                Matcher m = p.matcher(line);
                if (m.find()) {
                    String vid = m.group(1);
                    br.close();
                    log("fetchFirstYoutubeVideoId OK query=" + query + " vid=" + vid);
                    return vid;
                }
            }
            br.close();
            log("fetchFirstYoutubeVideoId no match len=" + totalRead);
        } catch (Throwable t) {
            log("fetchFirstYoutubeVideoId err: " + t.getMessage());
        } finally {
            if (conn != null) {
                try { conn.disconnect(); } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    public static boolean invokeCarAction(String methodName) {
        try {
            Object rt = VauPlayVip3State.getCarRuntime();
            if (rt == null) return false;
            Method getActions = rt.getClass().getMethod("getActions");
            Object actions = getActions.invoke(rt);
            if (actions == null) return false;
            Method m = actions.getClass().getMethod(methodName);
            m.invoke(actions);
            return true;
        } catch (Throwable t) {
            log("invokeCarAction(" + methodName + ") err: " + t.getMessage());
            return false;
        }
    }

    private static String tryCalculate(String q) {
        Matcher m = CALC_PATTERN.matcher(q);
        if (!m.find()) return null;
        try {
            double a = Double.parseDouble(m.group(1).replace(',', '.'));
            String op = m.group(2);
            double b = Double.parseDouble(m.group(3).replace(',', '.'));
            double r;
            if (op.equals("cong") || op.equals("+")) r = a + b;
            else if (op.equals("tru") || op.equals("-")) r = a - b;
            else if (op.equals("nhan") || op.equals("x") || op.equals("*")) r = a * b;
            else {
                if (b == 0) return "Không chia được cho 0";
                r = a / b;
            }
            if (r == Math.rint(r)) return String.valueOf((long) r);
            return String.format(Locale.US, "%.2f", r);
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static void askGeminiAsync(final String apiKey, final String question) {
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    URL url = new URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=" + URLEncoder.encode(apiKey, "UTF-8"));
                    HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                    conn.setRequestMethod("POST");
                    conn.setConnectTimeout(6000);
                    conn.setReadTimeout(9000);
                    conn.setRequestProperty("Content-Type", "application/json");
                    conn.setDoOutput(true);

                    JSONObject part = new JSONObject();
                    part.put("text", "Trả lời ngắn gọn tối đa 1 câu tiếng Việt cho tài xế: " + question);
                    JSONArray parts = new JSONArray();
                    parts.put(part);
                    JSONObject content = new JSONObject();
                    content.put("parts", parts);
                    JSONArray contents = new JSONArray();
                    contents.put(content);
                    JSONObject body = new JSONObject();
                    body.put("contents", contents);

                    OutputStream os = conn.getOutputStream();
                    os.write(body.toString().getBytes(StandardCharsets.UTF_8));
                    os.flush();
                    os.close();

                    int code = conn.getResponseCode();
                    BufferedReader br = new BufferedReader(new InputStreamReader(
                            code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream(),
                            StandardCharsets.UTF_8
                    ));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null) sb.append(line);
                    br.close();

                    if (code >= 200 && code < 300) {
                        JSONObject json = new JSONObject(sb.toString());
                        String answer = json.getJSONArray("candidates")
                                .getJSONObject(0)
                                .getJSONObject("content")
                                .getJSONArray("parts")
                                .getJSONObject(0)
                                .getString("text")
                                .trim();
                        showStatusPill("✦ " + answer, 4500L);
                    } else {
                        showStatusPill("AI lỗi HTTP " + code, 2200L);
                    }
                } catch (Throwable e) {
                    showStatusPill("Không kết nối được AI", 2000L);
                }
            }
        });
        t.setDaemon(true);
        t.start();
    }

    private static String openYoutubeInHud(Context ctx, boolean fullscreen) {
        String pkg = findFirstInstalled(ctx, new String[]{
                "app.morphe.android.youtube",
                "com.google.android.youtube",
                "app.revanced.android.youtube",
                "app.rvx.android.youtube"
        });
        if (pkg != null) {
            openAppOnCarCanvas(pkg);
        }
        return pkg;
    }

    private static String openAppByName(Context ctx, String spoken) {
        try {
            PackageManager pm = ctx.getPackageManager();
            Intent q = new Intent(Intent.ACTION_MAIN);
            q.addCategory(Intent.CATEGORY_LAUNCHER);
            List<ResolveInfo> list = pm.queryIntentActivities(q, 0);
            String bestPkg = null;
            String bestLabel = null;
            for (ResolveInfo ri : list) {
                if (ri == null || ri.activityInfo == null) continue;
                CharSequence cs = ri.loadLabel(pm);
                if (cs == null) continue;
                String label = cs.toString();
                String norm = normalize(label);
                if (norm.equals(spoken)) {
                    bestPkg = ri.activityInfo.packageName;
                    bestLabel = label;
                    break;
                }
                if (bestPkg == null && (norm.contains(spoken) || spoken.contains(norm))) {
                    bestPkg = ri.activityInfo.packageName;
                    bestLabel = label;
                }
            }
            if (bestPkg != null) {
                Intent launch = pm.getLaunchIntentForPackage(bestPkg);
                if (launch != null) {
                    launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
                    ctx.startActivity(launch);
                    return bestLabel;
                }
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private static boolean isInstalled(Context ctx, String pkg) {
        try {
            PackageManager pm = ctx.getPackageManager();
            if (pm == null) return false;
            pm.getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static String findFirstInstalled(Context ctx, String[] pkgs) {
        for (String p : pkgs) {
            if (isInstalled(ctx, p)) return p;
        }
        return null;
    }

    private static void adjustVolume(Context ctx, int dir, int steps) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            for (int i = 0; i < steps; i++) {
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC, dir, 0);
            }
        } catch (Throwable ignored) {
        }
    }

    private static void setVolumePercent(Context ctx, int pct) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            int max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC);
            int target = Math.round((max * pct) / 100f);
            am.setStreamVolume(AudioManager.STREAM_MUSIC, Math.max(0, Math.min(max, target)), 0);
        } catch (Throwable ignored) {
        }
    }

    private static void sendMediaKey(Context ctx, int keyCode) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN, keyCode));
            am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_UP, keyCode));
        } catch (Throwable ignored) {
        }
    }

    private static String firstNonBlank(List<String> list) {
        if (list == null) return null;
        for (String s : list) {
            if (s != null && !s.trim().isEmpty()) return s;
        }
        return null;
    }

    private static String extractAfter(String text, String... prefixes) {
        for (String p : prefixes) {
            if (text.startsWith(p)) {
                String rest = text.substring(p.length()).trim();
                if (!rest.isEmpty()) return rest;
            }
        }
        return null;
    }

    public static String normalize(String input) {
        if (input == null) return "";
        String lower = input.toLowerCase(Locale.ROOT).trim();
        String nfd = Normalizer.normalize(lower, Normalizer.Form.NFD);
        return nfd.replaceAll("\\p{InCombiningDiacriticalMarks}+", "")
                .replace('\u0111', 'd')
                .replaceAll("[^a-z0-9\\s+\\-*/]", " ")
                .replaceAll("\\s+", " ")
                .trim();
    }

    private static boolean equalsAny(String hay, String... needles) {
        for (String n : needles) {
            if (hay.equals(n)) return true;
        }
        return false;
    }

    private static boolean containsAny(String hay, String... needles) {
        for (String n : needles) {
            if (hay.contains(n)) return true;
        }
        return false;
    }

    private static int dp(float density, float v) {
        return Math.round(v * density);
    }

    private static void log(String msg) {
        try {
            android.util.Log.i(TAG, msg);
        } catch (Throwable ignored) {
        }
    }
}
