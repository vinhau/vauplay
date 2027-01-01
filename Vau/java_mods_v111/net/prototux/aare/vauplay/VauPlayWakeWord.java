package net.prototux.aare.vauplay;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.media.AudioManager;
import android.media.ToneGenerator;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Log;

import net.prototux.aare.DiagLog;
import net.prototux.aare.host.CarRuntime;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * Hands-free wake-word listener for "Hi Vau", "Hey Vau", "Oke Vau", and "Oke Google".
 * Runs passively while CarRuntime is active, pauses cleanly while CarVoice or a call is active,
 * and launches CarRuntime.assistant() (or executes trailing one-shot commands directly).
 */
public final class VauPlayWakeWord {
    private static final String TAG = "VauPlayWake";
    private static final String PERM_RECORD_AUDIO = "android.permission.RECORD_AUDIO";

    private static final Handler sMain = new Handler(Looper.getMainLooper());

    private static volatile Context sAppCtx;
    private static volatile CarRuntime sRuntime;
    private static volatile boolean sRunning = false;
    private static volatile boolean sAssistantActive = false;
    private static volatile boolean sOnDeviceFailed = false;
    private static volatile boolean sUsingOnDevice = false;
    private static volatile SpeechRecognizer sRecognizer;
    private static volatile long sBackoffMs = 400L;
    private static volatile long sLastTriggerMs = 0L;
    private static volatile String sPendingCommandText = null;
    private static volatile boolean sPendingTriggered = false;

    private static final String[] RAW_HINTS = new String[]{
            "hây vâu", "hi vâu", "hey vâu",
            "oke vâu", "ok vâu", "ô kê vâu",
            "oke google", "ok google", "ô kê google", "okay google"
    };

    private static final String[] FOLDED_WAKES = new String[]{
            "hi vau", "hey vau",
            "oke vau", "ok vau", "o ke vau", "okay vau",
            "ok google", "oke google", "o ke google", "okay google"
    };

    private static final Runnable sStartRunnable = new Runnable() {
        @Override
        public void run() {
            beginListeningOnMain();
        }
    };

    private static final Runnable sPendingFlushRunnable = new Runnable() {
        @Override
        public void run() {
            flushPendingWake();
        }
    };

    private VauPlayWakeWord() {
    }

    public static void start(Context ctx, CarRuntime runtime) {
        if (ctx != null) {
            sAppCtx = ctx.getApplicationContext();
        }
        if (runtime != null) {
            sRuntime = runtime;
        }
        sRunning = true;
        sAssistantActive = false;
        sBackoffMs = 400L;
        sPendingTriggered = false;
        sPendingCommandText = null;
        try {
            DiagLog.INSTANCE.add("wake: armed (Hi Vau / Hey Vau / Oke Vau / Oke Google)");
        } catch (Throwable ignored) {
        }
        scheduleStart(1200L);
    }

    public static void stop(final CarRuntime runtime) {
        if (runtime != null && sRuntime != null && sRuntime != runtime) {
            return;
        }
        sRunning = false;
        sRuntime = null;
        sPendingTriggered = false;
        sPendingCommandText = null;
        sMain.removeCallbacks(sStartRunnable);
        sMain.removeCallbacks(sPendingFlushRunnable);
        runOnMain(new Runnable() {
            @Override
            public void run() {
                destroyRecognizerOnMain();
            }
        });
    }

    public static void onAssistantActive(final boolean active) {
        sAssistantActive = active;
        if (active) {
            sPendingTriggered = false;
            sPendingCommandText = null;
            sMain.removeCallbacks(sStartRunnable);
            sMain.removeCallbacks(sPendingFlushRunnable);
            if (Looper.myLooper() == Looper.getMainLooper()) {
                destroyRecognizerOnMain();
            } else {
                sMain.post(new Runnable() {
                    @Override
                    public void run() {
                        destroyRecognizerOnMain();
                    }
                });
            }
        } else {
            if (sRunning) {
                sBackoffMs = 1200L;
                scheduleStart(3000L);
            }
        }
    }

    private static void runOnMain(Runnable r) {
        if (Looper.myLooper() == Looper.getMainLooper()) {
            r.run();
        } else {
            sMain.post(r);
        }
    }

    private static void scheduleStart(long delayMs) {
        sMain.removeCallbacks(sStartRunnable);
        if (!sRunning || sAssistantActive) {
            return;
        }
        sMain.postDelayed(sStartRunnable, Math.max(150L, delayMs));
    }

