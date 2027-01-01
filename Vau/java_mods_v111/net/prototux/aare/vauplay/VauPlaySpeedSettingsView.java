package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;

import androidx.compose.runtime.MutableState;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.Settings;
import net.prototux.aare.car.VietmapSpeed;

/**
 * Rich Speed Settings View embedded inside Compose SpeedBubbleSettings:
 *  - Section 1: 2 visual app cards with real app icons (Waze vs Vietmap Live)
 *  - Section 2: 8 visual LuxCar-style speed display preview cards (grid 4x2)
 *  - Section 3: 3 size pills (Nhỏ / Vừa / Lớn)
 */
public final class VauPlaySpeedSettingsView extends LinearLayout {
    private static final int GOLD = 0xFFF2B32B;
    private static final int GOLD_BG = 0xFF28200D;
    private static final int CARD_BG = 0xFF161A22;
    private static final int CARD_STROKE = 0xFF2A313D;
    private static final int TEXT_MAIN = 0xFFF3F4F6;
    private static final int TEXT_MUTED = 0xFF9CA3AF;

    private static final String[] WAZE_CANDIDATES = {
            "com.chisadin.linhtinh", "com.chisadin.wazemod", "com.waze"
    };
    private static final String PKG_VIETMAP = "vn.vietmap.live";

    private Settings mSettings;
    private MutableState<String> mStyleState;
    private MutableState<String> mSizeState;

