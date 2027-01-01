package net.prototux.aare.vauplay;

import android.app.Application;
import android.content.Context;
import android.content.SharedPreferences;
import android.media.AudioManager;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;

import java.lang.reflect.Method;
import java.util.Arrays;
import java.util.List;

import kotlin.Pair;

/**
 * Adaptive car-audio volume & gain compensator for VauPlay Auto.
 *
 * - Controls VauPlay car PCM-16 LE master volume (0% .. 100%) PLUS adaptive boost (0 / +3 / +6 dB).
 * - Applied ONLY to VauPlay's own car PCM-16 LE streams (MEDIA / GUIDANCE).
 * - NEVER touches TELEPHONY/SYSTEM call streams.
 * - Uses per-stream peak-tracking envelope + soft-knee rational limiter so boost never clips.
 */
public final class VauPlayAudioGain {
    private static final String TAG = "VauPlayAudioGain";
    private static final String PREFS_NAME = "vauplay_audio_gain";
    private static final String KEY_GAIN_DB = "gain_db";
    private static final String KEY_VOL_PCT = "car_vol_pct";

    public static final int GAIN_OFF = 0;
    public static final int GAIN_3DB = 3;
    public static final int GAIN_6DB = 6;

    private static final float LIN_0DB = 1.0f;
    private static final float LIN_3DB = 1.4125375f;  // 10^(3/20)
    private static final float LIN_6DB = 1.9952624f;  // 10^(6/20)

    private static final float HEADROOM = 28500.0f;   // ~ -1.21 dBFS peak target
    private static final float SOFT_KNEE = 24000.0f;  // ~ -2.70 dBFS limiter knee
    private static final float MAX_OUT = 32767.0f;
    private static final float KNEE_RANGE = MAX_OUT - SOFT_KNEE; // 8767.0f
    private static final float RELEASE_ALPHA = 0.12f; // smooth upward recovery

    private static volatile int sGainDb = GAIN_OFF;
    private static volatile int sCarVolumePct = 100;
    private static volatile boolean sLoaded = false;

    // Independent envelope states so navigation prompts never duck music and vice versa
    private static final float[] sMediaEnv = new float[]{1.0f};
    private static final float[] sGuidanceEnv = new float[]{1.0f};

    // Cached channel classification (fast pointer check on hot audio thread)
    private static volatile Object sLastChannel;
    private static volatile int sLastStreamKind; // 0 = skip, 1 = media, 2 = guidance
    private static volatile long sLastCarAudioAt = 0L;

    private VauPlayAudioGain() {
    }

    public static boolean isCarAudioActive() {
        return (android.os.SystemClock.elapsedRealtime() - sLastCarAudioAt) < 8000L;
    }

    public static boolean isGuidanceMuted(Object channel) {
        sLastCarAudioAt = android.os.SystemClock.elapsedRealtime();
        return VauPlayNavDataStore.isVoiceMutedFast() && classifyChannel(channel) == 2;
    }

    private static Context resolveAppContext() {
        try {
            Class<?> at = Class.forName("android.app.ActivityThread");
            Method m = at.getMethod("currentApplication");
            Object app = m.invoke(null);
            if (app instanceof Application) {
                return (Application) app;
            }
        } catch (Throwable t) {
            Log.w(TAG, "currentApplication failed", t);
        }
        return null;
    }

    private static int sanitizeDb(int db) {
        if (db == GAIN_3DB) return GAIN_3DB;
        if (db == GAIN_6DB) return GAIN_6DB;
        return GAIN_OFF;
    }

    private static int clampVolPct(int pct) {
        if (pct < 0) return 0;
        if (pct > 100) return 100;
        return pct;
    }

    private static float targetLinear(int db) {
        if (db == GAIN_3DB) return LIN_3DB;
        if (db == GAIN_6DB) return LIN_6DB;
        return LIN_0DB;
    }

