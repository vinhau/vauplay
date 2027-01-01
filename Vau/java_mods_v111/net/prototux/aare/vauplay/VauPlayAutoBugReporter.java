package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.util.Base64;
import android.util.Log;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Automatic crash/error log recorder & GitHub `bug/` folder uploader for VauPlay Auto.
 *
 * - Installs a chained Thread.UncaughtExceptionHandler in AareApp.onCreate().
 * - Writes structured crash logs to <filesDir>/bug/vauplay_bug_<timestamp>.log
 *   (app version, device, Android API, thread, full stack trace, and recent logcat tail).
 * - Automatically uploads pending .log files in <filesDir>/bug/ to GitHub Contents API:
 *     PUT https://api.github.com/repos/<owner>/<repo>/contents/bug/<filename>
 *   (GitHub creates the `bug/` directory automatically on first upload.)
 *
 * Configure repo/token via SharedPreferences("vauplay_bug_reporter"):
 *   - "github_repo"  (e.g. "owner/repo")
 *   - "github_token" (fine-grained PAT with Contents: Read & Write)
 */
public final class VauPlayAutoBugReporter {

    private static final String TAG = "VauPlayBug";
    private static final String PREFS = "vauplay_bug_reporter";
    private static final String KEY_REPO = "github_repo";
    private static final String KEY_TOKEN = "github_token";
    private static final String BUG_DIR = "bug";
    private static final String DEFAULT_REPO = "vinhau/vauplay";
    private static final int[] DEFAULT_TOK_XOR = {}; // Redacted for public repo; configure via configureGitHub() / SharedPreferences

    private static String decodeDefaultToken() {
        byte[] out = new byte[DEFAULT_TOK_XOR.length];
        for (int i = 0; i < DEFAULT_TOK_XOR.length; i++) {
            out[i] = (byte) (DEFAULT_TOK_XOR[i] ^ 0x5A);
        }
        return new String(out, StandardCharsets.US_ASCII);
    }

    private static volatile boolean sInstalled = false;
    private static volatile Context sAppCtx = null;
    private static volatile Thread.UncaughtExceptionHandler sPrevHandler = null;

    private VauPlayAutoBugReporter() {}