    private static void destroyRecognizerOnMain() {
        SpeechRecognizer rec = sRecognizer;
        sRecognizer = null;
        sUsingOnDevice = false;
        if (rec != null) {
            try {
                rec.cancel();
            } catch (Throwable ignored) {
            }
            try {
                rec.destroy();
            } catch (Throwable ignored) {
            }
        }
    }

    private static boolean hasMicPermission(Context ctx) {
        if (ctx == null) return false;
        if (Build.VERSION.SDK_INT < 23) return true;
        try {
            return ctx.checkSelfPermission(PERM_RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static boolean isCallAudioActive(Context ctx) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am != null) {
                int mode = am.getMode();
                return mode == AudioManager.MODE_IN_CALL
                        || mode == AudioManager.MODE_IN_COMMUNICATION
                        || mode == AudioManager.MODE_RINGTONE;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    private static ComponentName findRecognitionComponent(Context ctx) {
        try {
            PackageManager pm = ctx.getPackageManager();
            List<ResolveInfo> services = pm.queryIntentServices(new Intent("android.speech.RecognitionService"), 0);
            if (services == null || services.isEmpty()) return null;
            ComponentName first = null;
            ComponentName googleTts = null;
            for (ResolveInfo ri : services) {
                if (ri.serviceInfo == null) continue;
                ComponentName cn = new ComponentName(ri.serviceInfo.packageName, ri.serviceInfo.name);
                if (first == null) first = cn;
                if ("com.google.android.googlequicksearchbox".equals(ri.serviceInfo.packageName)) {
                    return cn;
                }
                if (googleTts == null && "com.google.android.tts".equals(ri.serviceInfo.packageName)) {
                    googleTts = cn;
                }
            }
            return googleTts != null ? googleTts : first;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static void beginListeningOnMain() {
        if (!sRunning || sAssistantActive || sRuntime == null) {
            return;
        }
        Context ctx = sAppCtx;
        if (ctx == null) return;

        if (!hasMicPermission(ctx)) {
            scheduleStart(3500L);
            return;
        }
        if (isCallAudioActive(ctx)) {
            scheduleStart(3000L);
            return;
        }

        destroyRecognizerOnMain();

        SpeechRecognizer rec = null;
        boolean onDevice = false;
        try {
            if (Build.VERSION.SDK_INT >= 31 && !sOnDeviceFailed && SpeechRecognizer.isOnDeviceRecognitionAvailable(ctx)) {
                rec = SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx);
                onDevice = true;
            }
        } catch (Throwable ignored) {
            rec = null;
            onDevice = false;
        }

        if (rec == null) {
            try {
                if (SpeechRecognizer.isRecognitionAvailable(ctx)) {
                    rec = SpeechRecognizer.createSpeechRecognizer(ctx);
                } else {
                    ComponentName cn = findRecognitionComponent(ctx);
                    if (cn != null) {
                        rec = SpeechRecognizer.createSpeechRecognizer(ctx, cn);
                    }
                }
            } catch (Throwable t) {
                Log.w(TAG, "createSpeechRecognizer failed: " + t);
                rec = null;
            }
        }

        if (rec == null) {
            scheduleStart(5000L);
            return;
        }

        sUsingOnDevice = onDevice;
        sRecognizer = rec;
        rec.setRecognitionListener(new WakeRecognitionListener());

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "vi-VN");
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "vi-VN");
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 5);
        intent.putExtra("android.speech.extras.SPEECH_INPUT_MINIMUM_LENGTH_MILLIS", 10000L);
        intent.putExtra("android.speech.extras.SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS", 2000L);
        intent.putExtra("android.speech.extras.SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS", 1500L);

        try {
            rec.startListening(intent);
        } catch (Throwable t) {
            Log.w(TAG, "startListening failed: " + t);
            destroyRecognizerOnMain();
            long next = Math.min(8000L, Math.max(1000L, sBackoffMs * 2L));
            sBackoffMs = next;
            scheduleStart(next);
        }
    }

    private static final class WakeRecognitionListener implements RecognitionListener {
        @Override
        public void onReadyForSpeech(Bundle params) {
            sBackoffMs = 400L;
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
        public void onPartialResults(Bundle partialResults) {
            // Ignored to prevent false triggers from partial/noisy speech or music
        }

        @Override
        public void onResults(Bundle results) {
            if (!sRunning || sAssistantActive) return;
            ArrayList<String> list = results != null
                    ? results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    : null;
            if (handleCandidates(list, false)) {
                return;
            }
            destroyRecognizerOnMain();
            sBackoffMs = 1200L;
            scheduleStart(1200L);
        }

        @Override
        public void onError(int error) {
            if (!sRunning || sAssistantActive) return;
            if (sPendingTriggered) {
                sMain.removeCallbacks(sPendingFlushRunnable);
                flushPendingWake();
                return;
            }
            boolean wasOnDevice = sUsingOnDevice;
            destroyRecognizerOnMain();

            if (wasOnDevice && (error == 12 || error == 13 || error == 5 || error == 10 || error == 11)) {
                sOnDeviceFailed = true;
                sBackoffMs = 400L;
                scheduleStart(350L);
                return;
            }

            if (error == SpeechRecognizer.ERROR_NO_MATCH || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
                sBackoffMs = 1200L;
                scheduleStart(1200L);
                return;
            }

            if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY || error == SpeechRecognizer.ERROR_AUDIO) {
                sBackoffMs = 1200L;
                scheduleStart(1200L);
                return;
            }

            if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                scheduleStart(5000L);
                return;
            }

            long next = Math.min(8000L, Math.max(1200L, sBackoffMs * 2L));
            sBackoffMs = next;
            scheduleStart(next);
        }

        @Override
        public void onEvent(int eventType, Bundle params) {
        }
    }