    private static void ensureLoaded() {
        if (sLoaded) {
            return;
        }
        synchronized (VauPlayAudioGain.class) {
            if (sLoaded) {
                return;
            }
            Context ctx = resolveAppContext();
            if (ctx != null) {
                try {
                    SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
                    sGainDb = sanitizeDb(sp.getInt(KEY_GAIN_DB, GAIN_OFF));
                    if (sp.contains(KEY_VOL_PCT)) {
                        sCarVolumePct = clampVolPct(sp.getInt(KEY_VOL_PCT, 100));
                    } else {
                        int initPct = 100;
                        try {
                            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
                            if (am != null) {
                                int max = Math.max(1, am.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
                                int cur = am.getStreamVolume(AudioManager.STREAM_MUSIC);
                                initPct = am.isStreamMute(AudioManager.STREAM_MUSIC)
                                        ? 0
                                        : clampVolPct(Math.round(cur * 100f / max));
                            }
                        } catch (Throwable ignored) {
                        }
                        sCarVolumePct = initPct;
                    }
                } catch (Throwable t) {
                    Log.w(TAG, "load pref failed", t);
                }
                sLoaded = true;
            }
        }
    }

    public static int getCarVolumePct() {
        ensureLoaded();
        return sCarVolumePct;
    }

    public static void setCarVolumePct(int pct) {
        final int clean = clampVolPct(pct);
        sCarVolumePct = clean;
        sLoaded = true;
        final Context ctx = resolveAppContext();
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
                sp.edit().putInt(KEY_VOL_PCT, clean).apply();
            } catch (Throwable t) {
                Log.w(TAG, "save vol pref failed", t);
            }
        }
    }

    public static int getGainDb() {
        ensureLoaded();
        return sGainDb;
    }

    public static String getGainKey() {
        return Integer.toString(getGainDb());
    }

    public static void setGainFromKey(String key) {
        if (key == null) {
            setGainDb(GAIN_OFF);
            return;
        }
        int db = GAIN_OFF;
        try {
            db = Integer.parseInt(key.trim());
        } catch (NumberFormatException ignored) {
        }
        setGainDb(db);
    }

    public static void setGainDb(int db) {
        final int clean = sanitizeDb(db);
        sGainDb = clean;
        sLoaded = true;
        if (clean == GAIN_OFF) {
            sMediaEnv[0] = 1.0f;
            sGuidanceEnv[0] = 1.0f;
        }
        final Context ctx = resolveAppContext();
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
                sp.edit().putInt(KEY_GAIN_DB, clean).apply();
            } catch (Throwable t) {
                Log.w(TAG, "save pref failed", t);
            }
            final String label = clean == GAIN_OFF
                    ? "Bù âm lượng xe: Tắt (0 dB)"
                    : ("Bù âm lượng xe: +" + clean + " dB");
            new Handler(Looper.getMainLooper()).post(() -> {
                try {
                    Toast.makeText(ctx, label, Toast.LENGTH_SHORT).show();
                } catch (Throwable ignored) {
                }
            });
        }
    }

    public static List<Pair<String, String>> buildOptions() {
        return Arrays.asList(
                new Pair<>("0", "Tắt"),
                new Pair<>("3", "+3 dB"),
                new Pair<>("6", "+6 dB")
        );
    }

    private static int classifyChannel(Object channel) {
        if (channel == null) {
            return 0;
        }
        if (channel == sLastChannel) {
            return sLastStreamKind;
        }
        int kind = 0;
        try {
            Method m = channel.getClass().getMethod("getStreamType");
            Object st = m.invoke(channel);
            if (st != null) {
                String name = st.toString();
                if ("AUDIO_STREAM_MEDIA".equals(name)) {
                    kind = 1;
                } else if ("AUDIO_STREAM_GUIDANCE".equals(name)) {
                    kind = 2;
                }
                // AUDIO_STREAM_TELEPHONY, AUDIO_STREAM_SYSTEM -> skip (kind=0)
            }
        } catch (Throwable t) {
            Log.w(TAG, "classifyChannel failed", t);
            kind = 0;
        }
        sLastChannel = channel;
        sLastStreamKind = kind;
        return kind;
    }

    /**
     * Hot-path hook called from CarAudioOut.loop() on non-silent PCM-16 LE chunks.
     */
    public static void apply(byte[] buf, int offset, int length, Object channel) {
        if (buf == null || length < 2 || offset < 0 || offset + length > buf.length) {
            return;
        }
        int kind = classifyChannel(channel);
        if (kind == 0) {
            return;
        }
        if (kind == 2 && VauPlayNavDataStore.isVoiceMutedFast()) {
            Arrays.fill(buf, offset, offset + length, (byte) 0);
            return;
        }
        int volPct = getCarVolumePct();
        int db = getGainDb();
        if (volPct >= 100 && db == GAIN_OFF) {
            return;
        }
        if (volPct <= 0) {
            Arrays.fill(buf, offset, offset + length, (byte) 0);
            return;
        }
        float[] state = (kind == 2) ? sGuidanceEnv : sMediaEnv;
        processBufferWithVolume(buf, offset, length, db, volPct / 100.0f, state);
    }

    public static float processBuffer(byte[] buf, int offset, int length, int targetDb, float[] state) {
        return processBufferWithVolume(buf, offset, length, targetDb, 1.0f, state);
    }

    public static float processBufferWithVolume(byte[] buf, int offset, int length, int targetDb, float volScale, float[] state) {
        if (buf == null || length < 2 || offset < 0 || offset + length > buf.length) {
            return 1.0f;
        }
        if (volScale <= 0.0f) {
            Arrays.fill(buf, offset, offset + length, (byte) 0);
            return 0.0f;
        }
        int cleanDb = sanitizeDb(targetDb);
        float cleanVol = Math.max(0.0f, Math.min(1.0f, volScale));
        if (cleanDb == GAIN_OFF) {
            if (state != null && state.length > 0) {
                state[0] = 1.0f;
            }
            if (cleanVol >= 0.999f) {
                return 1.0f;
            }
            int end = offset + (length & ~1);
            for (int i = offset; i < end; i += 2) {
                short s = (short) ((buf[i] & 0xFF) | (buf[i + 1] << 8));
                int out = Math.round(s * cleanVol);
                if (out > 32767) out = 32767;
                else if (out < -32768) out = -32768;
                buf[i] = (byte) (out & 0xFF);
                buf[i + 1] = (byte) ((out >> 8) & 0xFF);
            }
            return cleanVol;
        }

        int end = offset + (length & ~1);
        int peak = 0;
        for (int i = offset; i < end; i += 2) {
            int s = (short) ((buf[i] & 0xFF) | (buf[i + 1] << 8));
            int a = s < 0 ? -s : s;
            if (a > peak) {
                peak = a;
            }
        }

        float target = targetLinear(cleanDb);
        float maxSafe = peak > 0 ? HEADROOM / (float) peak : target;
        if (maxSafe < 1.0f) {
            maxSafe = 1.0f;
        }
        float desired = Math.min(target, maxSafe);

        float prev = (state != null && state.length > 0 && state[0] >= 1.0f) ? state[0] : 1.0f;
        float gain;
        if (desired < prev) {
            gain = desired; // instant duck when input grows loud
        } else {
            gain = prev + (desired - prev) * RELEASE_ALPHA;
        }
        if (gain < 1.0f) {
            gain = 1.0f;
        } else if (gain > target) {
            gain = target;
        }
        if (state != null && state.length > 0) {
            state[0] = gain;
        }

        float effGain = gain * cleanVol;
        for (int i = offset; i < end; i += 2) {
            short s = (short) ((buf[i] & 0xFF) | (buf[i + 1] << 8));
            float x = s * effGain;
            float ax = x < 0.0f ? -x : x;
            if (ax > SOFT_KNEE) {
                float excess = ax - SOFT_KNEE;
                float limited = SOFT_KNEE + (KNEE_RANGE * excess) / (KNEE_RANGE + excess);
                x = x < 0.0f ? -limited : limited;
            }
            int out = Math.round(x);
            if (out > 32767) {
                out = 32767;
            } else if (out < -32768) {
                out = -32768;
            }
            buf[i] = (byte) (out & 0xFF);
            buf[i + 1] = (byte) ((out >> 8) & 0xFF);
        }
        return effGain;
    }
}