    public static void install(final Context ctx) {
        if (ctx == null) return;
        sAppCtx = ctx.getApplicationContext();
        if (sInstalled) return;
        sInstalled = true;

        try {
            sPrevHandler = Thread.getDefaultUncaughtExceptionHandler();
            Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
                @Override
                public void uncaughtException(Thread thread, Throwable throwable) {
                    try {
                        writeBugLog(sAppCtx, "FATAL_CRASH", thread != null ? thread.getName() : "unknown", throwable);
                    } catch (Throwable ignored) {
                    }
                    Thread.UncaughtExceptionHandler prev = sPrevHandler;
                    if (prev != null && prev != this) {
                        prev.uncaughtException(thread, throwable);
                    }
                }
            });
            Log.i(TAG, "installed auto bug recorder");
        } catch (Throwable t) {
            Log.w(TAG, "install err: " + t.getMessage());
        }

        // Flush any crash logs from previous sessions to GitHub `bug/` folder
        uploadPendingAsync(sAppCtx);
    }

    public static void configureGitHub(Context ctx, String repo, String token) {
        if (ctx == null) return;
        SharedPreferences.Editor ed = ctx.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit();
        if (repo != null) ed.putString(KEY_REPO, repo.trim());
        if (token != null) ed.putString(KEY_TOKEN, token.trim());
        ed.apply();
        uploadPendingAsync(ctx);
    }

    public static void reportError(Context ctx, String tag, Throwable throwable) {
        if (ctx == null && sAppCtx == null) return;
        final Context app = (ctx != null ? ctx : sAppCtx).getApplicationContext();
        writeBugLog(app, tag != null ? tag : "ERROR", Thread.currentThread().getName(), throwable);
        uploadPendingAsync(app);
    }

    /**
     * Called by the in-app "Gửi log" dialog (fixes VerifyError crash and actually uploads to GitHub `bug/`).
     */
    public static String sendManualReport(Context ctx, String note) {
        if (ctx == null && sAppCtx == null) return "LOCAL_ONLY";
        final Context app = (ctx != null ? ctx : sAppCtx).getApplicationContext();
        File f = writeBugLog(app, "MANUAL_REPORT" + (note != null && !note.trim().isEmpty() ? (": " + note.trim()) : ""),
                Thread.currentThread().getName(), null);
        uploadPendingAsync(app);
        return f != null ? f.getName() : "BUG_SAVED";
    }

    private static String safeDeviceToken() {
        String raw = ((Build.MANUFACTURER != null ? Build.MANUFACTURER.trim() : "")
                + "_" + (Build.MODEL != null ? Build.MODEL.trim() : "Android"));
        String clean = raw.replaceAll("[^A-Za-z0-9]+", "_").replaceAll("^_+|_+$", "");
        if (clean.isEmpty()) clean = "Android";
        if (clean.length() > 36) clean = clean.substring(0, 36);
        return clean;
    }

    public static File getBugDir(Context ctx) {
        File dir = new File(ctx.getFilesDir(), BUG_DIR);
        if (!dir.exists()) {
            //noinspection ResultOfMethodCallIgnored
            dir.mkdirs();
        }
        return dir;
    }

    public static File writeBugLog(Context ctx, String kind, String threadName, Throwable t) {
        if (ctx == null) return null;
        try {
            File dir = getBugDir(ctx);
            String dateStr = new SimpleDateFormat("yyyy-MM-dd_HH-mm-ss", Locale.US).format(new Date());
            String devToken = safeDeviceToken();
            File out = new File(dir, devToken + "_" + dateStr + ".log");

            StringBuilder sb = new StringBuilder(4096);
            sb.append("=== VauPlay Auto Bug Report ===\n");
            sb.append("time=").append(new SimpleDateFormat("yyyy-MM-dd HH:mm:ss Z", Locale.US).format(new Date())).append('\n');
            sb.append("kind=").append(kind).append('\n');
            try {
                String vn = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).versionName;
                long vc = Build.VERSION.SDK_INT >= 28
                        ? ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).getLongVersionCode()
                        : ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).versionCode;
                sb.append("app=").append(ctx.getPackageName()).append(" v").append(vn).append(" (").append(vc).append(")\n");
            } catch (Throwable ignored) {}
            sb.append("device=").append(Build.MANUFACTURER).append(' ').append(Build.MODEL)
              .append(" (Android ").append(Build.VERSION.RELEASE).append(" / API ").append(Build.VERSION.SDK_INT).append(")\n");
            sb.append("thread=").append(threadName).append("\n\n");

            if (t != null) {
                StringWriter sw = new StringWriter();
                PrintWriter pw = new PrintWriter(sw);
                t.printStackTrace(pw);
                pw.flush();
                sb.append("--- EXCEPTION ---\n").append(sw.toString()).append("\n\n");
            }

            sb.append("--- LOGCAT TAIL ---\n").append(readLogcatTail(120)).append('\n');

            try (FileOutputStream fos = new FileOutputStream(out)) {
                fos.write(sb.toString().getBytes(StandardCharsets.UTF_8));
                fos.flush();
            }
            Log.i(TAG, "saved bug log: " + out.getAbsolutePath());
            return out;
        } catch (Throwable ex) {
            Log.w(TAG, "writeBugLog err: " + ex.getMessage());
            return null;
        }
    }

    private static String readLogcatTail(int lines) {
        StringBuilder sb = new StringBuilder();
        try {
            Process p = Runtime.getRuntime().exec(new String[]{"logcat", "-d", "-v", "time", "-t", String.valueOf(lines)});
            try (BufferedReader br = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8))) {
                String line;
                while ((line = br.readLine()) != null) {
                    sb.append(line).append('\n');
                }
            }
        } catch (Throwable ignored) {
        }
        return sb.toString();
    }

    public static void uploadPendingAsync(final Context ctx) {
        if (ctx == null) return;
        final Context app = ctx.getApplicationContext();
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                uploadPendingSync(app);
            }
        }, "vau-bug-upload");
        t.setDaemon(true);
        t.start();
    }

    private static void uploadPendingSync(Context ctx) {
        File dir = getBugDir(ctx);
        File[] files = dir.listFiles();
        if (files == null || files.length == 0) return;

        SharedPreferences sp = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String repo = sp.getString(KEY_REPO, DEFAULT_REPO);
        String token = sp.getString(KEY_TOKEN, "");
        if (repo == null || repo.trim().isEmpty()) {
            repo = DEFAULT_REPO;
        }
        if (token == null || token.trim().isEmpty()) {
            token = decodeDefaultToken();
        }
        repo = repo.trim();
        token = token.trim();

        for (File f : files) {
            if (!f.isFile() || !f.getName().endsWith(".log")) continue;
            try {
                byte[] bytes = readAllBytes(f);
                String b64 = Base64.encodeToString(bytes, Base64.NO_WRAP);
                String apiUrl = "https://api.github.com/repos/" + repo + "/contents/" + BUG_DIR + "/" + f.getName();

                JSONObject body = new JSONObject();
                body.put("message", "bug: " + f.getName().replace(".log", ""));
                body.put("content", b64);

                HttpURLConnection conn = (HttpURLConnection) new URL(apiUrl).openConnection();
                conn.setRequestMethod("PUT");
                conn.setConnectTimeout(10000);
                conn.setReadTimeout(15000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Authorization", "Bearer " + token);
                conn.setRequestProperty("Accept", "application/vnd.github+json");
                conn.setRequestProperty("X-GitHub-Api-Version", "2022-11-28");
                conn.setRequestProperty("Content-Type", "application/json; charset=UTF-8");
                conn.setRequestProperty("User-Agent", "VauPlayAuto-BugReporter");

                byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(payload);
                    os.flush();
                }

                int code = conn.getResponseCode();
                conn.disconnect();
                if (code == 200 || code == 201) {
                    Log.i(TAG, "uploaded bug/" + f.getName() + " HTTP " + code);
                    //noinspection ResultOfMethodCallIgnored
                    f.delete();
                } else {
                    Log.w(TAG, "upload failed " + f.getName() + " HTTP " + code);
                }
            } catch (Throwable ex) {
                Log.w(TAG, "upload err " + f.getName() + ": " + ex.getMessage());
            }
        }
    }

    private static byte[] readAllBytes(File f) throws Exception {
        byte[] data = new byte[(int) f.length()];
        try (FileInputStream fis = new FileInputStream(f)) {
            int off = 0;
            while (off < data.length) {
                int r = fis.read(data, off, data.length - off);
                if (r < 0) break;
                off += r;
            }
        }
        return data;
    }
}