    private static boolean handleCandidates(List<String> list, boolean isPartial) {
        if (list == null || list.isEmpty()) return false;
        long now = SystemClock.elapsedRealtime();
        if (!sPendingTriggered && (now - sLastTriggerMs) < 5000L) {
            return false;
        }

        for (String item : list) {
            if (item == null || item.trim().isEmpty()) continue;
            String remainder = extractAfterWake(item);
            if (remainder != null) {
                sPendingCommandText = remainder;
                if (isPartial) {
                    if (!sPendingTriggered) {
                        sPendingTriggered = true;
                        sMain.removeCallbacks(sPendingFlushRunnable);
                        sMain.postDelayed(sPendingFlushRunnable, 650L);
                    } else if (remainder.length() >= 4) {
                        sMain.removeCallbacks(sPendingFlushRunnable);
                        sMain.postDelayed(sPendingFlushRunnable, 550L);
                    }
                } else {
                    sMain.removeCallbacks(sPendingFlushRunnable);
                    sPendingTriggered = true;
                    flushPendingWake();
                }
                return true;
            }
        }
        return false;
    }

    private static void flushPendingWake() {
        if (!sRunning || sAssistantActive) {
            sPendingTriggered = false;
            sPendingCommandText = null;
            return;
        }
        long now = SystemClock.elapsedRealtime();
        if ((now - sLastTriggerMs) < 5000L) {
            sPendingTriggered = false;
            sPendingCommandText = null;
            return;
        }
        sLastTriggerMs = now;
        final String cmd = sPendingCommandText != null ? sPendingCommandText.trim() : "";
        sPendingTriggered = false;
        sPendingCommandText = null;

        destroyRecognizerOnMain();

        final CarRuntime rt = sRuntime;
        if (rt == null) return;

        Log.i(TAG, "Wake word detected! trailingCmd='" + cmd + "'");
        try {
            DiagLog.INSTANCE.add("wake: triggered" + (cmd.isEmpty() ? "" : " -> " + cmd));
        } catch (Throwable ignored) {
        }

        playWakeChime();

        if (cmd.length() >= 3) {
            sAssistantActive = true;
            sMain.postDelayed(new Runnable() {
                @Override
                public void run() {
                    try {
                        rt.wakeCommand(cmd);
                    } catch (Throwable t) {
                        Log.w(TAG, "wakeCommand failed: " + t);
                        sAssistantActive = false;
                        scheduleStart(1200L);
                    }
                }
            }, 120L);
        } else {
            sAssistantActive = true;
            sMain.postDelayed(new Runnable() {
                @Override
                public void run() {
                    try {
                        rt.assistant();
                    } catch (Throwable t) {
                        Log.w(TAG, "assistant() failed: " + t);
                        sAssistantActive = false;
                        scheduleStart(1200L);
                    }
                }
            }, 140L);
        }
    }

