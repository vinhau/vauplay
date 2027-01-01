package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioManager;
import android.net.Uri;
import android.speech.RecognizerIntent;

import java.text.Normalizer;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * Fast, snappy Vietnamese voice assistant helper for VauPlay Auto v1.4.1.
 * - Tightens SpeechRecognizer silence timeouts (700ms/500ms/300ms) instead of 3-5s default wait.
 * - Handles instant offline commands (YouTube circle/fullscreen/close, speed/limit readout,
 *   time/date, volume, dock toggle, direct Waze nav) directly in onResults without coroutine lag.
 * - Passive wake-word auto-start stays OFF.
 */
public final class VauPlayVoiceFast {
    private static final String[] YOUTUBE_CANDIDATES = {
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube",
            "com.google.android.youtube"
    };

    private VauPlayVoiceFast() {
    }

    /**
     * Applies low-latency recognition extras right before startListening().
     */
    public static void applyFastExtras(Intent intent) {
        if (intent == null) return;
        try {
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 700L);
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 500L);
            intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 300L);
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, false);
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        } catch (Throwable ignored) {
        }
    }

    /**
     * Tries every recognition hypothesis for an instant command.
     * Returns short Vietnamese confirmation text if handled, or null to let CarVoice handle normally.
     */
    public static String tryInstantActionList(Context ctx, List<String> candidates) {
        if (candidates == null || candidates.isEmpty()) return null;
        for (String raw : candidates) {
            String reply = tryInstantAction(ctx, raw);
            if (reply != null) return reply;
        }
        return null;
    }

    public static String tryInstantAction(Context ctx, String rawText) {
        if (rawText == null) return null;
        String q = normalize(rawText);
        if (q.isEmpty()) return null;

        // 0) Split-screen shortcut
        if (containsAny(q, "chia doi man hinh", "chia man hinh", "chia doi", "che do chia", "mo chia man hinh")) {
            if (VauPlayLuxAiOrb.invokeCarAction("openSplitKeepLayout")) {
                return "Đã chia đôi màn hình";
            }
        }

        // 1) YouTube / Music commands (MUST run before generic "tim ..." navigation!)
        if (containsAny(q, "tat youtube", "dong youtube", "thoat youtube", "tat ytb", "dong ytb", "tat morphe")) {
            VauPlayLuxAiOrb.invokeCarAction("openNavFullScreen");
            return "Đã quay lại bản đồ";
        }
        if (equalsAny(q, "mo youtube", "mo ytb", "mo youtube morphe", "mo yt morphe", "mo morphe", "youtube", "youtube morphe")) {
            String yt = findYoutubePkg(ctx);
            if (yt != null) {
                VauPlayLuxAiOrb.openAppOnCarCanvas(yt);
                return yt.contains("morphe") ? "Đang mở YT Morphe" : "Đang mở YouTube";
            }
            return "Chưa cài YouTube";
        }
        String song = extractMusicQuery(q);
        if (song != null) {
            String ytName = VauPlayLuxAiOrb.launchYoutubeSearch(ctx, song);
            if (ytName != null) {
                return "Mở nhạc " + ytName + ": " + song;
            }
            return "Chưa cài YouTube";
        }

        // 2) Live speed & Waze Mod speed-limit readout
        if (containsAny(q, "toc do bao nhieu", "dang chay bao nhieu", "gioi han toc do", "bien bao toc do", "toc do toi da", "may cay so")) {
            Integer spd = VauPlayWazeSpeedBridge.getLastSpeedKmh();
            Integer lim = VauPlayWazeSpeedBridge.getLastLimitKmh();
            if (spd != null && lim != null) {
                return spd + " km/h · Giới hạn " + lim + " km/h";
            }
            if (lim != null) {
                return "Giới hạn hiện tại: " + lim + " km/h";
            }
            if (spd != null) {
                return "Đang chạy " + spd + " km/h · Chưa có biển giới hạn";
            }
            return "Chưa có dữ liệu tốc độ từ Waze";
        }

        // 3) Quick time / date readout
        if (containsAny(q, "may gio", "gio may", "xem gio", "bay gio la may gio")) {
            String t = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date());
            return "Bây giờ là " + t;
        }
        if (containsAny(q, "hom nay ngay may", "ngay may roi", "thu may hom nay", "ngay bao nhieu")) {
            String d = new SimpleDateFormat("EEEE, dd/MM/yyyy", new Locale("vi", "VN")).format(new Date());
            return "Hôm nay là " + d;
        }

        // 4) Volume instant controls
        if (ctx != null) {
            if (containsAny(q, "tang am luong", "tang am", "to len", "mo to len", "nhac to len")) {
                adjustMusicVolume(ctx, AudioManager.ADJUST_RAISE, 2);
                return "Đã tăng âm lượng";
            }
            if (containsAny(q, "giam am luong", "giam am", "nho lai", "nho xuong", "nhac nho lai")) {
                adjustMusicVolume(ctx, AudioManager.ADJUST_LOWER, 2);
                return "Đã giảm âm lượng";
            }
            if (containsAny(q, "tat tieng", "tat am thanh", "im lang", "mute")) {
                adjustMusicVolume(ctx, AudioManager.ADJUST_MUTE, 1);
                return "Đã tắt tiếng";
            }
            if (containsAny(q, "bat tieng", "bat am thanh", "unmute")) {
                adjustMusicVolume(ctx, AudioManager.ADJUST_UNMUTE, 1);
                return "Đã bật tiếng";
            }
        }

        // 5) Dock quick show/hide
        if (containsAny(q, "an thanh dock", "an dock", "giau dock")) {
            VauPlayVip3State.setDockVisible(false);
            return "Đã ẩn thanh dock";
        }
        if (containsAny(q, "hien thanh dock", "hien dock", "mo dock")) {
            VauPlayVip3State.setDockVisible(true);
            return "Đã hiện thanh dock";
        }

        // 6) Navigation shortcut: Google Maps FIRST -> fallback Waze / Waze Mod
        if (ctx != null) {
            String dest = extractDestination(q);
            if (dest != null && !dest.isEmpty()) {
                String navApp = VauPlayLuxAiOrb.launchNavigationGoogleMapsFirst(ctx, dest);
                if (navApp != null) {
                    return "Dẫn đường " + navApp + ": " + dest;
                }
            }
        }

        return null;
    }

    private static String extractMusicQuery(String q) {
        String[] prefixes = {
                "mo nhac ", "tim nhac ", "phat nhac ", "nghe nhac ",
                "mo bai hat ", "tim bai hat ", "phat bai hat ", "nghe bai hat ", "hat bai ",
                "mo bai ", "tim bai ", "phat bai ", "nghe bai ",
                "mo youtube ", "tim youtube ", "tim tren youtube ",
                "mo ytb ", "tim ytb ", "mo morphe ", "tim morphe ",
                "nghe ", "phat "
        };
        for (String p : prefixes) {
            if (q.startsWith(p)) {
                String rest = q.substring(p.length()).trim();
                if (rest.length() >= 2) return rest;
            }
        }
        return null;
    }

    private static String extractDestination(String q) {
        String[] prefixes = {
                "chi duong den ", "chi duong toi ", "chi duong ve ", "chi duong di ", "chi duong ",
                "dan duong den ", "dan duong toi ", "dan duong ve ", "dan duong di ", "dan duong ",
                "tim duong den ", "tim duong toi ", "tim duong ve ", "tim duong di ", "tim duong ",
                "tim cho toi ", "tim dia diem ", "tim kiem ", "tim ",
                "di den ", "di toi ", "duong den ", "duong toi ", "waze den ", "waze toi "
        };
        for (String p : prefixes) {
            if (q.startsWith(p)) {
                String rest = q.substring(p.length()).trim();
                if (rest.length() >= 2) return rest;
            }
        }
        return null;
    }

    private static boolean launchWazeNavigation(Context ctx, String dest) {
        try {
            String uri = "waze://?q=" + Uri.encode(dest) + "&navigate=yes";
            Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(uri));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            String pkg = findPreferredWaze(ctx);
            if (pkg != null) i.setPackage(pkg);
            ctx.startActivity(i);
            return true;
        } catch (Throwable ignored) {
            try {
                String geo = "geo:0,0?q=" + Uri.encode(dest);
                Intent g = new Intent(Intent.ACTION_VIEW, Uri.parse(geo));
                g.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(g);
                return true;
            } catch (Throwable ignored2) {
                return false;
            }
        }
    }

    private static String findPreferredWaze(Context ctx) {
        String[] pkgs = {
                "com.chisadin.linhtinh",
                "com.chisadin.wazemod",
                "com.waze"
        };
        PackageManager pm = ctx.getPackageManager();
        if (pm == null) return null;
        for (String p : pkgs) {
            try {
                pm.getPackageInfo(p, 0);
                return p;
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    public static String findYoutubePkg(Context ctx) {
        if (ctx == null) return null;
        PackageManager pm = ctx.getPackageManager();
        if (pm == null) return null;
        for (String p : YOUTUBE_CANDIDATES) {
            try {
                pm.getPackageInfo(p, 0);
                return p;
            } catch (Throwable ignored) {
            }
        }
        return null;
    }

    private static void adjustMusicVolume(Context ctx, int direction, int steps) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            for (int i = 0; i < steps; i++) {
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC, direction, 0);
            }
        } catch (Throwable ignored) {
        }
    }

    public static String normalize(String input) {
        if (input == null) return "";
        String lower = input.toLowerCase(Locale.ROOT).trim();
        String nfd = Normalizer.normalize(lower, Normalizer.Form.NFD);
        String stripped = nfd.replaceAll("\\p{InCombiningDiacriticalMarks}+", "")
                .replace('\u0111', 'd')
                .replaceAll("[^a-z0-9\\s]", " ")
                .replaceAll("\\s+", " ")
                .trim();
        return stripped;
    }

    private static boolean containsAny(String hay, String... needles) {
        for (String n : needles) {
            if (hay.contains(n)) return true;
        }
        return false;
    }

    private static boolean equalsAny(String hay, String... needles) {
        for (String n : needles) {
            if (hay.equals(n)) return true;
        }
        return false;
    }
}
