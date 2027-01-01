package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.ui.car.CarUiState;

/**
 * Center 5-Square Quick-Launch + Back Capsule:
 * - Visual order: [ + (slot 2) | + (slot 3) | slot 0 | slot 1 | ← Back ] (preserves existing saved slots 0, 1, 2!).
 * - Unassigned (or uninstalled) slot -> crisp white "+" sign.
 * - Assigned slot -> original full-color app icon (imageTintList = null) + subtle cyan border if active.
 * - Tap "+" -> opens installed app picker -> binds & opens immediately.
 * - Tap assigned -> opens/switches to that app on car VirtualDisplay.
 * - Long-press assigned -> unassign back to "+" or pick another app.
 */
public final class VauPlayRightDockView extends LinearLayout implements VauPlayRightDockPicker.Callback {

    private static final String PREFS = "vauplay_right_dock";
    private static final String KEY_PREFIX = "slot_pkg_";
    private static final int SLOT_COUNT = 4;
    private static final int[] VISUAL_SLOT_ORDER = {2, 3, 0, 1};
    private static final Handler UI = new Handler(Looper.getMainLooper());

    private final float mDp;
    private final FrameLayout[] mTiles = new FrameLayout[SLOT_COUNT];
    private final ImageView[] mIcons = new ImageView[SLOT_COUNT];
    private final TextView[] mPlusViews = new TextView[SLOT_COUNT];
    private final GradientDrawable[] mTileBgs = new GradientDrawable[SLOT_COUNT];
    private final String[] mPackages = new String[SLOT_COUNT];