    private static void playWakeChime() {
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                ToneGenerator tg = null;
                try {
                    tg = new ToneGenerator(AudioManager.STREAM_MUSIC, 65);
                    tg.startTone(ToneGenerator.TONE_PROP_BEEP, 130);
                    Thread.sleep(160L);
                } catch (Throwable ignored) {
                } finally {
                    if (tg != null) {
                        try {
                            tg.release();
                        } catch (Throwable ignored) {
                        }
                    }
                }
            }
        }, "VauWakeChime");
        t.setDaemon(true);
        t.start();
    }

    /**
     * Returns empty string "" if only wake word is present, non-empty trailing command
     * if command follows the wake phrase, or null if no wake phrase was matched.
     */
    public static String extractAfterWake(String raw) {
        if (raw == null) return null;
        String lowerRaw = raw.toLowerCase(Locale.ROOT).trim();
        if (lowerRaw.isEmpty()) return null;

        // First check raw diacritic hints strictly at the start of the phrase
        for (String hint : RAW_HINTS) {
            int pos = findWordPhrase(lowerRaw, hint);
            if (pos == 0) {
                int end = pos + hint.length();
                return lowerRaw.substring(end).trim();
            }
        }

        // Next fold Vietnamese accents to ASCII and match strictly at the start
        String folded = foldVietnamese(lowerRaw);
        for (String wake : FOLDED_WAKES) {
            int pos = findWordPhrase(folded, wake);
            if (pos == 0) {
                // Match exact word index using identical alphanumeric+Vietnamese tokenization on raw
                String prefixFolded = folded.substring(0, pos + wake.length()).trim();
                int wordCount = prefixFolded.isEmpty() ? 0 : prefixFolded.split(" ").length;
                String trimmedRaw = raw.trim();
                int idx = findRawCharAfterWords(trimmedRaw, wordCount);
                if (idx >= trimmedRaw.length()) {
                    return "";
                }
                return trimmedRaw.substring(idx).replaceFirst("^[\\s,!?;:.\\-]+", "").trim();
            }
        }
        return null;
    }

    private static int findRawCharAfterWords(String raw, int wordCount) {
        if (wordCount <= 0) return 0;
        int n = raw.length();
        int i = 0;
        int words = 0;
        boolean inWord = false;
        while (i < n) {
            char c = foldChar(Character.toLowerCase(raw.charAt(i)));
            boolean isAlnum = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
            if (isAlnum) {
                if (!inWord) {
                    inWord = true;
                }
            } else {
                if (inWord) {
                    words++;
                    inWord = false;
                    if (words >= wordCount) {
                        return i;
                    }
                }
            }
            i++;
        }
        if (inWord) {
            words++;
            if (words >= wordCount) {
                return n;
            }
        }
        return n;
    }

    private static int findWordPhrase(String haystack, String needle) {
        if (haystack.equals(needle)) return 0;
        if (haystack.startsWith(needle + " ")) return 0;
        int idx = haystack.indexOf(" " + needle);
        while (idx >= 0) {
            int start = idx + 1;
            int end = start + needle.length();
            if (end == haystack.length() || haystack.charAt(end) == ' ') {
                return start;
            }
            idx = haystack.indexOf(" " + needle, start);
        }
        return -1;
    }

    private static String foldVietnamese(String s) {
        StringBuilder out = new StringBuilder(s.length());
        boolean prevSpace = true;
        for (int i = 0; i < s.length(); i++) {
            char c = foldChar(s.charAt(i));
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
                out.append(c);
                prevSpace = false;
            } else {
                if (!prevSpace) {
                    out.append(' ');
                    prevSpace = true;
                }
            }
        }
        return out.toString().trim();
    }

    private static char foldChar(char c) {
        switch (c) {
            case 'à': case 'á': case 'ạ': case 'ả': case 'ã':
            case 'â': case 'ầ': case 'ấ': case 'ậ': case 'ẩ': case 'ẫ':
            case 'ă': case 'ằ': case 'ắ': case 'ặ': case 'ẳ': case 'ẵ':
                return 'a';
            case 'è': case 'é': case 'ẹ': case 'ẻ': case 'ẽ':
            case 'ê': case 'ề': case 'ế': case 'ệ': case 'ể': case 'ễ':
                return 'e';
            case 'ì': case 'í': case 'ị': case 'ỉ': case 'ĩ':
                return 'i';
            case 'ò': case 'ó': case 'ọ': case 'ỏ': case 'õ':
            case 'ô': case 'ồ': case 'ố': case 'ộ': case 'ổ': case 'ỗ':
            case 'ơ': case 'ờ': case 'ớ': case 'ợ': case 'ở': case 'ỡ':
                return 'o';
            case 'ù': case 'ú': case 'ụ': case 'ủ': case 'ũ':
            case 'ư': case 'ừ': case 'ứ': case 'ự': case 'ử': case 'ữ':
                return 'u';
            case 'ỳ': case 'ý': case 'ỵ': case 'ỷ': case 'ỹ':
                return 'y';
            case 'đ':
                return 'd';
            default:
                return c;
        }
    }
}
