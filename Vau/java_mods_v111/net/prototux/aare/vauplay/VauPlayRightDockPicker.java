package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Installed Apps Grid Picker & Slot Action Prompt for the Right 3-Square Dock.
 * Attaches inside the active display's root ViewGroup (works on Phone & Head-Unit VirtualDisplay)
 * and loads app icons asynchronously with imageTintList = null to preserve full colors.
 */
public final class VauPlayRightDockPicker {

    public interface Callback {
        void onAppPicked(int slot, String packageName);
        void onSlotCleared(int slot);
    }

    private static final class AppItem {
        final String pkg;
        final String label;
        AppItem(String p, String l) { pkg = p; label = l; }
    }

    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static WeakReference<ViewGroup> sRoot = new WeakReference<>(null);
    private static WeakReference<View> sOverlay = new WeakReference<>(null);

    private VauPlayRightDockPicker() {}

    public static boolean isOpen() {
        View v = sOverlay.get();
        return v != null && v.getParent() != null;
    }

    public static void close() {
        View v = sOverlay.get();
        ViewGroup r = sRoot.get();
        if (v != null) {
            if (r != null) {
                try { r.removeView(v); } catch (Throwable ignored) {}
            } else if (v.getParent() instanceof ViewGroup) {
                try { ((ViewGroup) v.getParent()).removeView(v); } catch (Throwable ignored) {}
            }
        }
        sOverlay = new WeakReference<>(null);
        sRoot = new WeakReference<>(null);
    }