    private final int mDp;
    private LinearLayout mWazeCard;
    private LinearLayout mVietmapCard;
    private TextView mWazeStatusTv;
    private TextView mVietmapStatusTv;
    private final List<LinearLayout> mStyleCards = new ArrayList<>();
    private final List<TextView> mStyleLabels = new ArrayList<>();
    private final List<TextView> mSizePills = new ArrayList<>();
    private final String[] mSizeKeys = {"small", "medium", "large"};
    private final String[] mSizeLabels = {"Nhỏ", "Vừa", "Lớn"};

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlaySpeedSettingsView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(
            final Settings settings,
            final MutableState<String> styleState,
            final MutableState<String> sizeState
    ) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlaySpeedSettingsView) {
                    ((VauPlaySpeedSettingsView) view).bind(settings, styleState, sizeState);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlaySpeedSettingsView(Context context) {
        super(context);
        mDp = Math.max(1, Math.round(context.getResources().getDisplayMetrics().density));
        setOrientation(VERTICAL);
        setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        setPadding(0, dp(4), 0, dp(4));

        buildAppPickerSection(context);
        buildStyleGridSection(context);
        buildSizeSection(context);
        refreshSelection();
    }

    private void buildAppPickerSection(final Context ctx) {
        TextView hdr = makeSectionTitle(ctx, "Chọn ứng dụng cảnh báo tốc độ");
        addView(hdr);

        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(HORIZONTAL);
        LayoutParams rlp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        rlp.bottomMargin = dp(12);
        row.setLayoutParams(rlp);

        mWazeStatusTv = makeMutedTv(ctx, "", 11);
        mVietmapStatusTv = makeMutedTv(ctx, "", 11);

        String resolvedWazePkg = findFirstInstalled(ctx, WAZE_CANDIDATES);
        if (resolvedWazePkg == null) resolvedWazePkg = WAZE_CANDIDATES[0];
        final String targetWazePkg = resolvedWazePkg;

        mWazeCard = makeAppCard(
                ctx,
                "Waze",
                loadAppOrFallbackIcon(ctx, WAZE_CANDIDATES, true),
                mWazeStatusTv,
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        onPickSpeedApp(targetWazePkg, "Waze");
                    }
                }
        );
        LayoutParams wlp = new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
        wlp.rightMargin = dp(8);
        row.addView(mWazeCard, wlp);

        mVietmapCard = makeAppCard(
                ctx,
                "Vietmap Live",
                loadAppOrFallbackIcon(ctx, new String[]{PKG_VIETMAP}, false),
                mVietmapStatusTv,
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        onPickSpeedApp(PKG_VIETMAP, "Vietmap Live");
                    }
                }
        );
        LayoutParams vlp = new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
        row.addView(mVietmapCard, vlp);

        addView(row);
    }

    private LinearLayout makeAppCard(
            Context ctx,
            String title,
            Drawable icon,
            TextView statusTv,
            OnClickListener listener
    ) {
        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(dp(12), dp(12), dp(12), dp(12));
        card.setClickable(true);
        card.setFocusable(true);
        card.setOnClickListener(listener);

        ImageView iv = new ImageView(ctx);
        iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
        iv.setImageDrawable(icon);
        LayoutParams ilp = new LayoutParams(dp(42), dp(42));
        ilp.rightMargin = dp(10);
        card.addView(iv, ilp);

        LinearLayout texts = new LinearLayout(ctx);
        texts.setOrientation(VERTICAL);
        TextView titleTv = new TextView(ctx);
        titleTv.setText(title);
        titleTv.setTextColor(TEXT_MAIN);
        titleTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        titleTv.setTypeface(Typeface.DEFAULT_BOLD);
        titleTv.setSingleLine(true);
        texts.addView(titleTv);
        texts.addView(statusTv);

        card.addView(texts, new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f));
        return card;
    }

    private void onPickSpeedApp(String pkg, String label) {
        Context ctx = getContext();
        VauPlayMods.setSpeedAppPackage(ctx, pkg);
        VauPlayWazeSpeedBridge.switchSpeedSource(ctx);
        try {
            VietmapSpeed.INSTANCE.retry(ctx);
        } catch (Throwable ignored) {
        }
        refreshSelection();
        boolean installed = isPackageInstalled(ctx, pkg);
        String msg = installed
                ? ("Đã chọn nguồn tốc độ: " + label)
                : ("Đã chọn " + label + " (chưa cài đặt trên máy)");
        Toast.makeText(ctx, msg, Toast.LENGTH_SHORT).show();
    }

    private void buildStyleGridSection(Context ctx) {
        TextView hdr = makeSectionTitle(ctx, "Chọn 1 trong 8 kiểu hiển thị");
        addView(hdr);

        mStyleCards.clear();
        mStyleLabels.clear();

        String[] keys = VauPlaySpeedBubbleView.STYLE_KEYS;
        String[] labels = VauPlaySpeedBubbleView.STYLE_LABELS_VI;

        // 2 rows x 4 columns (all 8 LuxCar styles cleanly visible)
        for (int rowIdx = 0; rowIdx < 2; rowIdx++) {
            LinearLayout row = new LinearLayout(ctx);
            row.setOrientation(HORIZONTAL);
            LayoutParams rlp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
            rlp.bottomMargin = dp(8);
            row.setLayoutParams(rlp);

            for (int col = 0; col < 4; col++) {
                final int idx = rowIdx * 4 + col;
                final String styleKey = keys[idx];
                String styleLabel = labels[idx];

                LinearLayout card = new LinearLayout(ctx);
                card.setOrientation(VERTICAL);
                card.setGravity(Gravity.CENTER);
                card.setPadding(dp(4), dp(8), dp(4), dp(8));
                card.setClickable(true);
                card.setFocusable(true);
                card.setOnClickListener(new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        selectStyle(styleKey);
                    }
                });

                FrameLayout previewWrap = new FrameLayout(ctx);
                LayoutParams pwp = new LayoutParams(LayoutParams.MATCH_PARENT, dp(56));
                pwp.bottomMargin = dp(6);
                previewWrap.setLayoutParams(pwp);

                VauPlaySpeedBubbleView preview = new VauPlaySpeedBubbleView(ctx);
                float unitDp = ("panel".equals(styleKey) || "strip".equals(styleKey))
                        ? 34f
                        : ("column".equals(styleKey) ? 25f : 42f);
                preview.setPreview(styleKey, unitDp, 57, 60, false, "350 m");
                FrameLayout.LayoutParams flp = new FrameLayout.LayoutParams(
                        FrameLayout.LayoutParams.WRAP_CONTENT,
                        FrameLayout.LayoutParams.WRAP_CONTENT,
                        Gravity.CENTER
                );
                previewWrap.addView(preview, flp);
                card.addView(previewWrap);

                TextView lbl = new TextView(ctx);
                lbl.setText(styleLabel);
                lbl.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.2f);
                lbl.setTypeface(Typeface.DEFAULT_BOLD);
                lbl.setGravity(Gravity.CENTER);
                lbl.setSingleLine(true);
                lbl.setTextColor(TEXT_MAIN);
                card.addView(lbl);

                LayoutParams clp = new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
                if (col < 3) clp.rightMargin = dp(6);
                row.addView(card, clp);

                mStyleCards.add(card);
                mStyleLabels.add(lbl);
            }
            addView(row);
        }
    }

    private void buildSizeSection(Context ctx) {
        TextView hdr = makeSectionTitle(ctx, "Kích cỡ");
        LayoutParams hlp = (LayoutParams) hdr.getLayoutParams();
        hlp.topMargin = dp(6);
        addView(hdr);

        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(HORIZONTAL);
        LayoutParams rlp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        rlp.bottomMargin = dp(6);
        row.setLayoutParams(rlp);

        mSizePills.clear();
        for (int i = 0; i < mSizeKeys.length; i++) {
            final String key = mSizeKeys[i];
            TextView pill = new TextView(ctx);
            pill.setText(mSizeLabels[i]);
            pill.setGravity(Gravity.CENTER);
            pill.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
            pill.setTypeface(Typeface.DEFAULT_BOLD);
            pill.setPadding(dp(8), dp(10), dp(8), dp(10));
            pill.setClickable(true);
            pill.setFocusable(true);
            pill.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View v) {
                    selectSize(key);
                }
            });

            LayoutParams plp = new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
            if (i < mSizeKeys.length - 1) plp.rightMargin = dp(8);
            row.addView(pill, plp);
            mSizePills.add(pill);
        }
        addView(row);
    }

    public void bind(Settings settings, MutableState<String> styleState, MutableState<String> sizeState) {
        mSettings = settings;
        mStyleState = styleState;
        mSizeState = sizeState;
        refreshSelection();
    }

    private void selectStyle(String styleKey) {
        if (mSettings != null) {
            mSettings.setVietmapStyle(styleKey);
        }
        if (mStyleState != null) {
            mStyleState.setValue(styleKey);
        }
        refreshSelection();
    }

    private void selectSize(String sizeKey) {
        if (mSettings != null) {
            mSettings.setVietmapSize(sizeKey);
        }
        if (mSizeState != null) {
            mSizeState.setValue(sizeKey);
        }
        refreshSelection();
    }

    private void refreshSelection() {
        Context ctx = getContext();
        String curPkg = "";
        try {
            curPkg = VauPlayMods.getSpeedAppPackage(ctx);
        } catch (Throwable ignored) {
        }
        boolean isVietmapSelected = PKG_VIETMAP.equals(curPkg);
        boolean isWazeSelected = !isVietmapSelected;

        boolean wazeInstalled = findFirstInstalled(ctx, WAZE_CANDIDATES) != null;
        boolean vietmapInstalled = isPackageInstalled(ctx, PKG_VIETMAP);

        if (mWazeStatusTv != null) {
            mWazeStatusTv.setText(wazeInstalled ? "Đã cài · Sẵn sàng" : "Chưa cài");
            mWazeStatusTv.setTextColor(wazeInstalled ? 0xFF34D399 : TEXT_MUTED);
        }
        if (mVietmapStatusTv != null) {
            mVietmapStatusTv.setText(vietmapInstalled ? "Đã cài · Sẵn sàng" : "Chưa cài");
            mVietmapStatusTv.setTextColor(vietmapInstalled ? 0xFF34D399 : TEXT_MUTED);
        }
        if (mWazeCard != null) applyCardBorder(mWazeCard, isWazeSelected, 14);
        if (mVietmapCard != null) applyCardBorder(mVietmapCard, isVietmapSelected, 14);

        String activeStyle = "sign";
        if (mStyleState != null && mStyleState.getValue() != null) {
            activeStyle = VauPlaySpeedBubbleView.normalizeStyle(mStyleState.getValue());
        } else if (mSettings != null) {
            activeStyle = VauPlaySpeedBubbleView.normalizeStyle(mSettings.getVietmapStyle());
        }
        for (int i = 0; i < mStyleCards.size(); i++) {
            boolean sel = VauPlaySpeedBubbleView.STYLE_KEYS[i].equals(activeStyle);
            applyCardBorder(mStyleCards.get(i), sel, 12);
            mStyleLabels.get(i).setTextColor(sel ? GOLD : TEXT_MAIN);
        }

        String activeSize = "medium";
        if (mSizeState != null && mSizeState.getValue() != null) {
            activeSize = mSizeState.getValue();
        } else if (mSettings != null) {
            activeSize = mSettings.getVietmapSize();
        }
        for (int i = 0; i < mSizePills.size(); i++) {
            boolean sel = mSizeKeys[i].equals(activeSize);
            applyCardBorder(mSizePills.get(i), sel, 99);
            mSizePills.get(i).setTextColor(sel ? GOLD : TEXT_MAIN);
        }
    }

    private void applyCardBorder(View v, boolean selected, int radiusDp) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(selected ? GOLD_BG : CARD_BG);
        gd.setCornerRadius(dp(radiusDp));
        gd.setStroke(selected ? dp(2) : dp(1), selected ? GOLD : CARD_STROKE);
        v.setBackground(gd);
    }

    private TextView makeSectionTitle(Context ctx, String txt) {
        TextView tv = new TextView(ctx);
        tv.setText(txt);
        tv.setTextColor(TEXT_MAIN);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        LayoutParams lp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = dp(8);
        tv.setLayoutParams(lp);
        return tv;
    }

    private TextView makeMutedTv(Context ctx, String txt, int sp) {
        TextView tv = new TextView(ctx);
        tv.setText(txt);
        tv.setTextColor(TEXT_MUTED);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        tv.setSingleLine(true);
        return tv;
    }

    private static String findFirstInstalled(Context ctx, String[] pkgs) {
        for (String p : pkgs) {
            if (isPackageInstalled(ctx, p)) return p;
        }
        return null;
    }

    private static boolean isPackageInstalled(Context ctx, String pkg) {
        if (ctx == null || pkg == null || pkg.isEmpty()) return false;
        try {
            ctx.getPackageManager().getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private Drawable loadAppOrFallbackIcon(Context ctx, String[] pkgs, boolean isWaze) {
        PackageManager pm = ctx.getPackageManager();
        if (pm != null) {
            for (String p : pkgs) {
                try {
                    return pm.getApplicationIcon(p);
                } catch (Throwable ignored) {
                }
            }
        }
        return createFallbackAppIcon(ctx, isWaze);
    }

    private Drawable createFallbackAppIcon(Context ctx, boolean isWaze) {
        int s = dp(48);
        Bitmap bmp = Bitmap.createBitmap(s, s, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        RectF r = new RectF(0, 0, s, s);
        if (isWaze) {
            p.setColor(0xFF0099FF);
            c.drawRoundRect(r, s * 0.24f, s * 0.24f, p);
            p.setColor(Color.WHITE);
            c.drawCircle(s * 0.50f, s * 0.48f, s * 0.28f, p);
            p.setColor(0xFF1E293B);
            c.drawCircle(s * 0.42f, s * 0.44f, s * 0.045f, p);
            c.drawCircle(s * 0.58f, s * 0.44f, s * 0.045f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(s * 0.05f);
            p.setStrokeCap(Paint.Cap.ROUND);
            c.drawArc(new RectF(s * 0.38f, s * 0.42f, s * 0.62f, s * 0.62f), 20f, 140f, false, p);
        } else {
            p.setColor(0xFF0F9D58);
            c.drawRoundRect(r, s * 0.24f, s * 0.24f, p);
            p.setColor(Color.WHITE);
            p.setTextAlign(Paint.Align.CENTER);
            p.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
            p.setTextSize(s * 0.48f);
            Paint.FontMetrics fm = p.getFontMetrics();
            c.drawText("V", s * 0.5f, s * 0.5f - (fm.ascent + fm.descent) * 0.5f, p);
        }
        return new BitmapDrawable(ctx.getResources(), bmp);
    }

    private int dp(int v) {
        return v * mDp;
    }
}
