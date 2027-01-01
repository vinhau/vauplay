package net.prototux.aare.vauplay;

import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.lang.reflect.Method;
import java.util.Calendar;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;

/**
 * Luxury dark obsidian-blue showroom Home screen for VauPlay Auto phone UI:
 * - Full-bleed dark-blue sports coupe showroom backdrop (res/drawable-nodpi/vau_hero_car.jpg)
 * - Greeting header + "VauPlay Auto" + live status pill ("• Đang chờ xe" / "• Đã kết nối")
 * - Connection state headline + subtitle
 * - Glossy metallic blue primary button: "Thiết lập lên màn hình ô tô"
 * - Dark frosted metallic slate secondary button: "Xem trước màn hình xe"
 * - Side-by-side 50/50 glass cards:
 *     Left:  "Tự kiểm tra & Vá lỗi" (shield icon + real 1-tap diagnostic & auto-fix)
 *     Right: "Thiết lập nhanh" (live x/3 cyan circular progress ring + opens Setup Wizard)
 */
public final class VauPlayShowroomHomeView extends FrameLayout {

    private final float mDensity;
    private final Handler mUi = new Handler(Looper.getMainLooper());
    private Function0<Unit> mOnSetup;
    private Object mProjState;
    private Bitmap mHeroBmp;

    private TextView mGreetingTv;
    private TextView mPillTv;
    private View mPillDot;
    private TextView mStatusTitleTv;
    private TextView mStatusSubTv;
    private ProgressRingView mRingView;
    private TextView mQuickSubTv;

