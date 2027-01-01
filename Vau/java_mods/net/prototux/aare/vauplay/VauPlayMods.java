package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Notification;
import android.appwidget.AppWidgetHost;
import android.appwidget.AppWidgetHostView;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProviderInfo;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.ContextWrapper;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.text.InputFilter;
import android.text.InputType;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.service.notification.StatusBarNotification;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.widget.RemoteViews;
import android.widget.TextView;
import android.widget.Toast;

import androidx.compose.runtime.MutableState;
import androidx.compose.ui.graphics.ColorKt;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.Date;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import kotlin.Pair;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import net.prototux.aare.DiagLog;
import net.prototux.aare.Settings;
import net.prototux.aare.UpdateChecker;
import net.prototux.aare.car.VietmapSpeed;
import net.prototux.aare.ui.car.CarActions;
import net.prototux.aare.ui.car.CarAppEntry;
import net.prototux.aare.ui.car.CarUiState;
import net.prototux.aare.ui.car.VipPaintOption;
import org.json.JSONArray;
import org.json.JSONObject;

public final class VauPlayMods {
    private static final String TAG = "VauPlayMods";

    public static final String PKG_CHISADIN = "com.chisadin.linhtinh";
    public static final String PKG_WAZE = "com.waze";
    public static final String PKG_WAZEMOD_ALT = "com.chisadin.wazemod";
    public static final String WAZEMOD_URL = "https://wazemod.io.vn";
    public static final String WAZE_MARKET_URI = "market://details?id=com.waze";

    private static final String PREFS_WAZE = "vietmap_speed";
    private static final String KEY_WIDGET_ID = "widget_id";
    private static final int HOST_ID = 0x4C5843;

    private static volatile Handler mainHandler;

    private static void postMain(Runnable r) {
        Handler h = mainHandler;
        if (h == null) {
            Looper looper = Looper.getMainLooper();
            if (looper != null) {
                h = new Handler(looper);
                mainHandler = h;
            }
        }
        if (h != null) {
            h.post(r);
        } else {
            r.run();
        }
    }
    private static final Object LOCK = new Object();

    private static volatile List<VipPaintOption> cachedPaints;
    private static volatile Set<String> cachedPaintColorIds;
    private static volatile boolean logBootstrapped = false;

    private static volatile boolean wazeActive = false;
    private static volatile net.prototux.aare.launch.AppLauncher activeLauncher;
    private static volatile Context wazeAppContext;
    private static volatile AppWidgetHost wazeHost;
    private static volatile BroadcastReceiver wazeReceiver;
    private static volatile LocationListener wazeLocationListener;
    private static volatile String cachedSpeedPkg;
    private static volatile Integer lastSpeedKmh;
    private static volatile Integer lastLimitKmh;

    private static final Pattern NUM_PATTERN = Pattern.compile("\\b(\\d{2,3})\\b");
    private static final Pattern LIMIT_KEYWORD_PATTERN = Pattern.compile(
            "(?:giới\\s*hạn|tối\\s*đa|tốc\\s*độ|speed\\s*limit|max\\s*speed|limit)\\D{0,14}(\\d{2,3})",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE
    );

    private VauPlayMods() {
    }

    // -------------------------------------------------------------------------
    // 1. LOG RECORDING & EXPORT ("Ghi log & Xuất log")
    // -------------------------------------------------------------------------

    public static void ensureLogBootstrapped(Context ctx) {
        if (logBootstrapped && DiagLog.INSTANCE.getLines().getValue() != null
                && !DiagLog.INSTANCE.getLines().getValue().isEmpty()) {
            return;
        }
        logBootstrapped = true;
        try {
            List<String> lines = DiagLog.INSTANCE.getLines().getValue();
            if (lines == null || lines.isEmpty()) {
                DiagLog.INSTANCE.add("[VauPlay Auto " + net.prototux.aare.BuildConfig.VERSION_NAME + " VIP] Sẵn sàng ghi log & xuất file khi có lỗi.");
                if (ctx != null) {
                    boolean hasChisadin = isPkgInstalled(ctx, PKG_CHISADIN);
                    boolean hasWaze = isPkgInstalled(ctx, PKG_WAZE);
                    DiagLog.INSTANCE.add("[WazeMod] com.chisadin.linhtinh=" + hasChisadin + ", com.waze=" + hasWaze);
                }
            }
        } catch (Throwable ignored) {
        }
    }

