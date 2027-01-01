package net.prototux.aare.vauplay;

import android.app.Application;
import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;

/**
 * Plays greeting ("Chào lên xe") and arrival ("Chào xuống xe") voices cleanly over STREAM_MUSIC / USAGE_MEDIA
 * so Android 14/15 phones and head-unit audio routes always output audible sound.
 */
public final class VauPlayPassengerVoice {
    private static final String TAG = "VauPlayPassengerVoice";
    private static final Object LOCK = new Object();
    private static MediaPlayer sPlayer;
    private static boolean sPlayingArrival;
    private static int sGeneration;

    private VauPlayPassengerVoice() {
    }

    private static Context resolveAppContext() {
        Context ctx = VauPlayVip3State.getAppContext();
        if (ctx != null) return ctx;
        try {
            Object app = Class.forName("android.app.ActivityThread")
                    .getMethod("currentApplication")
                    .invoke(null);
            if (app instanceof Application) {
                return (Application) app;
            }
        } catch (Throwable t) {
            Log.w(TAG, "currentApplication failed", t);
        }
        return null;
    }

    private static void safeRelease(MediaPlayer mp) {
        if (mp == null) return;
        try {
            if (mp.isPlaying()) mp.stop();
        } catch (Throwable ignored) {
        }
        try {
            mp.release();
        } catch (Throwable ignored) {
        }
    }

    private static void toast(final Context ctx, final String msg) {
        if (ctx == null || msg == null) return;
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override
            public void run() {
                try {
                    Toast.makeText(ctx, msg, Toast.LENGTH_SHORT).show();
                } catch (Throwable ignored) {
                }
            }
        });
    }

    public static void playPassengerVoice(boolean arrival) {
        playPassengerVoice(resolveAppContext(), arrival);
    }

    public static void playPassengerVoice(Context context, final boolean arrival) {
        final Context ctx = context != null ? context.getApplicationContext() : resolveAppContext();
        if (ctx == null) {
            Log.w(TAG, "playPassengerVoice: null context");
            return;
        }
        final String assetName = arrival ? "passenger_arrival.mp3" : "passenger_greeting.mp3";
        final String msg = arrival ? "Đang phát: Chào xuống xe" : "Đang phát: Chào lên xe";

        final int gen;
        synchronized (LOCK) {
            MediaPlayer old = sPlayer;
            sPlayer = null;
            boolean stopSame = false;
            if (old != null) {
                try {
                    if (old.isPlaying() && sPlayingArrival == arrival) {
                        stopSame = true;
                    }
                } catch (Throwable ignored) {
                }
                safeRelease(old);
            }
            sGeneration++;
            gen = sGeneration;
            if (stopSame) {
                toast(ctx, "Đã dừng lời chào");
                return;
            }
        }

        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                AssetFileDescriptor afd = null;
                MediaPlayer mp = null;
                try {
                    AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
                    if (am != null) {
                        try {
                            am.requestAudioFocus(null, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK);
                        } catch (Throwable ignored) {
                        }
                    }
                    afd = ctx.getAssets().openFd(assetName);
                    mp = new MediaPlayer();
                    AudioAttributes attrs = new AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                            .build();
                    mp.setAudioAttributes(attrs);
                    mp.setAudioStreamType(AudioManager.STREAM_MUSIC);
                    mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                    afd.close();
                    afd = null;
                    mp.setVolume(1.0f, 1.0f);
                    final MediaPlayer created = mp;
                    mp.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
                        @Override
                        public void onCompletion(MediaPlayer m) {
                            synchronized (LOCK) {
                                if (sPlayer == created) sPlayer = null;
                            }
                            safeRelease(m);
                        }
                    });
                    mp.setOnErrorListener(new MediaPlayer.OnErrorListener() {
                        @Override
                        public boolean onError(MediaPlayer m, int what, int extra) {
                            synchronized (LOCK) {
                                if (sPlayer == created) sPlayer = null;
                            }
                            safeRelease(m);
                            return true;
                        }
                    });
                    mp.prepare();
                    synchronized (LOCK) {
                        if (sGeneration != gen) {
                            safeRelease(mp);
                            return;
                        }
                        sPlayer = mp;
                        sPlayingArrival = arrival;
                        mp.start();
                    }
                    toast(ctx, msg);
                } catch (Throwable th) {
                    Log.w(TAG, "playPassengerVoice failed: " + assetName, th);
                    synchronized (LOCK) {
                        if (sPlayer == mp) sPlayer = null;
                    }
                    safeRelease(mp);
                } finally {
                    if (afd != null) {
                        try {
                            afd.close();
                        } catch (Throwable ignored) {
                        }
                    }
                }
            }
        }, "VauPlayPassengerVoice");
        t.setDaemon(true);
        t.start();
    }
}