    private boolean mConnected = false;
    private int mReadyCount = 1;

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            VauPlayShowroomHomeView v = new VauPlayShowroomHomeView(ctx);
            v.setLayoutParams(new ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT));
            return v;
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(final Function0<Unit> onSetup, final Object projState) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View v) {
                if (v instanceof VauPlayShowroomHomeView) {
                    ((VauPlayShowroomHomeView) v).bind(onSetup, projState);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayShowroomHomeView(Context ctx) {
        super(ctx);
        mDensity = ctx.getResources().getDisplayMetrics().density;
        setBackgroundColor(0xFF060B14);
        loadHeroBitmap(ctx);
        buildUi(ctx);
        refreshLiveState();
    }

    private void loadHeroBitmap(Context ctx) {
        try {
            java.io.InputStream is = ctx.getAssets().open("vau_hero_car.jpg");
            try {
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
                mHeroBmp = BitmapFactory.decodeStream(is, null, opts);
            } finally {
                try { is.close(); } catch (Throwable ignored) {}
            }
            if (mHeroBmp != null) return;
        } catch (Throwable ignored) {
        }
        try {
            int resId = ctx.getResources().getIdentifier("vau_hero_car", "drawable", ctx.getPackageName());
            if (resId != 0) {
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
                mHeroBmp = BitmapFactory.decodeResource(ctx.getResources(), resId, opts);
            }
        } catch (Throwable ignored) {
        }
    }

    public void bind(Function0<Unit> onSetup, Object projState) {
        mOnSetup = onSetup;
        mProjState = projState;
        refreshLiveState();
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        refreshLiveState();
    }

    private int dp(float v) {
        return Math.round(v * mDensity);
    }

    private void buildUi(final Context ctx) {
        // 1) Full-bleed Hero Showroom Backdrop
        View heroCanvas = new HeroBackdropView(ctx);
        addView(heroCanvas, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));

        // 2) Scrollable Foreground Content (respects status bar + tall/short phones cleanly)
        ScrollView sv = new ScrollView(ctx);
        sv.setVerticalScrollBarEnabled(false);
        sv.setOverScrollMode(OVER_SCROLL_NEVER);
        sv.setFillViewport(true);

        LinearLayout root = new LinearLayout(ctx);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), getStatusBarTopPad(ctx) + dp(10), dp(16), dp(12));

        // Header Row: Greeting + VauPlay Auto | Status Pill
        LinearLayout header = new LinearLayout(ctx);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);

        LinearLayout titleCol = new LinearLayout(ctx);
        titleCol.setOrientation(LinearLayout.VERTICAL);
        mGreetingTv = new TextView(ctx);
        mGreetingTv.setText(computeGreeting());
        mGreetingTv.setTextColor(0xFFC2D2E6);
        mGreetingTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f);
        mGreetingTv.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL));
        titleCol.addView(mGreetingTv);

        TextView brandTv = new TextView(ctx);
        brandTv.setText("VauPlay Auto");
        brandTv.setTextColor(Color.WHITE);
        brandTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 27f);
        brandTv.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        brandTv.setPadding(0, dp(1), 0, 0);
        titleCol.addView(brandTv);

        header.addView(titleCol, new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f));

        // Right Pill: "• Đang chờ xe"
        LinearLayout pill = new LinearLayout(ctx);
        pill.setOrientation(LinearLayout.HORIZONTAL);
        pill.setGravity(Gravity.CENTER_VERTICAL);
        pill.setPadding(dp(13), dp(7), dp(14), dp(7));
        GradientDrawable pillBg = new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0xC0182B44, 0xCC0D1B2E});
        pillBg.setCornerRadius(dp(99));
        pillBg.setStroke(dp(1), 0x556AB8FA);
        pill.setBackground(pillBg);

        mPillDot = new View(ctx);
        GradientDrawable dotBg = new GradientDrawable();
        dotBg.setShape(GradientDrawable.OVAL);
        dotBg.setColor(0xFF4CC3FF);
        mPillDot.setBackground(dotBg);
        LinearLayout.LayoutParams dotLp = new LinearLayout.LayoutParams(dp(8), dp(8));
        dotLp.rightMargin = dp(7);
        pill.addView(mPillDot, dotLp);

        mPillTv = new TextView(ctx);
        mPillTv.setText("Đang chờ xe");
        mPillTv.setTextColor(0xFFEAF3FC);
        mPillTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        mPillTv.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        pill.addView(mPillTv);

        header.addView(pill, new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT));
        root.addView(header, new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        // Car Showroom Spacer (responsive to screen HEIGHT so it looks balanced in BOTH portrait and landscape!)
        int screenH = ctx.getResources().getDisplayMetrics().heightPixels;
        int screenW = ctx.getResources().getDisplayMetrics().widthPixels;
        boolean isLandscape = screenW > screenH;
        int spacerPx = isLandscape
                ? Math.max(dp(120), Math.round(screenH * 0.26f))
                : Math.max(dp(165), Math.min(dp(250), Math.round(screenH * 0.26f)));
        View carSpacer = new View(ctx);
        LinearLayout.LayoutParams spLp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, spacerPx);
        root.addView(carSpacer, spLp);

        // Connection Status Block
        mStatusTitleTv = new TextView(ctx);
        mStatusTitleTv.setText("Chưa kết nối");
        mStatusTitleTv.setTextColor(Color.WHITE);
        mStatusTitleTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 26f);
        mStatusTitleTv.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        mStatusTitleTv.setGravity(Gravity.CENTER_HORIZONTAL);
        root.addView(mStatusTitleTv, new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        mStatusSubTv = new TextView(ctx);
        mStatusSubTv.setText("Cắm USB Android Auto hoặc kết nối không dây với xe");
        mStatusSubTv.setTextColor(0xFF9FB4CC);
        mStatusSubTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        mStatusSubTv.setGravity(Gravity.CENTER_HORIZONTAL);
        LinearLayout.LayoutParams subLp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        subLp.topMargin = dp(3);
        subLp.bottomMargin = dp(14);
        root.addView(mStatusSubTv, subLp);

        // Primary Glossy Blue Pill Button: "Thiết lập lên màn hình ô tô"
        View btnSetup = makePillButton(ctx, "Thiết lập lên màn hình ô tô", true, new OnClickListener() {
            @Override
            public void onClick(View v) {
                triggerSetupWizard(ctx);
            }
        });
        LinearLayout.LayoutParams b1Lp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, dp(50));
        b1Lp.bottomMargin = dp(9);
        root.addView(btnSetup, b1Lp);

        // Secondary Dark Frosted Glass Pill Button: "Xem trước màn hình xe"
        View btnPreview = makePillButton(ctx, "Xem trước màn hình xe", false, new OnClickListener() {
            @Override
            public void onClick(View v) {
                openCarPreview(ctx);
            }
        });
        LinearLayout.LayoutParams b2Lp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, dp(50));
        b2Lp.bottomMargin = dp(14);
        root.addView(btnPreview, b2Lp);

        // Bottom 50/50 Glass Cards Row
        LinearLayout cardsRow = new LinearLayout(ctx);
        cardsRow.setOrientation(LinearLayout.HORIZONTAL);
        cardsRow.setBaselineAligned(false);

        // Left Card: Tự kiểm tra & Vá lỗi
        View diagCard = makeDiagCard(ctx);
        LinearLayout.LayoutParams c1Lp = new LinearLayout.LayoutParams(0, LayoutParams.MATCH_PARENT, 1f);
        c1Lp.rightMargin = dp(5);
        cardsRow.addView(diagCard, c1Lp);

        // Right Card: Thiết lập nhanh
        View quickCard = makeQuickCard(ctx);
        LinearLayout.LayoutParams c2Lp = new LinearLayout.LayoutParams(0, LayoutParams.MATCH_PARENT, 1f);
        c2Lp.leftMargin = dp(5);
        cardsRow.addView(quickCard, c2Lp);

        root.addView(cardsRow, new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, dp(178)));

        sv.addView(root, new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        addView(sv, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
    }

    private int getStatusBarTopPad(Context ctx) {
        try {
            int id = ctx.getResources().getIdentifier("status_bar_height", "dimen", "android");
            if (id > 0) return ctx.getResources().getDimensionPixelSize(id);
        } catch (Throwable ignored) {
        }
        return dp(28);
    }

    private View makePillButton(Context ctx, String label, final boolean primary, OnClickListener click) {
        LinearLayout btn = new LinearLayout(ctx);
        btn.setOrientation(LinearLayout.HORIZONTAL);
        btn.setGravity(Gravity.CENTER);
        btn.setClickable(true);
        btn.setFocusable(true);
        btn.setOnClickListener(click);

        GradientDrawable bg = primary
                ? new GradientDrawable(
                        GradientDrawable.Orientation.TOP_BOTTOM,
                        new int[]{0xFF2889DA, 0xFF0E589A, 0xFF093159})
                : new GradientDrawable(
                        GradientDrawable.Orientation.TOP_BOTTOM,
                        new int[]{0xCC22324A, 0xD8111D2E, 0xE60A1320});
        bg.setCornerRadius(dp(99));
        bg.setStroke(dp(1), primary ? 0xAA7CD2FF : 0x4D8BB8E6);
        btn.setBackground(bg);

        View icon = new PillIconView(ctx, primary);
        LinearLayout.LayoutParams icLp = new LinearLayout.LayoutParams(dp(20), dp(20));
        icLp.rightMargin = dp(9);
        btn.addView(icon, icLp);

        TextView tv = new TextView(ctx);
        tv.setText(label);
        tv.setTextColor(Color.WHITE);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15.5f);
        tv.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        btn.addView(tv);
        return btn;
    }

    private GradientDrawable glassCardBg() {
        GradientDrawable bg = new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0xCC122238, 0xD80A1526, 0xE607101E});
        bg.setCornerRadius(dp(20));
        bg.setStroke(dp(1), 0x446AB0F5);
        return bg;
    }

    private View makeDiagCard(final Context ctx) {
        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(14), dp(14), dp(14), dp(13));
        card.setBackground(glassCardBg());

        // Circular shield-check badge
        View badge = new ShieldBadgeView(ctx);
        LinearLayout.LayoutParams bdLp = new LinearLayout.LayoutParams(dp(42), dp(42));
        bdLp.bottomMargin = dp(10);
        card.addView(badge, bdLp);

        TextView title = new TextView(ctx);
        title.setText("Tự kiểm tra & Vá lỗi");
        title.setTextColor(Color.WHITE);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f);
        title.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        card.addView(title);

        TextView sub = new TextView(ctx);
        sub.setText("Quét nhật ký, ADB & sửa lỗi 1 chạm");
        sub.setTextColor(0xFF9EB3CB);
        sub.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
        sub.setLineSpacing(dp(1.5f), 1f);
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, 0, 1f);
        slp.topMargin = dp(4);
        card.addView(sub, slp);

        TextView checkBtn = new TextView(ctx);
        checkBtn.setText("Kiểm tra");
        checkBtn.setTextColor(0xFFEAF3FC);
        checkBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        checkBtn.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        checkBtn.setGravity(Gravity.CENTER);
        checkBtn.setClickable(true);
        GradientDrawable btnBg = new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0x99203A58, 0xBB102238});
        btnBg.setCornerRadius(dp(99));
        btnBg.setStroke(dp(1), 0x667CC4FA);
        checkBtn.setBackground(btnBg);
        checkBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                runQuickSelfCheck(ctx);
            }
        });
        card.addView(checkBtn, new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, dp(36)));
        return card;
    }

    private View makeQuickCard(final Context ctx) {
        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(14), dp(14), dp(14), dp(13));
        card.setBackground(glassCardBg());
        card.setClickable(true);
        card.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                triggerSetupWizard(ctx);
            }
        });

        mRingView = new ProgressRingView(ctx);
        LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(dp(44), dp(44));
        rp.bottomMargin = dp(10);
        card.addView(mRingView, rp);

        TextView title = new TextView(ctx);
        title.setText("Thiết lập nhanh");
        title.setTextColor(Color.WHITE);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f);
        title.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        card.addView(title);

        mQuickSubTv = new TextView(ctx);
        mQuickSubTv.setText("Thiết lập quyền & kết nối Android Auto");
        mQuickSubTv.setTextColor(0xFF9EB3CB);
        mQuickSubTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
        mQuickSubTv.setLineSpacing(dp(1.5f), 1f);
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, 0, 1f);
        slp.topMargin = dp(4);
        card.addView(mQuickSubTv, slp);

        TextView arrow = new TextView(ctx);
        arrow.setText("→");
        arrow.setTextColor(0xFF4CC3FF);
        arrow.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20f);
        arrow.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        arrow.setGravity(Gravity.END | Gravity.BOTTOM);
        card.addView(arrow, new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, dp(32)));
        return card;
    }

    private String computeGreeting() {
        int h = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        if (h < 12) return "Chào buổi sáng";
        if (h < 18) return "Chào buổi chiều";
        return "Chào buổi tối";
    }

    private void refreshLiveState() {
        Context ctx = getContext();
        if (ctx == null) return;

        boolean connected = isProjectionConnected(mProjState);
        mConnected = connected;
        if (mGreetingTv != null) mGreetingTv.setText(computeGreeting());
        if (mPillTv != null) mPillTv.setText(connected ? "Đã kết nối" : "Đang chờ xe");
        if (mPillDot != null) {
            GradientDrawable dotBg = new GradientDrawable();
            dotBg.setShape(GradientDrawable.OVAL);
            dotBg.setColor(connected ? 0xFF22C55E : 0xFF4CC3FF);
            mPillDot.setBackground(dotBg);
        }
        if (mStatusTitleTv != null) {
            mStatusTitleTv.setText(connected ? "Đã kết nối" : "Chưa kết nối");
        }
        if (mStatusSubTv != null) {
            mStatusSubTv.setText(connected
                    ? "Android Auto đang chạy sẵn sàng trên màn hình xe"
                    : "Cắm USB Android Auto hoặc kết nối không dây với xe");
        }

        // Compute real live readiness (out of 3)
        int ready = 0;
        if (isNotifListenerEnabled(ctx)) ready++;
        if (canDrawOverlays(ctx)) ready++;
        if (isWazeOrAdbReady(ctx)) ready++;
        mReadyCount = ready;
        if (mRingView != null) {
            mRingView.setProgress(ready, 3);
        }
        if (mQuickSubTv != null) {
            mQuickSubTv.setText(ready >= 3
                    ? "Đã sẵn sàng 3/3 — chỉ cần cắm xe để chạy"
                    : "Thiết lập quyền & kết nối Android Auto");
        }
    }

    private static boolean isProjectionConnected(Object st) {
        if (st == null) return false;
        try {
            Method m = st.getClass().getMethod("getConnected");
            return Boolean.TRUE.equals(m.invoke(st));
        } catch (Throwable ignored) {
        }
        try {
            String s = st.toString().toLowerCase();
            return s.contains("connected=true") || s.contains("state=connected") || s.contains("projecting=true");
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static boolean isNotifListenerEnabled(Context ctx) {
        try {
            String flat = Settings.Secure.getString(ctx.getContentResolver(), "enabled_notification_listeners");
            return flat != null && flat.contains(ctx.getPackageName());
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static boolean canDrawOverlays(Context ctx) {
        try {
            return Settings.canDrawOverlays(ctx);
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static boolean isWazeOrAdbReady(Context ctx) {
        try {
            if (VauPlayWazeSpeedBridge.getLastSpeedKmh() != null || VauPlayWazeSpeedBridge.getLastLimitKmh() != null) {
                return true;
            }
            Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
            Object inst = adbCls.getField("INSTANCE").get(null);
            Object ok = adbCls.getMethod("isConnected").invoke(inst);
            if (Boolean.TRUE.equals(ok)) return true;
        } catch (Throwable ignored) {
        }
        return false;
    }

    private void triggerSetupWizard(Context ctx) {
        if (mOnSetup != null) {
            try {
                mOnSetup.invoke();
                return;
            } catch (Throwable ignored) {
            }
        }
        Toast.makeText(ctx, "Đang mở thiết lập...", Toast.LENGTH_SHORT).show();
    }

    private void openCarPreview(Context ctx) {
        try {
            Intent i = new Intent();
            i.setClassName(ctx.getPackageName(), "net.prototux.aare.ui.CarPreviewActivity");
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(i);
        } catch (Throwable t) {
            Toast.makeText(ctx, "Không mở được xem trước: " + t.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    private void runQuickSelfCheck(final Context ctx) {
        Toast.makeText(ctx, "Đang quét hệ thống & ADB...", Toast.LENGTH_SHORT).show();
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                final boolean nlOk = isNotifListenerEnabled(ctx);
                final boolean ovOk = canDrawOverlays(ctx);
                boolean adbOk = false;
                try {
                    Class<?> adbCls = Class.forName("net.prototux.aare.launch.AdbBridge");
                    Object inst = adbCls.getField("INSTANCE").get(null);
                    Method shellM = adbCls.getMethod("shell", Context.class, String.class, long.class);
                    Object r = shellM.invoke(inst, ctx.getApplicationContext(), "echo OK", 1800L);
                    adbOk = r != null && r.toString().contains("OK");
                    if (adbOk) {
                        // Auto-grant POST_NOTIFICATIONS on all installed nav apps!
                        PackageManager pm = ctx.getPackageManager();
                        String[] pkgs = {
                                "com.google.android.apps.maps",
                                "org.ungoogled.android.apps.maps.microg1",
                                "com.chisadin.linhtinh",
                                "com.waze"
                        };
                        for (String p : pkgs) {
                            try {
                                pm.getPackageInfo(p, 0);
                                shellM.invoke(inst, ctx.getApplicationContext(),
                                        "pm grant " + p + " android.permission.POST_NOTIFICATIONS 2>/dev/null; "
                                                + "appops set " + p + " POST_NOTIFICATION allow 2>/dev/null",
                                        2000L);
                            } catch (Throwable ignored) {}
                        }
                    }
                } catch (Throwable ignored) {
                }
                final boolean fAdb = adbOk;
                mUi.post(new Runnable() {
                    @Override
                    public void run() {
                        refreshLiveState();
                        String msg = (nlOk ? "✓ " : "✗ ") + "Quyền đọc thông báo dẫn đường\n"
                                + (ovOk ? "✓ " : "✗ ") + "Quyền hiển thị nổi trên ứng dụng khác\n"
                                + (fAdb ? "✓ " : "✗ ") + "Cầu nối ADB nội bộ (đã tự vá quyền Maps/Waze)";
                        try {
                            AlertDialog.Builder b = new AlertDialog.Builder(ctx, android.R.style.Theme_DeviceDefault_Dialog_Alert);
                            b.setTitle("Kết quả tự kiểm tra");
                            b.setMessage(msg);
                            b.setPositiveButton("Đóng", null);
                            if (!nlOk || !ovOk || !fAdb) {
                                b.setNeutralButton("Thiết lập ngay", new android.content.DialogInterface.OnClickListener() {
                                    @Override
                                    public void onClick(android.content.DialogInterface d, int w) {
                                        triggerSetupWizard(ctx);
                                    }
                                });
                            }
                            b.show();
                        } catch (Throwable ignored) {
                            Toast.makeText(ctx, msg, Toast.LENGTH_LONG).show();
                        }
                    }
                });
            }
        }, "vau-self-check");
        t.setDaemon(true);
        t.start();
    }

    // ---- Custom Vector / Showroom Views ----

    private final class HeroBackdropView extends View {
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        private final Rect mSrc = new Rect();
        private final RectF mDst = new RectF();

        HeroBackdropView(Context ctx) {
            super(ctx);
        }

        @Override
        protected void onDraw(Canvas c) {
            super.onDraw(c);
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;

            c.drawColor(0xFF060B14);

            // Place the showroom car photo across the top 52% of the screen, centered directly on the dark-blue coupe!
            float heroH = Math.min(h * 0.56f, w * 0.88f);
            if (mHeroBmp != null && !mHeroBmp.isRecycled()) {
                int bw = mHeroBmp.getWidth();
                int bh = mHeroBmp.getHeight();
                float scale = Math.max((float) w / bw, heroH / bh);
                // On tall portrait screens, zoom slightly so the coupe fills cleanly left-to-right
                if (h > w) {
                    scale = Math.max(scale, (w * 1.38f) / bw);
                }
                float drawW = bw * scale;
                float drawH = bh * scale;
                // In luxury_navy_coupe_showroom_v2, the coupe is centered around (0.63*bw, 0.54*bh)
                float left = (w * 0.50f) - (0.63f * drawW);
                // Clamp so we never leave empty bars on left/right edges
                if (left > 0f) left = 0f;
                if (left + drawW < w) left = w - drawW;
                float top = (heroH * 0.56f) - (0.54f * drawH);
                if (top > 0f) top = 0f;
                mSrc.set(0, 0, bw, bh);
                mDst.set(left, top, left + drawW, top + drawH);
                c.drawBitmap(mHeroBmp, mSrc, mDst, mPaint);
            } else {
                // Fallback radial showroom ambient glow if bitmap ever unavailable
                mPaint.setShader(new LinearGradient(0, 0, 0, heroH, 0xFF0D213B, 0xFF060B14, Shader.TileMode.CLAMP));
                c.drawRect(0, 0, w, heroH, mPaint);
                mPaint.setShader(null);
            }

            // Soft top vignette so greeting + "VauPlay Auto" pop sharply
            mPaint.setShader(new LinearGradient(
                    0, 0, 0, heroH * 0.36f,
                    0xCC050911, 0x00050911, Shader.TileMode.CLAMP));
            c.drawRect(0, 0, w, heroH * 0.36f, mPaint);
            mPaint.setShader(null);

            // Smooth bottom fade into solid obsidian-navy (#060B14) behind status text & cards
            mPaint.setShader(new LinearGradient(
                    0, heroH * 0.72f, 0, heroH * 1.04f,
                    0x00060B14, 0xFF060B14, Shader.TileMode.CLAMP));
            c.drawRect(0, heroH * 0.72f, w, heroH * 1.04f, mPaint);
            mPaint.setShader(null);

            // Fill remainder below hero cleanly
            mPaint.setColor(0xFF060B14);
            c.drawRect(0, heroH * 1.04f, w, h, mPaint);
        }
    }

    private final class PillIconView extends View {
        private final boolean mIsLink;
        private final Paint mP = new Paint(Paint.ANTI_ALIAS_FLAG);

        PillIconView(Context ctx, boolean isLink) {
            super(ctx);
            mIsLink = isLink;
            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeCap(Paint.Cap.ROUND);
            mP.setStrokeJoin(Paint.Join.ROUND);
            mP.setColor(Color.WHITE);
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float r = Math.min(w, h) * 0.42f;
            mP.setStrokeWidth(Math.max(1.8f, 1.9f * mDensity));
            if (mIsLink) {
                // Chain link icon
                c.drawRoundRect(new RectF(cx - r * 0.95f, cy - r * 0.36f, cx + r * 0.08f, cy + r * 0.36f), r * 0.36f, r * 0.36f, mP);
                c.drawRoundRect(new RectF(cx - r * 0.08f, cy - r * 0.36f, cx + r * 0.95f, cy + r * 0.36f), r * 0.36f, r * 0.36f, mP);
            } else {
                // Car display monitor icon
                c.drawRoundRect(new RectF(cx - r * 0.92f, cy - r * 0.68f, cx + r * 0.92f, cy + r * 0.48f), r * 0.22f, r * 0.22f, mP);
                c.drawLine(cx - r * 0.44f, cy + r * 0.78f, cx + r * 0.44f, cy + r * 0.78f, mP);
                c.drawLine(cx, cy + r * 0.48f, cx, cy + r * 0.78f, mP);
            }
        }
    }

    private final class ShieldBadgeView extends View {
        private final Paint mP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path mPath = new Path();

        ShieldBadgeView(Context ctx) {
            super(ctx);
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float R = Math.min(w, h) * 0.48f;

            mP.setStyle(Paint.Style.FILL);
            mP.setColor(0x382B82D9);
            c.drawCircle(cx, cy, R, mP);
            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeWidth(Math.max(1f, 1.1f * mDensity));
            mP.setColor(0x7058B8FF);
            c.drawCircle(cx, cy, R - 1f, mP);

            // Shield outline
            float s = R * 0.52f;
            mPath.reset();
            mPath.moveTo(cx, cy - s);
            mPath.lineTo(cx + s * 0.85f, cy - s * 0.62f);
            mPath.lineTo(cx + s * 0.78f, cy + s * 0.12f);
            mPath.quadTo(cx + s * 0.62f, cy + s * 0.75f, cx, cy + s);
            mPath.quadTo(cx - s * 0.62f, cy + s * 0.75f, cx - s * 0.78f, cy + s * 0.12f);
            mPath.lineTo(cx - s * 0.85f, cy - s * 0.62f);
            mPath.close();
            mP.setStrokeWidth(Math.max(1.6f, 1.8f * mDensity));
            mP.setColor(0xFF5DC8FF);
            c.drawPath(mPath, mP);

            // Check mark
            mPath.reset();
            mPath.moveTo(cx - s * 0.34f, cy + s * 0.02f);
            mPath.lineTo(cx - s * 0.06f, cy + s * 0.32f);
            mPath.lineTo(cx + s * 0.38f, cy - s * 0.24f);
            mP.setStrokeCap(Paint.Cap.ROUND);
            mP.setStrokeJoin(Paint.Join.ROUND);
            c.drawPath(mPath, mP);
        }
    }

    private final class ProgressRingView extends View {
        private int mCur = 1;
        private int mMax = 3;
        private final Paint mP = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF mOval = new RectF();

        ProgressRingView(Context ctx) {
            super(ctx);
        }

        void setProgress(int cur, int max) {
            mCur = Math.max(0, Math.min(max, cur));
            mMax = Math.max(1, max);
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float sw = 3.2f * mDensity;
            float R = Math.min(w, h) * 0.45f - sw * 0.5f;
            mOval.set(cx - R, cy - R, cx + R, cy + R);

            mP.setStyle(Paint.Style.STROKE);
            mP.setStrokeWidth(sw);
            mP.setStrokeCap(Paint.Cap.ROUND);
            mP.setColor(0x386DA8DF);
            c.drawOval(mOval, mP);

            mP.setColor(mCur >= mMax ? 0xFF22C55E : 0xFF4CC3FF);
            float sweep = (mCur / (float) mMax) * 360f;
            c.drawArc(mOval, -90f, Math.max(12f, sweep), false, mP);

            mP.setStyle(Paint.Style.FILL);
            mP.setColor(0xFFEAF3FC);
            mP.setTextAlign(Paint.Align.CENTER);
            mP.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
            mP.setTextSize(12.5f * mDensity);
            c.drawText(mCur + "/" + mMax, cx, cy + mP.getTextSize() * 0.36f, mP);
        }
    }
}