    private String mActivePkg = "";

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override public View invoke(Context ctx) { return new VauPlayRightDockView(ctx); }
    };

    public static Function1<Context, View> factory() { return FACTORY; }

    public static Function1<View, Unit> updaterFor(final CarUiState state) {
        return new Function1<View, Unit>() {
            @Override public Unit invoke(View v) {
                if (v instanceof VauPlayRightDockView) {
                    ((VauPlayRightDockView) v).bind(state);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayRightDockView(Context ctx) {
        super(ctx);
        mDp = ctx != null ? ctx.getResources().getDisplayMetrics().density : 2.0f;
        setOrientation(HORIZONTAL);
        setGravity(Gravity.CENTER_VERTICAL);
        setClipToPadding(false);

        GradientDrawable capsule = new GradientDrawable();
        capsule.setColor(0xD20F172A);
        capsule.setCornerRadius(18f * mDp);
        capsule.setStroke(Math.max(1, Math.round(1.0f * mDp)), 0x2EFFFFFF);
        setBackground(capsule);
        int padH = Math.round(5f * mDp);
        int padV = Math.round(7f * mDp);
        setPadding(padH, padV, padH, padV);

        int tileSize = Math.round(46f * mDp);
        int gap = Math.round(4f * mDp);

        // 1..4) 4 quick-app "+" slots (extra "+" added in v1.6.0 while preserving saved slots 0, 1, 2!)
        for (int pos = 0; pos < SLOT_COUNT; pos++) {
            final int slotIdx = VISUAL_SLOT_ORDER[pos];
            FrameLayout tile = new FrameLayout(ctx);
            GradientDrawable bg = new GradientDrawable();
            bg.setColor(0xFF1E293B);
            bg.setCornerRadius(13f * mDp);
            bg.setStroke(Math.max(1, Math.round(1.0f * mDp)), 0x2EFFFFFF);
            tile.setBackground(bg);
            tile.setClickable(true);
            tile.setFocusable(false);

            TextView plus = new TextView(ctx);
            plus.setText("+");
            plus.setTextColor(Color.WHITE);
            plus.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22f);
            plus.setGravity(Gravity.CENTER);
            plus.setIncludeFontPadding(false);
            tile.addView(plus, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

            ImageView iv = new ImageView(ctx);
            iv.setImageTintList(null);
            iv.clearColorFilter();
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            int ivSize = Math.round(32f * mDp);
            FrameLayout.LayoutParams ivLp = new FrameLayout.LayoutParams(ivSize, ivSize);
            ivLp.gravity = Gravity.CENTER;
            iv.setVisibility(GONE);
            tile.addView(iv, ivLp);

            tile.setOnClickListener(new OnClickListener() {
                @Override public void onClick(View v) { onSlotClicked(slotIdx); }
            });
            tile.setOnLongClickListener(new OnLongClickListener() {
                @Override public boolean onLongClick(View v) { return onSlotLongClicked(slotIdx); }
            });

            LayoutParams lp = new LayoutParams(tileSize, tileSize);
            lp.rightMargin = gap;
            addView(tile, lp);

            mTiles[slotIdx] = tile;
            mIcons[slotIdx] = iv;
            mPlusViews[slotIdx] = plus;
            mTileBgs[slotIdx] = bg;
        }

        // 4) Back ("Quay lại" -> closes overlays/keyboard or dispatches Back to hosted search/app!)
        FrameLayout backTile = new FrameLayout(ctx);
        GradientDrawable backBg = new GradientDrawable();
        backBg.setColor(0xFF334155);
        backBg.setCornerRadius(13f * mDp);
        backBg.setStroke(Math.max(1, Math.round(1.0f * mDp)), 0x3DFFFFFF);
        backTile.setBackground(backBg);
        backTile.setClickable(true);
        backTile.setFocusable(false);
        backTile.setContentDescription("Quay lại");
        BackIconView backIcon = new BackIconView(ctx);
        int biSize = Math.round(24f * mDp);
        FrameLayout.LayoutParams biLp = new FrameLayout.LayoutParams(biSize, biSize);
        biLp.gravity = Gravity.CENTER;
        backTile.addView(backIcon, biLp);
        backTile.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                VauPlayVip3State.touchDockActivity();
                try {
                    VauPlayBackController.dockBackAction().invoke();
                } catch (Throwable ignored) {}
            }
        });
        LayoutParams backLp = new LayoutParams(tileSize, tileSize);
        addView(backTile, backLp);
        loadAndRefresh();
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        loadAndRefresh();
    }

    public void bind(CarUiState state) {
        String active = "";
        if (state != null) {
            try {
                String p = state.getDashboardNavPkg();
                if (p != null) active = p;
            } catch (Throwable ignored) {
            }
        }
        if (!active.equals(mActivePkg)) {
            mActivePkg = active;
            updateBorders();
        }
    }

    private void loadAndRefresh() {
        Context ctx = getContext();
        if (ctx == null) return;
        SharedPreferences sp = ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        PackageManager pm = ctx.getPackageManager();
        for (int i = 0; i < SLOT_COUNT; i++) {
            String saved = sp.getString(KEY_PREFIX + i, null);
            if (saved != null && !isInstalled(pm, saved)) {
                sp.edit().remove(KEY_PREFIX + i).apply();
                saved = null;
            }
            mPackages[i] = saved;
            renderSlot(pm, i, saved);
        }
        updateBorders();
    }

    private void renderSlot(PackageManager pm, int slot, String pkg) {
        ImageView iv = mIcons[slot];
        TextView plus = mPlusViews[slot];
        if (pkg == null || pkg.isEmpty()) {
            iv.setVisibility(GONE);
            iv.setImageDrawable(null);
            plus.setVisibility(VISIBLE);
            return;
        }
        plus.setVisibility(GONE);
        iv.setVisibility(VISIBLE);
        iv.setImageTintList(null);
        iv.clearColorFilter();
        try {
            Drawable dr = pm.getApplicationIcon(pkg);
            iv.setImageDrawable(dr);
            iv.setImageTintList(null);
            iv.clearColorFilter();
        } catch (Throwable t) {
            // Package missing or broken -> return cleanly to +
            mPackages[slot] = null;
            getContext().getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                    .edit().remove(KEY_PREFIX + slot).apply();
            iv.setVisibility(GONE);
            plus.setVisibility(VISIBLE);
        }
    }

    private void updateBorders() {
        int strokeNormal = Math.max(1, Math.round(1.1f * mDp));
        int strokeActive = Math.max(2, Math.round(1.8f * mDp));
        for (int i = 0; i < SLOT_COUNT; i++) {
            String pkg = mPackages[i];
            boolean isActive = pkg != null && !pkg.isEmpty() && pkg.equals(mActivePkg);
            mTileBgs[i].setStroke(isActive ? strokeActive : strokeNormal, isActive ? 0xFF38BDF8 : 0x3DFFFFFF);
            mTileBgs[i].setColor(isActive ? 0xD4172554 : 0xBA0F172A);
        }
    }

    private void onSlotClicked(int slot) {
        VauPlayVip3State.touchDockActivity();
        String pkg = mPackages[slot];
        if (pkg == null || pkg.isEmpty() || !isInstalled(getContext().getPackageManager(), pkg)) {
            if (pkg != null) onSlotCleared(slot);
            VauPlayRightDockPicker.showAppGrid(this, slot, this);
            return;
        }
        openQuickApp(pkg);
    }

    private boolean onSlotLongClicked(int slot) {
        VauPlayVip3State.touchDockActivity();
        String pkg = mPackages[slot];
        if (pkg == null || pkg.isEmpty()) {
            VauPlayRightDockPicker.showAppGrid(this, slot, this);
            return true;
        }
        String label = resolveLabel(getContext().getPackageManager(), pkg);
        VauPlayRightDockPicker.showLongPressMenu(this, slot, pkg, label, this);
        return true;
    }

    @Override
    public void onAppPicked(int slot, String packageName) {
        if (slot < 0 || slot >= SLOT_COUNT || packageName == null) return;
        getContext().getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit().putString(KEY_PREFIX + slot, packageName).apply();
        mPackages[slot] = packageName;
        renderSlot(getContext().getPackageManager(), slot, packageName);
        updateBorders();
        openQuickApp(packageName);
    }

    @Override
    public void onSlotCleared(int slot) {
        if (slot < 0 || slot >= SLOT_COUNT) return;
        getContext().getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit().remove(KEY_PREFIX + slot).apply();
        mPackages[slot] = null;
        renderSlot(getContext().getPackageManager(), slot, null);
        updateBorders();
    }

    private void openQuickApp(final String pkg) {
        Context ctx = getContext();
        if (ctx == null || pkg == null || pkg.isEmpty()) return;
        if (!isInstalled(ctx.getPackageManager(), pkg)) {
            loadAndRefresh();
            Toast.makeText(ctx, "Ứng dụng đã bị gỡ cài đặt", Toast.LENGTH_SHORT).show();
            return;
        }
        if ("com.google.android.apps.maps".equals(pkg) || "org.ungoogled.android.apps.maps.microg1".equals(pkg)) {
            VauPlayWazeSpeedBridge.ensureWazeModStartedWithMaps(ctx);
        }
        try {
            if (VauPlayVip3State.isMapHudYoutubeLarge()) {
                VauPlayVip3State.toggleMapHudYoutubeLarge();
            }
            VauPlayVip3State.closeMapHudYoutube();
            Object rt = VauPlayVip3State.getCarRuntime();
            android.util.Log.i("VauPlayRightDock", "openQuickApp pkg=" + pkg + " rt=" + (rt != null));
            if (rt != null) {
                Object actions = rt.getClass().getMethod("getActions").invoke(rt);
                if (actions != null) {
                    actions.getClass().getMethod("setDashboardNavPkg", String.class).invoke(actions, pkg);
                    mActivePkg = pkg;
                    updateBorders();
                    return;
                }
            }
        } catch (Throwable ignored) {
        }
        // Fallback: safe external display launch
        VauPlaySafety.launchAppSafely(ctx, pkg, -1);
    }

    public static String resolveCustomDashboardLabelIfInstalled(Context ctx, String preferredPkg) {
        if (ctx == null || preferredPkg == null) return null;
        String pkg = preferredPkg.trim();
        if (pkg.isEmpty()) return null;
        try {
            PackageManager pm = ctx.getPackageManager();
            if (!isInstalled(pm, pkg)) return null;
            return resolveLabel(pm, pkg);
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static boolean isInstalled(PackageManager pm, String pkg) {
        if (pm == null || pkg == null || pkg.isEmpty()) return false;
        try {
            if (pm.getLaunchIntentForPackage(pkg) != null) return true;
        } catch (Throwable ignored) {
        }
        try {
            pm.getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static final class HomeIconView extends View {
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path mPath = new Path();

        HomeIconView(Context ctx) {
            super(ctx);
        }

        @Override protected void onDraw(Canvas c) {
            super.onDraw(c);
            float w = getWidth();
            float h = getHeight();
            if (w <= 2 || h <= 2) return;
            float cx = w * 0.5f;

            // Filled crisp sky-blue rounded house silhouette with door cutout illusion
            mPaint.setStyle(Paint.Style.STROKE);
            mPaint.setStrokeWidth(Math.max(2f, w * 0.105f));
            mPaint.setStrokeJoin(Paint.Join.ROUND);
            mPaint.setStrokeCap(Paint.Cap.ROUND);
            mPaint.setColor(0xFF7DD3FC);

            // Roof
            mPath.reset();
            mPath.moveTo(w * 0.13f, h * 0.49f);
            mPath.lineTo(cx, h * 0.15f);
            mPath.lineTo(w * 0.87f, h * 0.49f);
            c.drawPath(mPath, mPaint);

            // Walls + base
            mPath.reset();
            mPath.moveTo(w * 0.24f, h * 0.44f);
            mPath.lineTo(w * 0.24f, h * 0.83f);
            mPath.lineTo(w * 0.76f, h * 0.83f);
            mPath.lineTo(w * 0.76f, h * 0.44f);
            c.drawPath(mPath, mPaint);

            // Center door
            mPaint.setStyle(Paint.Style.FILL);
            mPaint.setColor(0xFF7DD3FC);
            c.drawRoundRect(w * 0.42f, h * 0.58f, w * 0.58f, h * 0.83f, w * 0.04f, w * 0.04f, mPaint);
        }
    }

    private static final class BackIconView extends View {
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path mPath = new Path();

        BackIconView(Context ctx) {
            super(ctx);
        }

        @Override protected void onDraw(Canvas c) {
            super.onDraw(c);
            float w = getWidth();
            float h = getHeight();
            if (w <= 2 || h <= 2) return;
            mPaint.setStyle(Paint.Style.STROKE);
            mPaint.setStrokeWidth(Math.max(2.2f, w * 0.115f));
            mPaint.setStrokeJoin(Paint.Join.ROUND);
            mPaint.setStrokeCap(Paint.Cap.ROUND);
            mPaint.setColor(Color.WHITE);
            float cy = h * 0.5f;
            // Shaft
            c.drawLine(w * 0.22f, cy, w * 0.80f, cy, mPaint);
            // Arrowhead
            mPath.reset();
            mPath.moveTo(w * 0.48f, h * 0.22f);
            mPath.lineTo(w * 0.19f, cy);
            mPath.lineTo(w * 0.48f, h * 0.78f);
            c.drawPath(mPath, mPaint);
        }
    }

    private static String resolveLabel(PackageManager pm, String pkg) {
        try {
            ApplicationInfo ai = pm.getApplicationInfo(pkg, 0);
            CharSequence c = pm.getApplicationLabel(ai);
            return c != null ? c.toString() : pkg;
        } catch (Throwable ignored) {
            return pkg;
        }
    }
}