    public static void showLongPressMenu(final View anchor, final int slot, final String pkg, final String label, final Callback cb) {
        close();
        if (anchor == null) return;
        ViewGroup root = VauPlayDestSearchOverlay.resolveWindowRoot(anchor, anchor.getContext());
        if (root == null) return;

        final Context ctx = root.getContext();
        final float d = ctx.getResources().getDisplayMetrics().density;

        FrameLayout backdrop = new FrameLayout(ctx);
        backdrop.setBackgroundColor(0x8804070E);
        backdrop.setClickable(true);
        backdrop.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { close(); }
        });

        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xF5111827);
        bg.setCornerRadius(16f * d);
        bg.setStroke(Math.max(1, Math.round(1.2f * d)), 0x5560A5FA);
        card.setBackground(bg);
        int pad = Math.round(16f * d);
        card.setPadding(pad, pad, pad, pad);
        card.setClickable(true);

        TextView title = new TextView(ctx);
        title.setText("Ô " + (slot + 1) + ": " + (label != null && !label.isEmpty() ? label : pkg));
        title.setTextColor(Color.WHITE);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);
        title.setPadding(0, 0, 0, Math.round(12f * d));
        card.addView(title);

        TextView changeBtn = makeMenuButton(ctx, d, "Đổi ứng dụng khác", 0xFF2563EB, Color.WHITE);
        changeBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                close();
                showAppGrid(anchor, slot, cb);
            }
        });
        LinearLayout.LayoutParams lp1 = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp1.bottomMargin = Math.round(8f * d);
        card.addView(changeBtn, lp1);

        TextView removeBtn = makeMenuButton(ctx, d, "Gỡ ứng dụng (trả về dấu +)", 0xFFDC2626, Color.WHITE);
        removeBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                close();
                if (cb != null) cb.onSlotCleared(slot);
            }
        });
        card.addView(removeBtn, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        FrameLayout.LayoutParams clp = new FrameLayout.LayoutParams(Math.round(300f * d), ViewGroup.LayoutParams.WRAP_CONTENT);
        clp.gravity = Gravity.CENTER;
        backdrop.addView(card, clp);

        sRoot = new WeakReference<>(root);
        sOverlay = new WeakReference<View>(backdrop);
        root.addView(backdrop, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    public static void showAppGrid(View anchor, final int slot, final Callback cb) {
        close();
        if (anchor == null) return;
        final ViewGroup root = VauPlayDestSearchOverlay.resolveWindowRoot(anchor, anchor.getContext());
        if (root == null) return;

        final Context ctx = root.getContext();
        final float d = ctx.getResources().getDisplayMetrics().density;

        FrameLayout backdrop = new FrameLayout(ctx);
        backdrop.setBackgroundColor(0x9904070E);
        backdrop.setClickable(true);
        backdrop.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { close(); }
        });

        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xF5111827);
        bg.setCornerRadius(18f * d);
        bg.setStroke(Math.max(1, Math.round(1.2f * d)), 0x5560A5FA);
        card.setBackground(bg);
        int pad = Math.round(14f * d);
        card.setPadding(pad, pad, pad, pad);
        card.setClickable(true);

        // Header row
        LinearLayout header = new LinearLayout(ctx);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(ctx);
        title.setText("Chọn ứng dụng gán vào ô " + (slot + 1));
        title.setTextColor(Color.WHITE);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15.5f);
        header.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        TextView closeTv = new TextView(ctx);
        closeTv.setText("✕");
        closeTv.setTextColor(0xFF94A3B8);
        closeTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16f);
        closeTv.setPadding(Math.round(10f * d), Math.round(4f * d), Math.round(6f * d), Math.round(4f * d));
        closeTv.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { close(); }
        });
        header.addView(closeTv);
        card.addView(header);

        ScrollView sv = new ScrollView(ctx);
        LinearLayout.LayoutParams svLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.round(250f * d));
        svLp.topMargin = Math.round(10f * d);

        final GridLayout grid = new GridLayout(ctx);
        grid.setColumnCount(4);
        sv.addView(grid, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        card.addView(sv, svLp);

        int maxW = Math.min(Math.round(540f * d), Math.round(root.getWidth() * 0.86f));
        if (maxW < Math.round(320f * d)) maxW = Math.round(420f * d);
        FrameLayout.LayoutParams clp = new FrameLayout.LayoutParams(maxW, ViewGroup.LayoutParams.WRAP_CONTENT);
        clp.gravity = Gravity.CENTER;
        backdrop.addView(card, clp);

        sRoot = new WeakReference<>(root);
        sOverlay = new WeakReference<View>(backdrop);
        root.addView(backdrop, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // Load installed launcher apps on background thread cleanly
        final String selfPkg = ctx.getPackageName();
        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                final List<AppItem> items = new ArrayList<>();
                try {
                    PackageManager pm = ctx.getPackageManager();
                    Intent main = new Intent(Intent.ACTION_MAIN, null);
                    main.addCategory(Intent.CATEGORY_LAUNCHER);
                    List<ResolveInfo> ris = pm.queryIntentActivities(main, 0);
                    List<String> seen = new ArrayList<>();
                    for (ResolveInfo ri : ris) {
                        if (ri.activityInfo == null) continue;
                        String pkg = ri.activityInfo.packageName;
                        if (pkg == null || pkg.equals(selfPkg) || seen.contains(pkg)) continue;
                        seen.add(pkg);
                        CharSequence lbl = ri.loadLabel(pm);
                        items.add(new AppItem(pkg, lbl != null ? lbl.toString() : pkg));
                    }
                    Collections.sort(items, new Comparator<AppItem>() {
                        @Override public int compare(AppItem a, AppItem b) {
                            return a.label.compareToIgnoreCase(b.label);
                        }
                    });
                } catch (Throwable ignored) {
                }

                UI.post(new Runnable() {
                    @Override public void run() {
                        if (!isOpen()) return;
                        buildGridCells(ctx, d, grid, items, slot, cb);
                    }
                });
            }
        }, "vau-app-picker");
        t.setDaemon(true);
        t.start();
    }

    private static void buildGridCells(final Context ctx, float d, GridLayout grid, List<AppItem> items, final int slot, final Callback cb) {
        final PackageManager pm = ctx.getPackageManager();
        for (final AppItem item : items) {
            LinearLayout cell = new LinearLayout(ctx);
            cell.setOrientation(LinearLayout.VERTICAL);
            cell.setGravity(Gravity.CENTER_HORIZONTAL);
            cell.setPadding(Math.round(6f * d), Math.round(8f * d), Math.round(6f * d), Math.round(8f * d));
            GradientDrawable cellBg = new GradientDrawable();
            cellBg.setColor(0x14FFFFFF);
            cellBg.setCornerRadius(12f * d);
            cell.setBackground(cellBg);

            final ImageView iv = new ImageView(ctx);
            iv.setImageTintList(null);
            iv.clearColorFilter();
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            int icSz = Math.round(40f * d);
            cell.addView(iv, new LinearLayout.LayoutParams(icSz, icSz));

            TextView tv = new TextView(ctx);
            tv.setText(item.label);
            tv.setTextColor(0xFFE2E8F0);
            tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f);
            tv.setGravity(Gravity.CENTER);
            tv.setMaxLines(1);
            tv.setEllipsize(android.text.TextUtils.TruncateAt.END);
            LinearLayout.LayoutParams tvLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            tvLp.topMargin = Math.round(4f * d);
            cell.addView(tv, tvLp);

            cell.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    close();
                    if (cb != null) cb.onAppPicked(slot, item.pkg);
                }
            });

            GridLayout.LayoutParams glp = new GridLayout.LayoutParams();
            glp.width = 0;
            glp.columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f);
            int m = Math.round(4f * d);
            glp.setMargins(m, m, m, m);
            grid.addView(cell, glp);

            // Async icon decode so scrolling stays butter-smooth
            Thread it = new Thread(new Runnable() {
                @Override public void run() {
                    try {
                        final Drawable dr = pm.getApplicationIcon(item.pkg);
                        UI.post(new Runnable() {
                            @Override public void run() {
                                if (dr != null && isOpen()) {
                                    iv.setImageTintList(null);
                                    iv.clearColorFilter();
                                    iv.setImageDrawable(dr);
                                }
                            }
                        });
                    } catch (Throwable ignored) {
                    }
                }
            });
            it.setDaemon(true);
            it.start();
        }
    }

    private static TextView makeMenuButton(Context ctx, float d, String txt, int bgColor, int fgColor) {
        TextView tv = new TextView(ctx);
        tv.setText(txt);
        tv.setTextColor(fgColor);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        tv.setGravity(Gravity.CENTER);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(bgColor);
        bg.setCornerRadius(10f * d);
        tv.setBackground(bg);
        tv.setPadding(Math.round(12f * d), Math.round(11f * d), Math.round(12f * d), Math.round(11f * d));
        return tv;
    }
}