    public static void exportDiagnosticLog(Context ctx, Uri uri) {
        if (ctx == null || uri == null) {
            return;
        }
        try {
            StringBuilder sb = new StringBuilder();
            String now = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date());
            sb.append("=== VauPlay Auto Diagnostic & Error Log ===\n");
            sb.append("Time: ").append(now).append('\n');
            sb.append("Package: ").append(ctx.getPackageName()).append('\n');
            sb.append("Device: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL)
                    .append(" (Android ").append(Build.VERSION.RELEASE)
                    .append(" / API ").append(Build.VERSION.SDK_INT).append(")\n");
            try {
                Settings s = new Settings(ctx);
                sb.append("Dashboard: ").append(s.getDashboardStyle())
                        .append(" | Car: ").append(s.getVipCarModel())
                        .append(" | Paint: ").append(s.getVipCarPaint())
                        .append(" | WazeModAlert: ").append(s.getVietmapBubble())
                        .append(" | VerboseLog: ").append(s.getVerboseProtocolLog())
                        .append('\n');
            } catch (Throwable ignored) {
            }
            sb.append("WazeMod packages: com.chisadin.linhtinh=").append(isPkgInstalled(ctx, PKG_CHISADIN))
                    .append(", com.waze=").append(isPkgInstalled(ctx, PKG_WAZE)).append('\n');
            sb.append("\n--- DiagLog ---\n");
            List<String> lines = DiagLog.INSTANCE.getLines().getValue();
            if (lines == null || lines.isEmpty()) {
                sb.append("(Chưa có dòng log runtime nào)\n");
            } else {
                for (String line : lines) {
                    sb.append(line).append('\n');
                }
            }

            File filesDir = ctx.getFilesDir();
            if (filesDir != null) {
                File[] files = filesDir.listFiles();
                if (files != null) {
                    for (File f : files) {
                        if (f != null && f.isFile()) {
                            String n = f.getName().toLowerCase(Locale.ROOT);
                            if ((n.contains("crash") || n.contains("error") || n.endsWith(".log"))
                                    && f.length() > 0 && f.length() <= 262144) {
                                sb.append("\n--- File: ").append(f.getName()).append(" ---\n");
                                try (FileInputStream fis = new FileInputStream(f)) {
                                    ByteArrayOutputStream bos = new ByteArrayOutputStream();
                                    byte[] buf = new byte[4096];
                                    int r;
                                    while ((r = fis.read(buf)) != -1) {
                                        bos.write(buf, 0, r);
                                    }
                                    sb.append(new String(bos.toByteArray(), StandardCharsets.UTF_8)).append('\n');
                                } catch (Throwable ignored) {
                                }
                            }
                        }
                    }
                }
            }

            byte[] outBytes = sb.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream os = ctx.getContentResolver().openOutputStream(uri)) {
                if (os != null) {
                    os.write(outBytes);
                    os.flush();
                }
            }
            postMain(() -> Toast.makeText(ctx.getApplicationContext(),
                    "Đã xuất file log thành công!", Toast.LENGTH_SHORT).show());
        } catch (Throwable t) {
            Log.e(TAG, "exportDiagnosticLog failed", t);
            postMain(() -> Toast.makeText(ctx.getApplicationContext(),
                    "Lỗi xuất file log: " + t.getMessage(), Toast.LENGTH_SHORT).show());
        }
    }

    // -------------------------------------------------------------------------
    // 2. CAR PAINT PALETTE (15 OPTIONS INCLUDING GREEN SM) & HSV RECOLORING
    // -------------------------------------------------------------------------

    private static VipPaintOption makePaint(String id, String label, long swatchArgb, long accentArgb) {
        return new VipPaintOption(id, label, ColorKt.Color(swatchArgb), ColorKt.Color(accentArgb), null);
    }

    public static List<VipPaintOption> getAllPaintOptions() {
        List<VipPaintOption> list = cachedPaints;
        if (list == null) {
            list = Collections.unmodifiableList(Arrays.asList(
                    makePaint("original", "Mặc định", 0xFFD4AF37L, 0xFFF5C451L),
                    makePaint("green_sm", "Xanh Green SM", 0xFF00B5ADL, 0xFF2CE6DCL),
                    makePaint("white", "Trắng", 0xFFF1F5F9L, 0xFFE2E8F0L),
                    makePaint("black", "Đen", 0xFF181C24L, 0xFFF5C451L),
                    makePaint("gray", "Xám / Bạc", 0xFF64748BL, 0xFF94A3B8L),
                    makePaint("red", "Đỏ", 0xFFDC2626L, 0xFFF43F5EL),
                    makePaint("blue", "Xanh dương", 0xFF0284C7L, 0xFF38BDF8L),
                    makePaint("green", "Xanh lá", 0xFF059669L, 0xFF10B981L),
                    makePaint("yellow", "Vàng", 0xFFEAB308L, 0xFFFBBF24L),
                    makePaint("orange", "Cam Thể thao", 0xFFF97316L, 0xFFFB923CL),
                    makePaint("purple", "Tím Ánh kim", 0xFF8B5CF6L, 0xFFA78BFAL),
                    makePaint("champagne", "Vàng Champagne", 0xFFD4AF37L, 0xFFFDE68AL),
                    makePaint("pink", "Hồng Rose", 0xFFEC4899L, 0xFFF472B6L),
                    makePaint("bronze", "Nâu Đồng", 0xFFB45309L, 0xFFD97706L),
                    makePaint("mint", "Xanh Ngọc Mint", 0xFF10B981L, 0xFF6EE7B7L)
            ));
            cachedPaints = list;
        }
        return list;
    }

    public static Set<String> getAllPaintColorIds() {
        Set<String> ids = cachedPaintColorIds;
        if (ids == null) {
            Set<String> s = new LinkedHashSet<>();
            for (VipPaintOption opt : getAllPaintOptions()) {
                if (!"original".equals(opt.getId())) {
                    s.add(opt.getId());
                }
            }
            ids = Collections.unmodifiableSet(s);
            cachedPaintColorIds = ids;
        }
        return ids;
    }

    public static String normalizeColorId(String raw) {
        if (raw == null) {
            return "original";
        }
        String s = raw.trim().toLowerCase(Locale.ROOT);
        switch (s) {
            case "":
            case "default":
            case "original":
                return "original";
            case "green_sm":
            case "greensm":
            case "gsm":
            case "xanh_sm":
            case "vinfast_sm":
            case "cyan":
            case "teal":
                return "green_sm";
            case "white":
            case "pearl_white":
            case "trang":
                return "white";
            case "black":
            case "obsidian_black":
            case "midnight":
            case "den":
                return "black";
            case "gray":
            case "grey":
            case "silver":
            case "xam":
            case "bac":
                return "gray";
            case "red":
            case "ruby_red":
            case "crimson":
            case "do":
                return "red";
            case "blue":
            case "ocean_blue":
            case "navy":
            case "xanh_duong":
                return "blue";
            case "green":
            case "emerald_green":
            case "xanh_la":
                return "green";
            case "yellow":
            case "gold":
            case "racing_yellow":
            case "vang":
                return "yellow";
            case "orange":
            case "sunset_orange":
            case "cam":
                return "orange";
            case "purple":
            case "violet":
            case "tim":
                return "purple";
            case "champagne":
            case "sand":
                return "champagne";
            case "pink":
            case "rose":
            case "hong":
                return "pink";
            case "bronze":
            case "brown":
            case "copper":
            case "nau":
                return "bronze";
            case "mint":
            case "aqua":
            case "ngoc":
                return "mint";
            default:
                for (VipPaintOption opt : getAllPaintOptions()) {
                    if (opt.getId().equals(s)) {
                        return s;
                    }
                }
                return "original";
        }
    }

    public static VipPaintOption vipPaintById(String id) {
        String norm = normalizeColorId(id);
        List<VipPaintOption> all = getAllPaintOptions();
        for (VipPaintOption opt : all) {
            if (opt.getId().equals(norm)) {
                return opt;
            }
        }
        return all.get(0);
    }

    public static void performQuickPaintAction(CarUiState state, CarActions actions, int delta) {
        if (state == null || actions == null) {
            return;
        }
        List<VipPaintOption> opts = getAllPaintOptions();
        int n = opts.size();
        if (n <= 1) {
            return;
        }
        String currentNorm = normalizeColorId(state.getVipCarPaint());
        int idx = 0;
        for (int i = 0; i < n; i++) {
            if (opts.get(i).getId().equals(currentNorm)) {
                idx = i;
                break;
            }
        }
        int nextIdx = ((idx + delta) % n + n) % n;
        String nextId = opts.get(nextIdx).getId();
        String model = state.getVipCarModel();
        if (model == null) {
            model = "";
        }
        actions.setVipGarage(model, nextId, null, null);
    }

    public static void performQuickPhonePaint(MutableState<String> paintState, int delta) {
        if (paintState == null) {
            return;
        }
        List<VipPaintOption> opts = getAllPaintOptions();
        int n = opts.size();
        if (n <= 1) {
            return;
        }
        String currentNorm = normalizeColorId(paintState.getValue());
        int idx = 0;
        for (int i = 0; i < n; i++) {
            if (opts.get(i).getId().equals(currentNorm)) {
                idx = i;
                break;
            }
        }
        int nextIdx = ((idx + delta) % n + n) % n;
        paintState.setValue(opts.get(nextIdx).getId());
    }

    public static Function0<Unit> makeCarPaintAction(final CarUiState state, final CarActions actions, final int delta) {
        return () -> {
            performQuickPaintAction(state, actions, delta);
            return Unit.INSTANCE;
        };
    }

    public static Function0<Unit> makePhonePaintAction(final MutableState<String> paintState, final int delta) {
        return () -> {
            performQuickPhonePaint(paintState, delta);
            return Unit.INSTANCE;
        };
    }

    public static Function0<Unit> makeInstallWazeAction(final Context ctx) {
        return () -> {
            openOrInstallWazeMod(ctx);
            return Unit.INSTANCE;
        };
    }

    public static Function0<Unit> makeSpeedAppPickerAction(final Context ctx, final MutableState<String> statusState) {
        return () -> {
            openOrInstallWazeMod(ctx, statusState);
            return Unit.INSTANCE;
        };
    }

    public static long getCurrentPaintComposeColor(String paintId) {
        int argb = getCurrentPaintSwatchArgb(paintId);
        return ColorKt.Color(argb & 0xFFFFFFFFL);
    }

    public static String getCurrentPaintLabel(String paintId) {
        return vipPaintById(paintId).getLabel();
    }

    public static int getCurrentPaintSwatchArgb(String paintId) {
        String norm = normalizeColorId(paintId);
        switch (norm) {
            case "green_sm": return 0xFF00B5AD;
            case "white": return 0xFFF1F5F9;
            case "black": return 0xFF181C24;
            case "gray": return 0xFF64748B;
            case "red": return 0xFFDC2626;
            case "blue": return 0xFF0284C7;
            case "green": return 0xFF059669;
            case "yellow": return 0xFFEAB308;
            case "orange": return 0xFFF97316;
            case "purple": return 0xFF8B5CF6;
            case "champagne": return 0xFFD4AF37;
            case "pink": return 0xFFEC4899;
            case "bronze": return 0xFFB45309;
            case "mint": return 0xFF10B981;
            default: return 0xFFD4AF37;
        }
    }

    public static Bitmap recolorCarBitmap(Bitmap src, String colorId) {
        if (src == null) {
            return null;
        }
        String norm = normalizeColorId(colorId);
        if ("original".equals(norm)) {
            return src;
        }
        int w = src.getWidth();
        int h = src.getHeight();
        if (w <= 0 || h <= 0) {
            return src;
        }

        // Target HSV + mode
        boolean isWhite = "white".equals(norm);
        boolean isBlack = "black".equals(norm);
        boolean isGray = "gray".equals(norm);
        float tH = 177f;
        float tS = 0.90f;
        float tV = 0.78f;

        switch (norm) {
            case "green_sm": tH = 177.3f; tS = 0.92f; tV = 0.74f; break;
            case "red":      tH = 2.0f;   tS = 0.88f; tV = 0.85f; break;
            case "blue":     tH = 203.0f; tS = 0.90f; tV = 0.84f; break;
            case "green":    tH = 156.0f; tS = 0.86f; tV = 0.72f; break;
            case "yellow":   tH = 46.0f;  tS = 0.94f; tV = 0.92f; break;
            case "orange":   tH = 24.0f;  tS = 0.92f; tV = 0.94f; break;
            case "purple":   tH = 262.0f; tS = 0.72f; tV = 0.88f; break;
            case "champagne":tH = 42.0f;  tS = 0.62f; tV = 0.85f; break;
            case "pink":     tH = 330.0f; tS = 0.78f; tV = 0.90f; break;
            case "bronze":   tH = 28.0f;  tS = 0.85f; tV = 0.70f; break;
            case "mint":     tH = 158.0f; tS = 0.74f; tV = 0.84f; break;
            case "gray":     tH = 215.0f; tS = 0.14f; tV = 0.62f; break;
            default: break;
        }

        Bitmap working = src;
        boolean scaledTemp = false;
        if (w > 960 || h > 960) {
            float ratio = 960f / Math.max(w, h);
            int nw = Math.max(1, Math.round(w * ratio));
            int nh = Math.max(1, Math.round(h * ratio));
            Bitmap scaled = Bitmap.createScaledBitmap(src, nw, nh, true);
            if (scaled != null && scaled != src) {
                working = scaled;
                scaledTemp = true;
                w = nw;
                h = nh;
            }
        }

        try {
            int[] pixels = new int[w * h];
            working.getPixels(pixels, 0, w, 0, 0, w, h);
            for (int i = 0; i < pixels.length; i++) {
                int p = pixels[i];
                int a = (p >>> 24) & 0xFF;
                if (a < 18) {
                    continue;
                }
                int r = (p >>> 16) & 0xFF;
                int g = (p >>> 8) & 0xFF;
                int b = p & 0xFF;
                int max = r > g ? (r > b ? r : b) : (g > b ? g : b);
                int min = r < g ? (r < b ? r : b) : (g < b ? g : b);

                // Preserve black rubber tires, grille vents & underbody shadow
                if (max < 36) {
                    continue;
                }
                // Preserve crisp headlight / chrome white glare
                int chroma = max - min;
                if (min > 240 && chroma < 14) {
                    continue;
                }

                float sV = max * (1f / 255f);
                float sS = max == 0 ? 0f : (chroma / (float) max);

                // Weight smoothly ramps down for deep dark glass/tires and pure specular glints
                float darkWeight = Math.min(1f, Math.max(0f, (sV - 0.14f) / 0.16f));
                float specWeight = (min > 218 && chroma < 24)
                        ? Math.max(0.22f, 1f - ((min - 218) / 28f) * 0.75f)
                        : 1f;
                float weight = darkWeight * specWeight;
                if (weight <= 0.02f) {
                    continue;
                }

                float nH, nS, nV;
                if (isWhite) {
                    nH = 210f;
                    nS = Math.min(0.08f, sS * 0.15f);
                    nV = Math.min(0.97f, sV * 1.16f + 0.12f);
                } else if (isBlack) {
                    nH = 220f;
                    nS = Math.min(0.10f, sS * 0.15f);
                    nV = Math.max(0.06f, Math.min(0.72f, sV * 0.34f));
                } else if (isGray) {
                    nH = 215f;
                    nS = 0.14f;
                    nV = Math.min(0.88f, sV * 0.86f + 0.06f);
                } else {
                    nH = tH;
                    nS = Math.min(1f, tS * (0.82f + 0.18f * sV));
                    nV = Math.max(0.10f, Math.min(0.95f, sV * 0.74f + tV * 0.24f));
                }

                int painted = hsvToArgbFast(a, nH, nS, nV);
                if (weight < 0.99f) {
                    int pr = (painted >>> 16) & 0xFF;
                    int pg = (painted >>> 8) & 0xFF;
                    int pb = painted & 0xFF;
                    int nr = Math.round(r + (pr - r) * weight);
                    int ng = Math.round(g + (pg - g) * weight);
                    int nb = Math.round(b + (pb - b) * weight);
                    painted = (a << 24) | (clampByte(nr) << 16) | (clampByte(ng) << 8) | clampByte(nb);
                }
                pixels[i] = painted;
            }
            Bitmap out = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            out.setPixels(pixels, 0, w, 0, 0, w, h);
            return out;
        } catch (Throwable t) {
            Log.w(TAG, "recolorCarBitmap fallback", t);
            return src;
        } finally {
            if (scaledTemp && working != null && !working.isRecycled()) {
                working.recycle();
            }
        }
    }

    private static int hsvToArgbFast(int a, float h, float s, float v) {
        if (s <= 0.001f) {
            int c = clampByte(Math.round(v * 255f));
            return (a << 24) | (c << 16) | (c << 8) | c;
        }
        float sector = (h % 360f) / 60f;
        if (sector < 0f) sector += 6f;
        int i = (int) sector;
        float f = sector - i;
        float p = v * (1f - s);
        float q = v * (1f - s * f);
        float t = v * (1f - s * (1f - f));
        float rf, gf, bf;
        switch (i) {
            case 0:  rf = v; gf = t; bf = p; break;
            case 1:  rf = q; gf = v; bf = p; break;
            case 2:  rf = p; gf = v; bf = t; break;
            case 3:  rf = p; gf = q; bf = v; break;
            case 4:  rf = t; gf = p; bf = v; break;
            default: rf = v; gf = p; bf = q; break;
        }
        return (a << 24)
                | (clampByte(Math.round(rf * 255f)) << 16)
                | (clampByte(Math.round(gf * 255f)) << 8)
                | clampByte(Math.round(bf * 255f));
    }

    private static int clampByte(int v) {
        return v < 0 ? 0 : (v > 255 ? 255 : v);
    }

    // -------------------------------------------------------------------------
    // 3. WAZE MOD SPEED WARNINGS & INSTALL (com.chisadin.linhtinh & com.waze)
    // -------------------------------------------------------------------------

    public static boolean isPkgInstalled(Context ctx, String pkg) {
        if (ctx == null || pkg == null || pkg.isEmpty()) {
            return false;
        }
        try {
            PackageManager pm = ctx.getPackageManager();
            if (pm == null) {
                return false;
            }
            PackageInfo info = pm.getPackageInfo(pkg, 0);
            return info != null;
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static String getSpeedAppPackage(Context ctx) {
        if (ctx != null) {
            try {
                String saved = ctx.getSharedPreferences("settings", 0).getString("vau_speed_app_pkg", null);
                if (saved != null && !saved.trim().isEmpty() && isPkgInstalled(ctx, saved.trim())) {
                    String s = saved.trim();
                    cachedSpeedPkg = s;
                    return s;
                }
            } catch (Throwable ignored) {
            }
            if (isPkgInstalled(ctx, PKG_CHISADIN)) {
                cachedSpeedPkg = PKG_CHISADIN;
                return PKG_CHISADIN;
            }
            if (isPkgInstalled(ctx, PKG_WAZE)) {
                cachedSpeedPkg = PKG_WAZE;
                return PKG_WAZE;
            }
            if (isPkgInstalled(ctx, PKG_WAZEMOD_ALT)) {
                cachedSpeedPkg = PKG_WAZEMOD_ALT;
                return PKG_WAZEMOD_ALT;
            }
        }
        return PKG_CHISADIN;
    }

    public static void setSpeedAppPackage(Context ctx, String pkg) {
        if (ctx == null || pkg == null || pkg.trim().isEmpty()) {
            return;
        }
        try {
            String trimmed = pkg.trim();
            ctx.getSharedPreferences("settings", 0)
                    .edit()
                    .putString("vau_speed_app_pkg", trimmed)
                    .apply();
            cachedSpeedPkg = trimmed;
            VietmapSpeed.publishStatus(4);
        } catch (Throwable ignored) {
        }
    }

    public static String getAppDisplayName(Context ctx, String pkg) {
        if (ctx == null || pkg == null || pkg.trim().isEmpty()) {
            return pkg != null ? pkg : "";
        }
        try {
            PackageManager pm = ctx.getPackageManager();
            ApplicationInfo ai = pm.getApplicationInfo(pkg.trim(), 0);
            CharSequence label = pm.getApplicationLabel(ai);
            if (label != null && label.length() > 0) {
                return label.toString();
            }
        } catch (Throwable ignored) {
        }
        return pkg;
    }

    public static boolean isWazeModInstalled(Context ctx) {
        if (ctx == null) {
            return false;
        }
        String chosen = getSpeedAppPackage(ctx);
        return isPkgInstalled(ctx, chosen)
                || isPkgInstalled(ctx, PKG_CHISADIN)
                || isPkgInstalled(ctx, PKG_WAZE)
                || isPkgInstalled(ctx, PKG_WAZEMOD_ALT);
    }

    public static String getWazeModStatusSummary(Context ctx) {
        if (ctx == null) {
            return "";
        }
        String chosen = getSpeedAppPackage(ctx);
        if (isPkgInstalled(ctx, chosen)) {
            return "App đang chọn: " + getAppDisplayName(ctx, chosen) + " (" + chosen + ")";
        }
        return "Chưa chọn app cảnh báo tốc độ — chạm để chọn app trên máy";
    }

    public static AppWidgetProviderInfo findWazeModWidget(Context ctx) {
        if (ctx == null) {
            return null;
        }
        String chosen = getSpeedAppPackage(ctx);
        try {
            AppWidgetManager awm = AppWidgetManager.getInstance(ctx);
            if (awm == null) {
                return null;
            }
            List<AppWidgetProviderInfo> providers = awm.getInstalledProviders();
            if (providers == null) {
                return null;
            }
            for (AppWidgetProviderInfo info : providers) {
                if (info != null && info.provider != null) {
                    String pkg = info.provider.getPackageName();
                    if (chosen.equals(pkg) || PKG_CHISADIN.equals(pkg) || PKG_WAZE.equals(pkg) || PKG_WAZEMOD_ALT.equals(pkg)) {
                        return info;
                    }
                }
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    public static VietmapSpeed.Status wazeModStatus(Context ctx) {
        if (!isWazeModInstalled(ctx)) {
            return VietmapSpeed.Status.NOT_INSTALLED;
        }
        return VietmapSpeed.Status.READY;
    }

    public static Intent wazeModBindIntent(Context ctx) {
        if (ctx == null) {
            return null;
        }
        AppWidgetProviderInfo provider = findWazeModWidget(ctx);
        if (provider == null) {
            return null;
        }
        try {
            AppWidgetManager awm = AppWidgetManager.getInstance(ctx);
            SharedPreferences sp = ctx.getSharedPreferences(PREFS_WAZE, Context.MODE_PRIVATE);
            int wid = sp.getInt(KEY_WIDGET_ID, -1);
            if (wid >= 0) {
                AppWidgetProviderInfo existing = awm.getAppWidgetInfo(wid);
                if (existing != null && provider.provider.equals(existing.provider)) {
                    return null;
                }
            } else {
                wid = new AppWidgetHost(ctx.getApplicationContext(), HOST_ID).allocateAppWidgetId();
                sp.edit().putInt(KEY_WIDGET_ID, wid).apply();
            }
            Intent intent = new Intent(AppWidgetManager.ACTION_APPWIDGET_BIND);
            intent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, wid);
            intent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_PROVIDER, provider.provider);
            return intent;
        } catch (Throwable t) {
            return null;
        }
    }

    public static void startWazeModSpeed(Context ctx) {
        if (ctx == null) {
            return;
        }
        Context appCtx = ctx.getApplicationContext();
        if (!isWazeModInstalled(appCtx)) {
            VietmapSpeed.publishStatus(1); // NOT_INSTALLED
            return;
        }
        synchronized (LOCK) {
            if (wazeActive) {
                VietmapSpeed.publishStatus(4); // READY
                return;
            }
            wazeActive = true;
            wazeAppContext = appCtx;
            cachedSpeedPkg = getSpeedAppPackage(appCtx);
        }

        VietmapSpeed.publishStatus(4); // READY immediately for Waze Mod (broadcast/notification/GPS)
        try {
            DiagLog.INSTANCE.add("[WazeMod] Khởi động cảnh báo tốc độ (" + getWazeModStatusSummary(appCtx) + ")");
        } catch (Throwable ignored) {
        }

        // 1. Optional AppWidget host if Chisadin / Waze Mod exposes one
        try {
            AppWidgetProviderInfo providerInfo = findWazeModWidget(appCtx);
            if (providerInfo != null) {
                AppWidgetManager awm = AppWidgetManager.getInstance(appCtx);
                SharedPreferences sp = appCtx.getSharedPreferences(PREFS_WAZE, Context.MODE_PRIVATE);
                int wid = sp.getInt(KEY_WIDGET_ID, -1);
                if (wid < 0) {
                    wid = new AppWidgetHost(appCtx, HOST_ID).allocateAppWidgetId();
                    sp.edit().putInt(KEY_WIDGET_ID, wid).apply();
                }
                AppWidgetProviderInfo info = awm.getAppWidgetInfo(wid);
                boolean bound = info != null && providerInfo.provider.equals(info.provider);
                if (!bound) {
                    try {
                        bound = awm.bindAppWidgetIdIfAllowed(wid, providerInfo.provider);
                    } catch (Throwable ignored) {
                    }
                    info = awm.getAppWidgetInfo(wid);
                }
                if (bound && info != null) {
                    final int finalWid = wid;
                    final AppWidgetProviderInfo finalInfo = info;
                    postMain(() -> {
                        try {
                            AppWidgetHost host = new AppWidgetHost(appCtx, HOST_ID) {
                                @Override
                                protected AppWidgetHostView onCreateView(Context context, int appWidgetId, AppWidgetProviderInfo appWidget) {
                                    return new AppWidgetHostView(context) {
                                        @Override
                                        public void updateAppWidget(RemoteViews remoteViews) {
                                            super.updateAppWidget(remoteViews);
                                            extractSpeedFromViewHierarchy(this);
                                        }
                                    };
                                }
                            };
                            host.createView(appCtx, finalWid, finalInfo);
                            host.startListening();
                            wazeHost = host;
                        } catch (Throwable ignored) {
                        }
                    });
                }
            }
        } catch (Throwable ignored) {
        }

        // 2. Dynamic BroadcastReceiver for Waze Mod / Chisadin speed & camera alerts
        try {
            BroadcastReceiver rx = new BroadcastReceiver() {
                @Override
                public void onReceive(Context context, Intent intent) {
                    if (intent == null) {
                        return;
                    }
                    Integer sp = readNumericExtra(intent, "speed", "current_speed", "speed_kmh", "cur_speed");
                    Integer lim = readNumericExtra(intent, "limit", "speed_limit", "max_speed", "limit_kmh");
                    if (sp != null) {
                        lastSpeedKmh = sp;
                    }
                    if (lim != null && lim > 10 && lim <= 200) {
                        lastLimitKmh = lim;
                    }
                    if (sp != null || lim != null) {
                        publishLatest();
                    }
                }
            };
            IntentFilter filter = new IntentFilter();
            filter.addAction("com.chisadin.linhtinh.SPEED_UPDATE");
            filter.addAction("com.chisadin.linhtinh.SPEED");
            filter.addAction("com.waze.SPEED_UPDATE");
            filter.addAction("com.waze.ACTION_SPEED");
            filter.addAction("net.prototux.aare.WAZE_SPEED");
            if (Build.VERSION.SDK_INT >= 33) {
                appCtx.registerReceiver(rx, filter, Context.RECEIVER_EXPORTED);
            } else {
                appCtx.registerReceiver(rx, filter);
            }
            wazeReceiver = rx;
        } catch (Throwable ignored) {
        }

        // 3. LocationManager GPS speed fallback so car speedometer is always live alongside Waze Mod
        try {
            final LocationManager lm = (LocationManager) appCtx.getSystemService(Context.LOCATION_SERVICE);
            if (lm != null) {
                final LocationListener ll = new LocationListener() {
                    @Override
                    public void onLocationChanged(Location location) {
                        if (location != null && location.hasSpeed()) {
                            int kmh = Math.max(0, Math.round(location.getSpeed() * 3.6f));
                            lastSpeedKmh = kmh;
                            publishLatest();
                        }
                    }

                    @Override
                    public void onStatusChanged(String provider, int status, Bundle extras) {
                    }

                    @Override
                    public void onProviderEnabled(String provider) {
                    }

                    @Override
                    public void onProviderDisabled(String provider) {
                    }
                };
                wazeLocationListener = ll;
                postMain(() -> {
                    try {
                        if (lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
                            lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 900L, 0f, ll, Looper.getMainLooper());
                        }
                    } catch (SecurityException ignored) {
                    } catch (Throwable ignored) {
                    }
                });
            }
        } catch (Throwable ignored) {
        }
    }

    public static void stopWazeModSpeed() {
        synchronized (LOCK) {
            wazeActive = false;
        }
        final Context appCtx = wazeAppContext;
        wazeAppContext = null;

        try {
            AppWidgetHost host = wazeHost;
            wazeHost = null;
            if (host != null) {
                postMain(() -> {
                    try {
                        host.stopListening();
                    } catch (Throwable ignored) {
                    }
                });
            }
        } catch (Throwable ignored) {
        }

        try {
            BroadcastReceiver rx = wazeReceiver;
            wazeReceiver = null;
            if (rx != null && appCtx != null) {
                appCtx.unregisterReceiver(rx);
            }
        } catch (Throwable ignored) {
        }

        try {
            LocationListener ll = wazeLocationListener;
            wazeLocationListener = null;
            if (ll != null && appCtx != null) {
                LocationManager lm = (LocationManager) appCtx.getSystemService(Context.LOCATION_SERVICE);
                if (lm != null) {
                    postMain(() -> {
                        try {
                            lm.removeUpdates(ll);
                        } catch (Throwable ignored) {
                        }
                    });
                }
            }
        } catch (Throwable ignored) {
        }

        lastSpeedKmh = null;
        lastLimitKmh = null;
        VietmapSpeed.publishReading(null, null);
        VietmapSpeed.publishStatus(0); // OFF
    }

    public static void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null || !wazeActive) {
            return;
        }
        String pkg = sbn.getPackageName();
        String chosen = cachedSpeedPkg;
        if (chosen == null) {
            chosen = getSpeedAppPackage(wazeAppContext);
            cachedSpeedPkg = chosen;
        }
        if (pkg == null || (!pkg.equals(chosen) && !PKG_CHISADIN.equals(pkg) && !PKG_WAZE.equals(pkg) && !PKG_WAZEMOD_ALT.equals(pkg))) {
            return;
        }
        try {
            Notification n = sbn.getNotification();
            if (n == null || n.extras == null) {
                return;
            }
            Bundle ex = n.extras;
            CharSequence title = ex.getCharSequence(Notification.EXTRA_TITLE);
            CharSequence text = ex.getCharSequence(Notification.EXTRA_TEXT);
            CharSequence big = ex.getCharSequence(Notification.EXTRA_BIG_TEXT);
            String combined = ((title != null ? title : "") + " " + (text != null ? text : "") + " " + (big != null ? big : "")).trim();
            if (combined.isEmpty()) {
                return;
            }
            Matcher kw = LIMIT_KEYWORD_PATTERN.matcher(combined);
            if (kw.find()) {
                int v = Integer.parseInt(kw.group(1));
                if (v >= 20 && v <= 160) {
                    lastLimitKmh = v;
                    publishLatest();
                    return;
                }
            }
            // Also look for speed limit style "80 km/h"
            if (combined.toLowerCase(Locale.ROOT).contains("km/h")) {
                Matcher m = NUM_PATTERN.matcher(combined);
                if (m.find()) {
                    int v = Integer.parseInt(m.group(1));
                    if (v >= 20 && v <= 160) {
                        lastLimitKmh = v;
                        publishLatest();
                    }
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static void extractSpeedFromViewHierarchy(View root) {
        if (root == null) {
            return;
        }
        List<Integer> nums = new ArrayList<>();
        collectNumbers(root, nums);
        if (nums.size() >= 2) {
            lastSpeedKmh = nums.get(0);
            lastLimitKmh = nums.get(1);
            publishLatest();
        } else if (nums.size() == 1) {
            lastLimitKmh = nums.get(0);
            publishLatest();
        }
    }

    private static void collectNumbers(View v, List<Integer> out) {
        if (v instanceof TextView) {
            TextView tv = (TextView) v;
            if (tv.getVisibility() == View.VISIBLE) {
                Integer val = VietmapSpeed.INSTANCE.parseNumber$app(tv.getText());
                if (val != null) {
                    out.add(val);
                }
            }
        } else if (v instanceof ViewGroup) {
            ViewGroup vg = (ViewGroup) v;
            for (int i = 0; i < vg.getChildCount(); i++) {
                collectNumbers(vg.getChildAt(i), out);
            }
        }
    }

    private static Integer readNumericExtra(Intent intent, String... keys) {
        for (String k : keys) {
            if (!intent.hasExtra(k)) {
                continue;
            }
            Object obj = intent.getExtras() != null ? intent.getExtras().get(k) : null;
            if (obj instanceof Number) {
                return ((Number) obj).intValue();
            }
            if (obj instanceof CharSequence) {
                try {
                    return Integer.parseInt(obj.toString().trim());
                } catch (Throwable ignored) {
                }
            }
        }
        return null;
    }

    private static void publishLatest() {
        final Integer sp = lastSpeedKmh;
        final Integer lim = lastLimitKmh;
        postMain(() -> VietmapSpeed.publishReading(sp, lim));
    }

    public static void openOrInstallWazeMod(Context ctx) {
        openOrInstallWazeMod(ctx, null);
    }

    public static void openOrInstallWazeMod(Context ctx, final MutableState<String> statusState) {
        if (ctx == null) {
            return;
        }
        final Activity act = findActivity(ctx);
        if (act != null && !act.isFinishing()) {
            showInstalledAppPicker(
                    act,
                    "Ch\u1ecdn app c\u1ea3nh b\u00e1o t\u1ed1c \u0111\u1ed9",
                    getSpeedAppPackage(act),
                    null,
                    pkg -> {
                        setSpeedAppPackage(act, pkg);
                        if (statusState != null) {
                            statusState.setValue(getWazeModStatusSummary(act));
                        }
                        if (isWazeModInstalled(act)) {
                            VietmapSpeed.publishStatus(4);
                        }
                        Toast.makeText(act, "\u0110\u00e3 ch\u1ecdn: " + getAppDisplayName(act, pkg), Toast.LENGTH_SHORT).show();
                    },
                    () -> launchPackage(act, getSpeedAppPackage(act))
            );
            return;
        }
        launchPackage(ctx, getSpeedAppPackage(ctx));
    }

    private static void launchPackage(Context ctx, String pkg) {
        if (ctx == null || pkg == null || pkg.trim().isEmpty()) {
            return;
        }
        try {
            Intent launch = ctx.getPackageManager().getLaunchIntentForPackage(pkg.trim());
            if (launch != null) {
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(launch);
                return;
            }
        } catch (Throwable ignored) {
        }
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(WAZEMOD_URL));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(i);
        } catch (Throwable ignored) {
        }
    }

    private interface PkgCallback {
        void onPicked(String pkg);
    }

    private static void showInstalledAppPicker(
            final Activity act,
            final String title,
            final String currentPkg,
            final CarUiState state,
            final PkgCallback callback,
            final Runnable onOpenCurrent
    ) {
        act.runOnUiThread(() -> {
            try {
                PackageManager pm = act.getPackageManager();
                Intent mainIntent = new Intent(Intent.ACTION_MAIN, null);
                mainIntent.addCategory(Intent.CATEGORY_LAUNCHER);
                List<ResolveInfo> resolved = pm.queryIntentActivities(mainIntent, 0);

                final List<String> pkgs = new ArrayList<>();
                final List<String> labels = new ArrayList<>();
                Set<String> seen = new LinkedHashSet<>();

                if (state != null && state.getApps() != null) {
                    for (CarAppEntry entry : state.getApps()) {
                        if (entry == null || entry.getPackageName() == null) continue;
                        String p = entry.getPackageName().trim();
                        if (!p.isEmpty() && seen.add(p)) {
                            pkgs.add(p);
                            String lbl = (entry.getLabel() != null && !entry.getLabel().trim().isEmpty())
                                    ? entry.getLabel().trim()
                                    : getAppDisplayName(act, p);
                            labels.add((p.equals(currentPkg) ? "\u2713 " : "") + lbl + "\n" + p);
                        }
                    }
                }

                if (resolved != null) {
                    Collections.sort(resolved, new Comparator<ResolveInfo>() {
                        @Override
                        public int compare(ResolveInfo a, ResolveInfo b) {
                            String la = a.loadLabel(pm).toString();
                            String lb = b.loadLabel(pm).toString();
                            return la.compareToIgnoreCase(lb);
                        }
                    });
                    for (ResolveInfo ri : resolved) {
                        if (ri.activityInfo == null) continue;
                        String p = ri.activityInfo.packageName;
                        if (p == null || p.equals(act.getPackageName()) || !seen.add(p)) continue;
                        pkgs.add(p);
                        String lbl = ri.loadLabel(pm).toString();
                        labels.add((p.equals(currentPkg) ? "\u2713 " : "") + lbl + "\n" + p);
                    }
                }

                if (pkgs.isEmpty()) {
                    Toast.makeText(act, "Kh\u00f4ng t\u00ecm th\u1ea5y app n\u00e0o tr\u00ean m\u00e1y", Toast.LENGTH_SHORT).show();
                    return;
                }

                AlertDialog.Builder b = new AlertDialog.Builder(act)
                        .setTitle(title)
                        .setItems(labels.toArray(new String[0]), (d, which) -> {
                            if (which >= 0 && which < pkgs.size() && callback != null) {
                                callback.onPicked(pkgs.get(which));
                            }
                        })
                        .setNegativeButton("\u0110\u00f3ng", null);
                if (onOpenCurrent != null) {
                    b.setPositiveButton("M\u1edf app \u0111ang ch\u1ecdn", (d, w) -> onOpenCurrent.run());
                }
                b.show();
            } catch (Throwable t) {
                Log.w(TAG, "showInstalledAppPicker failed", t);
            }
        });
    }

    public static void openMapsAppPicker(final Context ctx, final CarUiState state, final CarActions actions) {
        if (ctx == null) {
            return;
        }
        String current = state != null && state.getDashboardNavPkg() != null
                ? state.getDashboardNavPkg()
                : ctx.getSharedPreferences("settings", 0).getString("dashboard_nav_pkg", "com.google.android.apps.maps");

        Activity act = findActivity(ctx);
        if (act != null && !act.isFinishing()) {
            showInstalledAppPicker(
                    act,
                    "\u0110\u1ed5i app Maps",
                    current,
                    state,
                    pkg -> {
                        ctx.getSharedPreferences("settings", 0).edit().putString("dashboard_nav_pkg", pkg).apply();
                        if (actions != null) {
                            actions.setDashboardNavPkg(pkg);
                        }
                        Toast.makeText(act, "Maps: " + getAppDisplayName(act, pkg), Toast.LENGTH_SHORT).show();
                    },
                    null
            );
            return;
        }

        // On car screen: cycle through enabled apps in CarUiState
        if (state != null && state.getApps() != null && !state.getApps().isEmpty() && actions != null) {
            List<CarAppEntry> apps = state.getApps();
            int idx = 0;
            for (int i = 0; i < apps.size(); i++) {
                if (current != null && current.equals(apps.get(i).getPackageName())) {
                    idx = (i + 1) % apps.size();
                    break;
                }
            }
            CarAppEntry next = apps.get(idx);
            actions.setDashboardNavPkg(next.getPackageName());
            Toast.makeText(ctx, "Maps: " + next.getLabel(), Toast.LENGTH_SHORT).show();
        }
    }

    public static void openMusicAppPicker(final Context ctx, final CarUiState state, final CarActions actions) {
        if (ctx == null) {
            return;
        }
        String current = ctx.getSharedPreferences("settings", 0).getString("vau_vip_music_pkg", "");

        Activity act = findActivity(ctx);
        if (act != null && !act.isFinishing()) {
            showInstalledAppPicker(
                    act,
                    "\u0110\u1ed5i app nh\u1ea1c tr\u00ean m\u00e1y",
                    current,
                    state,
                    pkg -> {
                        ctx.getSharedPreferences("settings", 0).edit().putString("vau_vip_music_pkg", pkg).apply();
                        Toast.makeText(act, "Nh\u1ea1c: " + getAppDisplayName(act, pkg), Toast.LENGTH_SHORT).show();
                        if (state != null && state.getApps() != null && actions != null) {
                            for (CarAppEntry entry : state.getApps()) {
                                if (pkg.equals(entry.getPackageName())) {
                                    actions.openApp(entry);
                                    return;
                                }
                            }
                        }
                        launchPackage(act, pkg);
                    },
                    current != null && !current.isEmpty() ? () -> launchPackage(act, current) : null
            );
            return;
        }

        // On car screen: cycle through enabled apps in CarUiState
        if (state != null && state.getApps() != null && !state.getApps().isEmpty() && actions != null) {
            List<CarAppEntry> apps = state.getApps();
            int idx = 0;
            for (int i = 0; i < apps.size(); i++) {
                if (current != null && current.equals(apps.get(i).getPackageName())) {
                    idx = (i + 1) % apps.size();
                    break;
                }
            }
            CarAppEntry next = apps.get(idx);
            ctx.getSharedPreferences("settings", 0).edit().putString("vau_vip_music_pkg", next.getPackageName()).apply();
            actions.openApp(next);
            Toast.makeText(ctx, "Nh\u1ea1c: " + next.getLabel(), Toast.LENGTH_SHORT).show();
        }
    }

    public static Function0<Unit> makeTileSwitchAction(
            final Context ctx,
            final CarUiState state,
            final CarActions actions,
            final boolean isMusicTile
    ) {
        return () -> {
            if (isMusicTile) {
                openMusicAppPicker(ctx, state, actions);
            } else {
                openMapsAppPicker(ctx, state, actions);
            }
            return Unit.INSTANCE;
        };
    }

    public static String resolvePreferredWazePackage(Context ctx) {
        if (ctx != null) {
            if (isPkgInstalled(ctx, PKG_CHISADIN)) {
                return PKG_CHISADIN;
            }
            if (isPkgInstalled(ctx, PKG_WAZE)) {
                return PKG_WAZE;
            }
        }
        return PKG_CHISADIN;
    }

    // -------------------------------------------------------------------------
    // 4. GITHUB RELEASES OTA UPDATER (https://github.com/vaumaps/vaumaps-aap/releases)
    // -------------------------------------------------------------------------

    private static final String GITHUB_RELEASES_LATEST_API =
            "https://api.github.com/repos/vaumaps/vaumaps-aap/releases/latest";
    private static final String GITHUB_RELEASES_LIST_API =
            "https://api.github.com/repos/vaumaps/vaumaps-aap/releases?per_page=1";
    private static final String GITHUB_RELEASES_JSON_FALLBACK =
            "https://github.com/vaumaps/vaumaps-aap/releases/latest/download/update.json";

    private static String httpGetText(String targetUrl) {
        HttpURLConnection conn = null;
        try {
            URL url = new URL(targetUrl);
            conn = (HttpURLConnection) url.openConnection();
            conn.setInstanceFollowRedirects(true);
            conn.setConnectTimeout(10000);
            conn.setReadTimeout(10000);
            conn.setRequestProperty("User-Agent", "VauPlayAuto/" + net.prototux.aare.BuildConfig.VERSION_NAME);
            conn.setRequestProperty("Accept", "application/vnd.github+json");
            conn.setRequestProperty("Cache-Control", "no-cache");
            int code = conn.getResponseCode();
            if (code != 200) {
                return null;
            }
            try (InputStream is = conn.getInputStream();
                 ByteArrayOutputStream bos = new ByteArrayOutputStream()) {
                byte[] buf = new byte[4096];
                int r;
                while ((r = is.read(buf)) != -1) {
                    bos.write(buf, 0, r);
                }
                return new String(bos.toByteArray(), StandardCharsets.UTF_8);
            }
        } catch (Throwable t) {
            return null;
        } finally {
            if (conn != null) {
                try {
                    conn.disconnect();
                } catch (Throwable ignored) {
                }
            }
        }
    }

    public static String fetchGithubOtaFeed(String requestedUrl) {
        if (requestedUrl != null && !requestedUrl.isEmpty()) {
            String direct = httpGetText(requestedUrl);
            if (direct != null) {
                return direct;
            }
        }
        String latest = httpGetText(GITHUB_RELEASES_LATEST_API);
        if (latest != null) {
            return latest;
        }
        String list = httpGetText(GITHUB_RELEASES_LIST_API);
        if (list != null) {
            return list;
        }
        return httpGetText(GITHUB_RELEASES_JSON_FALLBACK);
    }

    private static int versionStringToCode(String version) {
        if (version == null || version.isEmpty()) {
            return 0;
        }
        String clean = version.trim();
        if (clean.startsWith("v") || clean.startsWith("V")) {
            clean = clean.substring(1);
        }
        Matcher m = Pattern.compile("(\\d+)(?:\\.(\\d+))?(?:\\.(\\d+))?").matcher(clean);
        if (!m.find()) {
            return 0;
        }
        int major = Integer.parseInt(m.group(1));
        int minor = m.group(2) != null ? Integer.parseInt(m.group(2)) : 0;
        int patch = m.group(3) != null ? Integer.parseInt(m.group(3)) : 0;
        return major * 10000 + minor * 100 + patch;
    }

    public static UpdateChecker.Update parseGithubUpdate(String raw) {
        if (raw == null) {
            return null;
        }
        String trimmed = raw.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        try {
            JSONObject obj;
            if (trimmed.startsWith("[")) {
                JSONArray arr = new JSONArray(trimmed);
                if (arr.length() == 0) {
                    // Repo exists with no published releases yet -> report current version so UI shows UpToDate
                    return new UpdateChecker.Update(net.prototux.aare.BuildConfig.VERSION_NAME, net.prototux.aare.BuildConfig.VERSION_CODE, "", "", "", "", 0L);
                }
                obj = arr.getJSONObject(0);
            } else {
                obj = new JSONObject(trimmed);
            }

            // 1. Standard update.json format
            if (obj.has("version") && obj.has("apk")) {
                String ver = obj.getString("version");
                int code = obj.optInt("versionCode", versionStringToCode(ver));
                String date = obj.optString("date", "");
                String notes = "";
                JSONArray notesArr = obj.optJSONArray("notes");
                if (notesArr != null) {
                    StringBuilder nb = new StringBuilder();
                    for (int i = 0; i < notesArr.length(); i++) {
                        if (i > 0) nb.append('\n');
                        nb.append(notesArr.optString(i, ""));
                    }
                    notes = nb.toString();
                } else {
                    notes = obj.optString("notes", "");
                }
                String apkUrl = obj.getString("apk");
                String sha = obj.optString("sha256", "").toLowerCase(Locale.ROOT);
                long size = obj.optLong("size", 0L);
                return new UpdateChecker.Update(ver, code, date, notes, apkUrl, sha, size);
            }

            // 2. GitHub Releases API JSON format
            if (obj.has("tag_name") && obj.has("assets")) {
                String tag = obj.optString("tag_name", "").trim();
                String ver = (tag.startsWith("v") || tag.startsWith("V")) ? tag.substring(1) : tag;
                int code = versionStringToCode(ver);
                if (code <= 0) {
                    return null;
                }
                String published = obj.optString("published_at", "");
                String date = published.length() >= 10 ? published.substring(0, 10) : published;
                String notes = obj.optString("body", "");
                JSONArray assets = obj.optJSONArray("assets");
                String apkUrl = "";
                String sha = "";
                long size = 0L;
                if (assets != null) {
                    for (int i = 0; i < assets.length(); i++) {
                        JSONObject a = assets.optJSONObject(i);
                        if (a == null) continue;
                        String name = a.optString("name", "").toLowerCase(Locale.ROOT);
                        if (name.endsWith(".apk")) {
                            apkUrl = a.optString("browser_download_url", "");
                            size = a.optLong("size", 0L);
                            String digest = a.optString("digest", "");
                            if (digest.startsWith("sha256:")) {
                                sha = digest.substring("sha256:".length()).toLowerCase(Locale.ROOT);
                            }
                            break;
                        }
                    }
                }
                if (apkUrl.isEmpty()) {
                    // Release exists without APK asset yet -> return current version so UI doesn't crash
                    return new UpdateChecker.Update(ver, Math.min(code, 10102), date, notes, "", "", 0L);
                }
                return new UpdateChecker.Update(ver, code, date, notes, apkUrl, sha, size);
            }
        } catch (Throwable t) {
            Log.w(TAG, "parseGithubUpdate failed", t);
        }
        return null;
    }

    public static boolean isSha256MatchOrEmpty(String actual, String expected) {
        if (expected == null || expected.trim().isEmpty()) {
            return true;
        }
        return expected.trim().equalsIgnoreCase(actual != null ? actual.trim() : "");
    }

    public static Bitmap loadCarAssetBitmap(Context ctx, String fileName) {
        if (ctx == null || fileName == null || fileName.trim().isEmpty()) {
            return null;
        }
        String clean = fileName.trim();
        String recolorTarget = null;
        if (clean.startsWith("@recolor:")) {
            String spec = clean.substring(9);
            int sep = spec.indexOf('|');
            if (sep > 0 && sep + 1 < spec.length()) {
                clean = spec.substring(0, sep).trim();
                recolorTarget = spec.substring(sep + 1).trim();
            } else {
                clean = spec.trim();
            }
        }
        if (clean.startsWith("cars/")) {
            clean = clean.substring(5);
        }
        try (InputStream is = ctx.getAssets().open("cars/" + clean)) {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            Bitmap base = BitmapFactory.decodeStream(is, null, opts);
            if (base != null && recolorTarget != null && !recolorTarget.isEmpty() && !"original".equals(recolorTarget)) {
                Bitmap tinted = recolorCarBitmap(base, recolorTarget);
                if (tinted != null && tinted != base) {
                    base.recycle();
                    return tinted;
                }
            }
            return base;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static Activity findActivity(Context ctx) {
        Context cur = ctx;
        while (cur instanceof ContextWrapper) {
            if (cur instanceof Activity) {
                return (Activity) cur;
            }
            cur = ((ContextWrapper) cur).getBaseContext();
        }
        return null;
    }

    public static String getEffectiveLicensePlate(Context ctx, String fallback) {
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences("settings", 0);
                String saved = sp.getString("vip_license_plate", null);
                if (saved != null && !saved.trim().isEmpty()) {
                    return saved.trim();
                }
            } catch (Throwable ignored) {
            }
        }
        return (fallback != null && !fallback.trim().isEmpty()) ? fallback : "30H-888.88";
    }

    public static String getCustomCarLabel(Context ctx) {
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences("settings", 0);
                String saved = sp.getString("vau_custom_car_name", null);
                if (saved != null && !saved.trim().isEmpty()) {
                    return saved.trim();
                }
            } catch (Throwable ignored) {
            }
        }
        return "Xe c\u1ee7a t\u00f4i";
    }

    public static void showPlateEditorDialog(
            final Context ctx,
            final MutableState<String> plateState,
            final CarActions actions
    ) {
        if (ctx == null) {
            return;
        }
        final Activity act = findActivity(ctx);
        if (act == null || act.isFinishing()) {
            Toast.makeText(ctx, "M\u1edf VauPlay Auto tr\u00ean \u0111i\u1ec7n tho\u1ea1i \u0111\u1ec3 s\u1eeda bi\u1ec3n s\u1ed1", Toast.LENGTH_SHORT).show();
            return;
        }
        act.runOnUiThread(() -> {
            try {
                String current = plateState != null && plateState.getValue() != null
                        ? plateState.getValue()
                        : getEffectiveLicensePlate(act, "30H-888.88");
                final EditText input = new EditText(act);
                input.setSingleLine(true);
                input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
                input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(18)});
                input.setHint("VD: 30H-888.88");
                input.setText(current);
                if (current != null) {
                    input.setSelection(current.length());
                }

                LinearLayout box = new LinearLayout(act);
                box.setOrientation(LinearLayout.VERTICAL);
                int pad = (int) (20 * act.getResources().getDisplayMetrics().density);
                box.setPadding(pad, pad / 2, pad, 0);
                box.addView(input);

                new AlertDialog.Builder(act)
                        .setTitle("S\u1eeda bi\u1ec3n s\u1ed1 xe")
                        .setView(box)
                        .setPositiveButton("L\u01b0u", (d, w) -> {
                            String val = input.getText() != null ? input.getText().toString().trim().toUpperCase(Locale.ROOT) : "";
                            if (val.isEmpty()) {
                                val = "30H-888.88";
                            }
                            act.getSharedPreferences("settings", 0)
                                    .edit()
                                    .putString("vip_license_plate", val)
                                    .apply();
                            if (plateState != null) {
                                plateState.setValue(val);
                            }
                            if (actions != null) {
                                actions.setVipGarage(null, null, val, null);
                            }
                        })
                        .setNegativeButton("H\u1ee7y", null)
                        .show();
            } catch (Throwable t) {
                Log.w(TAG, "showPlateEditorDialog failed", t);
            }
        });
    }

    public static void showCarNameDialog(
            final Context ctx,
            final MutableState<String> nameState
    ) {
        if (ctx == null) {
            return;
        }
        final Activity act = findActivity(ctx);
        if (act == null || act.isFinishing()) {
            Toast.makeText(ctx, "M\u1edf VauPlay Auto tr\u00ean \u0111i\u1ec7n tho\u1ea1i \u0111\u1ec3 \u0111\u1eb7t t\u00ean xe", Toast.LENGTH_SHORT).show();
            return;
        }
        act.runOnUiThread(() -> {
            try {
                String current = nameState != null && nameState.getValue() != null
                        ? nameState.getValue()
                        : getCustomCarLabel(act);
                final EditText input = new EditText(act);
                input.setSingleLine(true);
                input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_WORDS);
                input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(32)});
                input.setHint("VD: VauVip \u00b7 Xe Gia \u0110\u00ecnh");
                input.setText(current);
                if (current != null) {
                    input.setSelection(current.length());
                }

                LinearLayout box = new LinearLayout(act);
                box.setOrientation(LinearLayout.VERTICAL);
                int pad = (int) (20 * act.getResources().getDisplayMetrics().density);
                box.setPadding(pad, pad / 2, pad, 0);
                box.addView(input);

                new AlertDialog.Builder(act)
                        .setTitle("\u0110\u1eb7t t\u00ean d\u01b0\u1edbi bi\u1ec3n xe")
                        .setView(box)
                        .setPositiveButton("L\u01b0u", (d, w) -> {
                            String val = input.getText() != null ? input.getText().toString().trim() : "";
                            if (val.isEmpty()) {
                                val = "Xe c\u1ee7a t\u00f4i";
                            }
                            act.getSharedPreferences("settings", 0)
                                    .edit()
                                    .putString("vau_custom_car_name", val)
                                    .apply();
                            if (nameState != null) {
                                nameState.setValue(val);
                            }
                        })
                        .setNegativeButton("H\u1ee7y", null)
                        .show();
            } catch (Throwable t) {
                Log.w(TAG, "showCarNameDialog failed", t);
            }
        });
    }

    public static Function0<Unit> makePlateClickAction(
            final Context ctx,
            final MutableState<String> plateState,
            final CarActions actions
    ) {
        return () -> {
            showPlateEditorDialog(ctx, plateState, actions);
            return Unit.INSTANCE;
        };
    }

    public static Function0<Unit> makeCarNameClickAction(
            final Context ctx,
            final MutableState<String> nameState
    ) {
        return () -> {
            showCarNameDialog(ctx, nameState);
            return Unit.INSTANCE;
        };
    }

    private static String runShellOutput(String... cmd) {
        try {
            Process p = new ProcessBuilder(cmd).redirectErrorStream(true).start();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[512];
            try (InputStream is = p.getInputStream()) {
                int n;
                while ((n = is.read(buf)) > 0) {
                    out.write(buf, 0, n);
                }
            }
            p.waitFor();
            return new String(out.toByteArray(), StandardCharsets.UTF_8).trim();
        } catch (Throwable ignored) {
            return "";
        }
    }

    public static void registerActiveLauncher(net.prototux.aare.launch.AppLauncher launcher) {
        if (launcher != null) {
            activeLauncher = launcher;
        }
    }

    public static boolean isShellServerScreenAvailable(Context ctx) {
        if (ctx == null) {
            return false;
        }
        try {
            net.prototux.aare.launch.AppLauncher cur = activeLauncher;
            if (cur != null && cur.getConnected()) {
                return true;
            }
        } catch (Throwable ignored) {
        }
        try {
            if (rikka.shizuku.Shizuku.pingBinder() && rikka.shizuku.Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) {
                return true;
            }
        } catch (Throwable ignored) {
        }
        try {
            if (Build.VERSION.SDK_INT >= 23 && android.provider.Settings.System.canWrite(ctx)) {
                return true;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    public static boolean runShellServerScreenPower(Context ctx, String mode) {
        boolean turnOn = "on".equalsIgnoreCase(mode);
        try {
            net.prototux.aare.launch.AppLauncher launcher = activeLauncher;
            if ((launcher == null || !launcher.getConnected()) && ctx != null) {
                boolean canShizuku = false;
                try {
                    canShizuku = rikka.shizuku.Shizuku.pingBinder()
                            && rikka.shizuku.Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED;
                } catch (Throwable ignored) {
                }
                if (launcher != null || canShizuku) {
                    if (launcher == null) {
                        launcher = new net.prototux.aare.launch.AppLauncher(ctx.getApplicationContext());
                    }
                    if (launcher.connect()) {
                        activeLauncher = launcher;
                    }
                }
            }
            if (launcher != null && launcher.getConnected()) {
                launcher.forceStop(turnOn ? "__VAU_SCREEN_ON__" : "__VAU_SCREEN_OFF__");
                return true;
            }
        } catch (Throwable t) {
            Log.w(TAG, "ShellServer screen power failed", t);
        }

        // Last-resort in-app brightness fallback if WRITE_SETTINGS was granted without ADB/Shizuku
        if (ctx != null) {
            try {
                if (Build.VERSION.SDK_INT < 23 || android.provider.Settings.System.canWrite(ctx)) {
                    android.content.ContentResolver cr = ctx.getContentResolver();
                    SharedPreferences sp = ctx.getSharedPreferences("settings", 0);
                    if (!turnOn) {
                        int curMode = android.provider.Settings.System.getInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS_MODE, 1);
                        int curBright = android.provider.Settings.System.getInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS, 128);
                        if (!sp.getBoolean("vau_app_dim_active", false)) {
                            sp.edit()
                                    .putInt("vau_app_dim_mode", curMode)
                                    .putInt("vau_app_dim_val", curBright)
                                    .putBoolean("vau_app_dim_active", true)
                                    .apply();
                        }
                        android.provider.Settings.System.putInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS_MODE, 0);
                        android.provider.Settings.System.putInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS, 1);
                        return true;
                    } else if (sp.getBoolean("vau_app_dim_active", false)) {
                        int savedMode = sp.getInt("vau_app_dim_mode", 1);
                        int savedBright = sp.getInt("vau_app_dim_val", 128);
                        android.provider.Settings.System.putInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS_MODE, savedMode);
                        android.provider.Settings.System.putInt(cr, android.provider.Settings.System.SCREEN_BRIGHTNESS, savedBright);
                        sp.edit().putBoolean("vau_app_dim_active", false).apply();
                        return true;
                    }
                }
            } catch (Throwable ignored) {
            }
        }
        return false;
    }

    public static boolean applyScreenPowerBrightnessFallback(int mode, boolean powerModeOk) {
        final String statePath = "/data/local/tmp/.vauplay_brightness";
        boolean restoredBrightness = false;
        if (mode == 2) {
            // POWER_MODE_NORMAL: restore saved phone brightness if AAP-style fallback was used
            try {
                File f = new File(statePath);
                if (f.exists()) {
                    String raw = "";
                    try (FileInputStream fis = new FileInputStream(f)) {
                        byte[] b = new byte[128];
                        int n = fis.read(b);
                        if (n > 0) raw = new String(b, 0, n, StandardCharsets.UTF_8).trim();
                    }
                    String[] parts = raw.split(",");
                    if (parts.length == 2) {
                        if (!parts[0].isEmpty() && !"null".equals(parts[0])) {
                            runShellOutput("settings", "put", "system", "screen_brightness_mode", parts[0]);
                            restoredBrightness = true;
                        }
                        if (!parts[1].isEmpty() && !"null".equals(parts[1])) {
                            runShellOutput("settings", "put", "system", "screen_brightness", parts[1]);
                            restoredBrightness = true;
                        }
                    }
                    f.delete();
                }
            } catch (Throwable ignored) {
            }
            return powerModeOk || restoredBrightness;
        }
        if (powerModeOk) {
            return true;
        }
        // POWER_MODE_OFF fallback ported from AAP-Client: dim phone panel to minimum brightness (1)
        try {
            File f = new File(statePath);
            if (!f.exists()) {
                String savedMode = runShellOutput("settings", "get", "system", "screen_brightness_mode");
                String savedBright = runShellOutput("settings", "get", "system", "screen_brightness");
                try (java.io.FileOutputStream fos = new java.io.FileOutputStream(f)) {
                    fos.write((savedMode + "," + savedBright).getBytes(StandardCharsets.UTF_8));
                }
                f.setReadable(true, false);
                f.setWritable(true, false);
            }
            runShellOutput("settings", "put", "system", "screen_brightness_mode", "0");
            runShellOutput("settings", "put", "system", "screen_brightness", "1");
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static void dropRootToShellForLaunchHost() {
        reexecLaunchMainAsShellIfRoot(null);
    }

    public static void reexecLaunchMainAsShellIfRoot(String[] args) {
        try {
            if (android.os.Process.myUid() != 0) {
                return;
            }
            if (Build.VERSION.SDK_INT >= 28) {
                try {
                    Class<?> hab = Class.forName("org.lsposed.hiddenapibypass.HiddenApiBypass");
                    hab.getMethod("addHiddenApiExemptions", String[].class)
                            .invoke(null, (Object) new String[]{"L"});
                } catch (Throwable ignored) {
                }
            }
            android.system.Os.setgid(2000);
            android.system.Os.setuid(2000);
            List<String> argvList = new ArrayList<>();
            argvList.add("/system/bin/app_process");
            argvList.add("/");
            argvList.add("net.prototux.aare.launch.LaunchMain");
            if (args != null) {
                for (String a : args) {
                    if (a != null) {
                        argvList.add(a);
                    }
                }
            }
            String[] argv = argvList.toArray(new String[0]);
            try {
                java.lang.reflect.Method execv = android.system.Os.class.getMethod("execv", String.class, String[].class);
                execv.invoke(null, "/system/bin/app_process", argv);
            } catch (Throwable ignored) {
            }
            Process p = new ProcessBuilder(argv).inheritIO().start();
            System.exit(p.waitFor());
        } catch (Throwable t) {
            Log.w(TAG, "reexecLaunchMainAsShellIfRoot failed", t);
        }
    }

    private static volatile boolean activityThreadPatched = false;

    private static void ensureShellActivityThreadAppInfo(String pkg) {
        if (activityThreadPatched || pkg == null || pkg.isEmpty()) {
            return;
        }
        try {
            Class<?> atCls = Class.forName("android.app.ActivityThread");
            Object at = null;
            try {
                at = atCls.getMethod("currentActivityThread").invoke(null);
            } catch (Throwable ignored) {
            }
            if (at == null) {
                try {
                    at = atCls.getMethod("systemMain").invoke(null);
                } catch (Throwable ignored) {
                }
            }
            if (at == null) {
                return;
            }
            java.lang.reflect.Field boundField = atCls.getDeclaredField("mBoundApplication");
            boundField.setAccessible(true);
            if (boundField.get(at) == null) {
                ApplicationInfo ai = new ApplicationInfo();
                ai.packageName = pkg;
                ai.processName = pkg;
                ai.uid = android.os.Process.myUid();

                Class<?> abdCls = Class.forName("android.app.ActivityThread$AppBindData");
                java.lang.reflect.Constructor<?> ctor = abdCls.getDeclaredConstructor();
                ctor.setAccessible(true);
                Object abd = ctor.newInstance();
                try {
                    java.lang.reflect.Field fAi = abdCls.getDeclaredField("appInfo");
                    fAi.setAccessible(true);
                    fAi.set(abd, ai);
                } catch (Throwable ignored) {
                }
                try {
                    java.lang.reflect.Field fPn = abdCls.getDeclaredField("processName");
                    fPn.setAccessible(true);
                    fPn.set(abd, pkg);
                } catch (Throwable ignored) {
                }
                boundField.set(at, abd);
            }
            activityThreadPatched = true;
        } catch (Throwable t) {
            Log.w(TAG, "ensureShellActivityThreadAppInfo failed", t);
        }
    }

    private static final class ShellPackageContext extends ContextWrapper {
        private final String shellPkg;

        ShellPackageContext(Context base, String pkg) {
            super(base);
            this.shellPkg = pkg;
        }

        @Override
        public Context getApplicationContext() {
            return this;
        }

        @Override
        public String getPackageName() {
            return shellPkg;
        }

        @Override
        public String getOpPackageName() {
            return shellPkg;
        }

        public String getBasePackageName() {
            return shellPkg;
        }

        @Override
        public Context createAttributionContext(String attributionTag) {
            return this;
        }

        @Override
        public Context createDeviceContext(int deviceId) {
            return this;
        }

        @Override
        public android.content.AttributionSource getAttributionSource() {
            if (Build.VERSION.SDK_INT >= 31) {
                try {
                    return new android.content.AttributionSource.Builder(android.os.Process.myUid())
                            .setPackageName(shellPkg)
                            .build();
                } catch (Throwable ignored) {
                }
            }
            return super.getAttributionSource();
        }
    }

    public static Context wrapShellContext(Context baseCtx) {
        if (baseCtx == null) {
            return null;
        }
        int uid = android.os.Process.myUid();
        if (uid != 2000 && uid != 0) {
            return baseCtx;
        }
        if (baseCtx instanceof ShellPackageContext) {
            return baseCtx;
        }
        String pkg = (uid == 0) ? "android" : "com.android.shell";
        ensureShellActivityThreadAppInfo(pkg);
        Context target = baseCtx;
        if (uid == 2000 && !"com.android.shell".equals(baseCtx.getPackageName())) {
            try {
                Context pkgCtx = baseCtx.createPackageContext("com.android.shell", 0);
                if (pkgCtx != null) {
                    target = pkgCtx;
                }
            } catch (Throwable ignored) {
            }
        }
        return new ShellPackageContext(target, pkg);
    }

    public static android.hardware.display.DisplayManager getShellDisplayManager(Context baseCtx) {
        if (baseCtx == null) {
            return null;
        }
        Context wrapped = wrapShellContext(baseCtx);
        try {
            java.lang.reflect.Constructor<android.hardware.display.DisplayManager> ctor =
                    android.hardware.display.DisplayManager.class.getDeclaredConstructor(Context.class);
            ctor.setAccessible(true);
            return ctor.newInstance(wrapped);
        } catch (Throwable t) {
            Log.w(TAG, "DisplayManager(Context) ctor fallback", t);
        }
        return wrapped.getSystemService(android.hardware.display.DisplayManager.class);
    }

    /**
     * Appends extra ADB/Shizuku permission grants for Android 15+ (SDK 35) and Vivo OriginOS.
     */
    public static void appendExtraBridgeGrants(Context ctx, List<Pair<String, String>> cmds) {
        if (ctx == null || cmds == null) {
            return;
        }
        String pkg = ctx.getPackageName();
        cmds.add(new Pair<>("overlay window", "cmd appops set " + pkg + " SYSTEM_ALERT_WINDOW allow"));
        cmds.add(new Pair<>("access notifications", "cmd appops set " + pkg + " ACCESS_NOTIFICATIONS allow"));
        cmds.add(new Pair<>("foreground service", "cmd appops set " + pkg + " START_FOREGROUND allow"));
        if (Build.VERSION.SDK_INT >= 35) {
            cmds.add(new Pair<>("sensitive notifications", "cmd appops set " + pkg + " RECEIVE_SENSITIVE_NOTIFICATIONS allow"));
        }
    }

    /**
     * Recognizes additional phone-preferred media mods (e.g. Morphe YouTube / YT Music).
     */
    public static boolean isExtraPhonePreferredApp(String pkg) {
        if (pkg == null || pkg.isEmpty()) {
            return false;
        }
        return "app.morphe.android.youtube".equals(pkg)
                || "app.morphe.android.apps.youtube.music".equals(pkg)
                || pkg.startsWith("app.morphe.android.");
    }

    /**
     * Resolves a launchable YouTube / YT Music package including stock, Morphe, ReVanced, and Vanced.
     */
    public static String resolveYouTubePackage(Context ctx) {
        String[] candidates = {
            "com.google.android.youtube",
            "app.morphe.android.youtube",
            "app.revanced.android.youtube",
            "app.rvx.android.youtube",
            "com.vanced.android.youtube",
            "com.google.android.apps.youtube.music",
            "app.morphe.android.apps.youtube.music"
        };
        if (ctx != null) {
            try {
                PackageManager pm = ctx.getPackageManager();
                if (pm != null) {
                    for (String cand : candidates) {
                        if (pm.getLaunchIntentForPackage(cand) != null) {
                            return cand;
                        }
                    }
                }
            } catch (Throwable ignored) {
            }
        }
        return "com.google.android.youtube";
    }

    /**
     * Resolves an installed navigation package (supports Google Maps clones such as maps1 & Waze Mod).
     */
    public static String resolveNavPackage(Context ctx) {
        String[] candidates = {
            "com.google.android.apps.maps",
            "com.google.android.apps.maps1",
            PKG_CHISADIN,
            PKG_WAZEMOD_ALT,
            PKG_WAZE,
            "com.vietmap.s2",
            "vn.vietmap.s1"
        };
        if (ctx != null) {
            for (String cand : candidates) {
                if (isPkgInstalled(ctx, cand)) {
                    return cand;
                }
            }
        }
        return "com.google.android.apps.maps";
    }

    private static volatile float sAudioGain = 3.2f;
    private static final Object sPassengerLock = new Object();
    private static MediaPlayer sPassengerPlayer = null;
    private static boolean sPassengerPlayingArrival = false;

    /**
     * Digital AGC + soft-knee limiter on 16-bit little-endian PCM so captured Android audio
     * matches native Android Auto loudness without clipping or distortion at high phone volumes.
     */
    public static void boostPcm16(byte[] buf, int offset, int length) {
        if (buf == null || length < 4 || offset < 0 || offset + length > buf.length) {
            return;
        }
        int end = offset + (length & ~1);
        int maxAbs = 0;
        for (int i = offset; i < end; i += 2) {
            int sample = (short) ((buf[i] & 0xff) | (buf[i + 1] << 8));
            int a = sample < 0 ? -sample : sample;
            if (a > maxAbs) {
                maxAbs = a;
            }
        }
        if (maxAbs <= 16) {
            return;
        }

        // Bring typical captured music (~5,000-10,000 peak) up to ~27,500 peak cleanly (up to +12.5 dB).
        float targetGain = 27500.0f / (float) Math.max(maxAbs, 4200);
        if (targetGain > 4.2f) {
            targetGain = 4.2f;
        } else if (targetGain < 1.2f) {
            targetGain = 1.2f;
        }

        float g = sAudioGain;
        if (targetGain < g) {
            // Fast attack to prevent transient overload
            g = g * 0.35f + targetGain * 0.65f;
        } else {
            // Smooth slow release so quiet passages stay full without pumping
            g = g * 0.96f + targetGain * 0.04f;
        }
        sAudioGain = g;

        final float knee = 25500.0f;
        final float headroom = 7100.0f; // 25500 + 7100 = 32600 max
        for (int i = offset; i < end; i += 2) {
            int raw = (short) ((buf[i] & 0xff) | (buf[i + 1] << 8));
            float scaled = raw * g;
            float absScaled = scaled < 0.0f ? -scaled : scaled;
            int out;
            if (absScaled <= knee) {
                out = (int) scaled;
            } else {
                float over = absScaled - knee;
                float limited = knee + headroom * (over / (over + headroom));
                out = scaled < 0.0f ? (int) (-limited) : (int) limited;
            }
            if (out > 32767) {
                out = 32767;
            } else if (out < -32768) {
                out = -32768;
            }
            buf[i] = (byte) (out & 0xff);
            buf[i + 1] = (byte) ((out >> 8) & 0xff);
        }
    }

    private static Context resolveAppContext() {
        try {
            Class<?> atCls = Class.forName("android.app.ActivityThread");
            Object app = atCls.getMethod("currentApplication").invoke(null);
            if (app instanceof Context) {
                return (Context) app;
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    public static void playPassengerVoice(final boolean arrival) {
        final Context ctx = resolveAppContext();
        if (ctx == null) {
            return;
        }
        final String assetName = arrival ? "passenger_arrival.mp3" : "passenger_greeting.mp3";
        final String label = arrival ? "Đang phát: Chào xuống xe" : "Đang phát: Chào lên xe";

        synchronized (sPassengerLock) {
            boolean wasSamePlaying = false;
            if (sPassengerPlayer != null) {
                try {
                    wasSamePlaying = sPassengerPlayer.isPlaying() && (sPassengerPlayingArrival == arrival);
                } catch (Throwable ignored) {
                }
                try {
                    sPassengerPlayer.stop();
                } catch (Throwable ignored) {
                }
                try {
                    sPassengerPlayer.release();
                } catch (Throwable ignored) {
                }
                sPassengerPlayer = null;
            }
            if (wasSamePlaying) {
                new Handler(Looper.getMainLooper()).post(() ->
                    Toast.makeText(ctx, "Đã dừng lời chào", Toast.LENGTH_SHORT).show());
                return;
            }

            try {
                AssetFileDescriptor afd = ctx.getAssets().openFd(assetName);
                final MediaPlayer mp = new MediaPlayer();
                mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANT)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
                mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                afd.close();
                mp.setVolume(1.0f, 1.0f);
                mp.setOnCompletionListener(player -> {
                    synchronized (sPassengerLock) {
                        if (sPassengerPlayer == player) {
                            sPassengerPlayer = null;
                        }
                    }
                    try {
                        player.release();
                    } catch (Throwable ignored) {
                    }
                });
                mp.setOnErrorListener((player, what, extra) -> {
                    synchronized (sPassengerLock) {
                        if (sPassengerPlayer == player) {
                            sPassengerPlayer = null;
                        }
                    }
                    try {
                        player.release();
                    } catch (Throwable ignored) {
                    }
                    return true;
                });
                mp.prepare();
                mp.start();
                sPassengerPlayer = mp;
                sPassengerPlayingArrival = arrival;
                new Handler(Looper.getMainLooper()).post(() ->
                    Toast.makeText(ctx, label, Toast.LENGTH_SHORT).show());
            } catch (Throwable t) {
                Log.w(TAG, "playPassengerVoice failed: " + assetName, t);
            }
        }
    }
}
