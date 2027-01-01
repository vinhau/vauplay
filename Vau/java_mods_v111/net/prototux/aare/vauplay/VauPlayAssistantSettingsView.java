package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;

import androidx.compose.runtime.MutableState;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import net.prototux.aare.Settings;
import net.prototux.aare.host.AssistantApp;

/**
 * LuxCar-inspired Voice Assistant Settings View ("Ra lệnh bằng giọng nói"):
 * - Highlighted gold card: "Trợ lý VAUPLAY" + [Nên dùng] + robot avatar
 * - "Giống như trên điện thoại" card
 * - Installed voice assistant apps
 * - Toggles for Floating Robot Orb & Vietnamese TTS replies
 */
public final class VauPlayAssistantSettingsView extends LinearLayout {
    private static final int GOLD = 0xFFF2B32B;
    private static final int GOLD_CARD_BG = 0xFF1A150B;
    private static final int BADGE_BG = 0xFF423210;
    private static final int CARD_BG = 0xFF151921;
    private static final int CARD_STROKE = 0xFF2B323E;
    private static final int TEXT_MAIN = 0xFFF3F4F6;
    private static final int TEXT_MUTED = 0xFF9CA3AF;

    private static final String VAL_BUILTIN = "aare:voice";

    private Settings mSettings;
    private MutableState<String> mSelectedState;
    private String mPhoneDefault;
    private List<AssistantApp> mApps = new ArrayList<>();

    private final int mDp;
    private final LinearLayout mCardsContainer;
    private final Switch mOrbSwitch;
    private final Switch mTtsSwitch;

    private static final Function1<Context, View> FACTORY = new Function1<Context, View>() {
        @Override
        public View invoke(Context ctx) {
            return new VauPlayAssistantSettingsView(ctx);
        }
    };

    public static Function1<Context, View> factory() {
        return FACTORY;
    }

    public static Function1<View, Unit> updaterFor(
            final String phoneDefault,
            final Settings settings,
            final List<AssistantApp> apps,
            final MutableState<String> selectedState
    ) {
        return new Function1<View, Unit>() {
            @Override
            public Unit invoke(View view) {
                if (view instanceof VauPlayAssistantSettingsView) {
                    ((VauPlayAssistantSettingsView) view).bind(phoneDefault, settings, apps, selectedState);
                }
                return Unit.INSTANCE;
            }
        };
    }

    public VauPlayAssistantSettingsView(Context context) {
        super(context);
        mDp = Math.max(1, Math.round(context.getResources().getDisplayMetrics().density));
        setOrientation(VERTICAL);
        setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        setPadding(0, dp(2), 0, dp(4));

        TextView subtitle = new TextView(context);
        subtitle.setText("Bấm nút micro thì mở");
        subtitle.setTextColor(TEXT_MUTED);
        subtitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        LayoutParams slp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        slp.bottomMargin = dp(10);
        addView(subtitle, slp);

        mCardsContainer = new LinearLayout(context);
        mCardsContainer.setOrientation(VERTICAL);
        addView(mCardsContainer, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        // Toggles card matching LuxCar UX controls
        LinearLayout optCard = new LinearLayout(context);
        optCard.setOrientation(VERTICAL);
        optCard.setPadding(dp(14), dp(10), dp(14), dp(10));
        GradientDrawable og = new GradientDrawable();
        og.setColor(CARD_BG);
        og.setCornerRadius(dp(14));
        og.setStroke(dp(1), CARD_STROKE);
        optCard.setBackground(og);
        LayoutParams olp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        olp.topMargin = dp(4);
        olp.bottomMargin = dp(10);

        mOrbSwitch = new Switch(context);
        mTtsSwitch = new Switch(context);
        optCard.addView(makeSwitchRow(
                context,
                "Hiện quả cầu AI ✦ nổi trên màn xe",
                "Kéo thả tự do, chạm để ra lệnh ngay",
                mOrbSwitch,
                VauPlayLuxAiOrb.isFloatingOrbEnabled(context),
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        boolean next = !mOrbSwitch.isChecked();
                        mOrbSwitch.setChecked(next);
                        VauPlayLuxAiOrb.setFloatingOrbEnabled(getContext(), next);
                    }
                },
                true
        ));

        View divider = new View(context);
        divider.setBackgroundColor(0xFF232934);
        LayoutParams dlp = new LayoutParams(LayoutParams.MATCH_PARENT, Math.max(1, dp(1)));
        dlp.topMargin = dp(6);
        dlp.bottomMargin = dp(6);
        optCard.addView(divider, dlp);

        optCard.addView(makeSwitchRow(
                context,
                "Đọc câu trả lời bằng giọng nói",
                "Phát phản hồi tiếng Việt qua loa xe",
                mTtsSwitch,
                VauPlayLuxAiOrb.isTtsEnabled(context),
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        boolean next = !mTtsSwitch.isChecked();
                        mTtsSwitch.setChecked(next);
                        VauPlayLuxAiOrb.setTtsEnabled(getContext(), next);
                    }
                },
                false
        ));
        addView(optCard, olp);

        TextView hint = new TextView(context);
        hint.setText("Thử nói: \"Chỉ đường tới…\", \"Phát bài…\", \"Chia đôi màn hình\", \"Tốc độ hiện tại\".");
        hint.setTextColor(TEXT_MUTED);
        hint.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        addView(hint);
    }

    private LinearLayout makeSwitchRow(
            final Context ctx,
            String title,
            String sub,
            final Switch sw,
            boolean initial,
            final OnClickListener rowClick,
            final boolean isOrb
    ) {
        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(0, dp(4), 0, dp(4));
        row.setClickable(true);

        LinearLayout texts = new LinearLayout(ctx);
        texts.setOrientation(VERTICAL);
        TextView t = new TextView(ctx);
        t.setText(title);
        t.setTextColor(TEXT_MAIN);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        texts.addView(t);

        TextView s = new TextView(ctx);
        s.setText(sub);
        s.setTextColor(TEXT_MUTED);
        s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
        texts.addView(s);

        row.addView(texts, new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f));

        sw.setChecked(initial);
        sw.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                boolean val = sw.isChecked();
                if (isOrb) {
                    VauPlayLuxAiOrb.setFloatingOrbEnabled(ctx, val);
                } else {
                    VauPlayLuxAiOrb.setTtsEnabled(ctx, val);
                }
            }
        });
        row.setOnClickListener(rowClick);
        row.addView(sw);
        return row;
    }

    public void bind(
            String phoneDefault,
            Settings settings,
            List<AssistantApp> apps,
            MutableState<String> selectedState
    ) {
        mPhoneDefault = phoneDefault;
        mSettings = settings;
        mApps = apps != null ? apps : new ArrayList<AssistantApp>();
        mSelectedState = selectedState;
        mOrbSwitch.setChecked(VauPlayLuxAiOrb.isFloatingOrbEnabled(getContext()));
        mTtsSwitch.setChecked(VauPlayLuxAiOrb.isTtsEnabled(getContext()));
        rebuildCards();
    }

    private String currentSelection() {
        if (mSelectedState != null) {
            return mSelectedState.getValue();
        }
        return mSettings != null ? mSettings.getAssistantPackage() : VAL_BUILTIN;
    }

    private void choose(String value) {
        if (mSettings != null) {
            mSettings.setAssistantPackage(value);
        }
        if (mSelectedState != null) {
            mSelectedState.setValue(value);
        }
        rebuildCards();
        if (VAL_BUILTIN.equals(value)) {
            Toast.makeText(getContext(), "Đã chọn Trợ lý VAUPLAY", Toast.LENGTH_SHORT).show();
        }
    }

    private void rebuildCards() {
        mCardsContainer.removeAllViews();
        Context ctx = getContext();
        String sel = currentSelection();

        // Card 1: Trợ lý VAUPLAY [Nên dùng]
        boolean builtinSel = VAL_BUILTIN.equals(sel);
        mCardsContainer.addView(makeChoiceCard(
                ctx,
                "Trợ lý VAUPLAY",
                "Nên dùng",
                "Trả lời ngay trên màn xe, nghe bằng micro của xe",
                makeRobotView(ctx),
                builtinSel,
                true,
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        choose(VAL_BUILTIN);
                    }
                }
        ));

        // Card 2: Giống như trên điện thoại
        boolean phoneSel = (sel == null);
        String phoneSub = "Chưa đặt trợ lý mặc định trên điện thoại";
        if (mPhoneDefault != null && !mPhoneDefault.isEmpty()) {
            phoneSub = mPhoneDefault;
            for (AssistantApp app : mApps) {
                if (mPhoneDefault.equals(app.getPackageName())) {
                    phoneSub = app.getLabel();
                    break;
                }
            }
        }
        mCardsContainer.addView(makeChoiceCard(
                ctx,
                "Giống như trên điện thoại",
                null,
                phoneSub,
                makePhoneBadgeView(ctx),
                phoneSel,
                false,
                new OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        choose(null);
                    }
                }
        ));

        // Card 3+: Installed assistant apps
        for (final AssistantApp app : mApps) {
            final String pkg = app.getPackageName();
            boolean appSel = pkg.equals(sel);
            String sub = app.getHasCarApp()
                    ? "Trên màn hình xe, dùng micro của xe"
                    : "Mở trên điện thoại";
            View iconView = makeBitmapBadgeView(ctx, app.getIcon(), app.getLabel());
            mCardsContainer.addView(makeChoiceCard(
                    ctx,
                    app.getLabel(),
                    null,
                    sub,
                    iconView,
                    appSel,
                    false,
                    new OnClickListener() {
                        @Override
                        public void onClick(View v) {
                            choose(pkg);
                        }
                    }
            ));
        }
    }

    private LinearLayout makeChoiceCard(
            Context ctx,
            String title,
            String badgeText,
            String subtitle,
            View leftIcon,
            boolean selected,
            boolean isRecommended,
            OnClickListener listener
    ) {
        LinearLayout card = new LinearLayout(ctx);
        card.setOrientation(HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(dp(14), dp(14), dp(14), dp(14));
        card.setClickable(true);
        card.setFocusable(true);
        card.setOnClickListener(listener);

        GradientDrawable gd = new GradientDrawable();
        gd.setColor(selected ? GOLD_CARD_BG : CARD_BG);
        gd.setCornerRadius(dp(16));
        gd.setStroke(selected ? dp(2) : dp(1), selected ? GOLD : CARD_STROKE);
        card.setBackground(gd);

        LayoutParams clp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        clp.bottomMargin = dp(10);
        card.setLayoutParams(clp);

        LayoutParams ilp = new LayoutParams(dp(48), dp(48));
        ilp.rightMargin = dp(12);
        card.addView(leftIcon, ilp);

        LinearLayout mid = new LinearLayout(ctx);
        mid.setOrientation(VERTICAL);

        LinearLayout titleRow = new LinearLayout(ctx);
        titleRow.setOrientation(HORIZONTAL);
        titleRow.setGravity(Gravity.CENTER_VERTICAL);

        TextView tTv = new TextView(ctx);
        tTv.setText(title);
        tTv.setTextColor(TEXT_MAIN);
        tTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15.5f);
        tTv.setTypeface(Typeface.DEFAULT_BOLD);
        tTv.setSingleLine(true);
        titleRow.addView(tTv);

        if (badgeText != null && !badgeText.isEmpty()) {
            TextView badge = new TextView(ctx);
            badge.setText(badgeText);
            badge.setTextColor(GOLD);
            badge.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
            badge.setTypeface(Typeface.DEFAULT_BOLD);
            badge.setPadding(dp(8), dp(2), dp(8), dp(2));
            GradientDrawable bg = new GradientDrawable();
            bg.setColor(BADGE_BG);
            bg.setCornerRadius(dp(99));
            badge.setBackground(bg);
            LayoutParams blp = new LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT);
            blp.leftMargin = dp(8);
            titleRow.addView(badge, blp);
        }
        mid.addView(titleRow);

        TextView sTv = new TextView(ctx);
        sTv.setText(subtitle);
        sTv.setTextColor(TEXT_MUTED);
        sTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        sTv.setPadding(0, dp(3), 0, 0);
        mid.addView(sTv);

        card.addView(mid, new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f));

        RadioDotView radio = new RadioDotView(ctx, selected || isRecommended && selected);
        LayoutParams rlp = new LayoutParams(dp(24), dp(24));
        rlp.leftMargin = dp(10);
        card.addView(radio, rlp);

        return card;
    }

    private View makeRobotView(Context ctx) {
        TextView orb = new TextView(ctx);
        orb.setText("✦");
        orb.setTextColor(Color.WHITE);
        orb.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
        orb.setTypeface(Typeface.DEFAULT_BOLD);
        orb.setGravity(Gravity.CENTER);
        GradientDrawable gd = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF0A84FF, 0xFF6D28D9}
        );
        gd.setShape(GradientDrawable.OVAL);
        gd.setStroke(Math.max(1, dp(1.5f)), 0xCC7DD3FC);
        orb.setBackground(gd);
        return orb;
    }

    private int dp(float v) {
        return Math.max(1, Math.round(v * mDp));
    }

    private View makePhoneBadgeView(Context ctx) {
        return new PhoneIconView(ctx);
    }

    private View makeBitmapBadgeView(Context ctx, Bitmap bmp, String label) {
        if (bmp != null) {
            ImageView iv = new ImageView(ctx);
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            iv.setImageBitmap(bmp);
            return iv;
        }
        TextView tv = new TextView(ctx);
        tv.setText(label != null && !label.isEmpty() ? label.substring(0, 1).toUpperCase() : "A");
        tv.setTextColor(TEXT_MAIN);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setGravity(Gravity.CENTER);
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(0xFF232934);
        gd.setCornerRadius(dp(12));
        tv.setBackground(gd);
        return tv;
    }

    private int dp(int v) {
        return v * mDp;
    }

    private static final class RadioDotView extends View {
        private final boolean mChecked;
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        RadioDotView(Context ctx, boolean checked) {
            super(ctx);
            mChecked = checked;
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float r = Math.min(w, h) * 0.42f;
            if (mChecked) {
                mPaint.setStyle(Paint.Style.STROKE);
                mPaint.setStrokeWidth(Math.max(3f, r * 0.48f));
                mPaint.setColor(GOLD);
                c.drawCircle(cx, cy, r * 0.76f, mPaint);
            } else {
                mPaint.setStyle(Paint.Style.STROKE);
                mPaint.setStrokeWidth(Math.max(2f, r * 0.16f));
                mPaint.setColor(0xFF4B5563);
                c.drawCircle(cx, cy, r * 0.90f, mPaint);
            }
        }
    }

    private static final class PhoneIconView extends View {
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF mRect = new RectF();

        PhoneIconView(Context ctx) {
            super(ctx);
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            mRect.set(0, 0, w, h);
            mPaint.setStyle(Paint.Style.FILL);
            mPaint.setColor(0xFF262015);
            c.drawRoundRect(mRect, w * 0.25f, w * 0.25f, mPaint);

            mPaint.setStyle(Paint.Style.STROKE);
            mPaint.setStrokeWidth(Math.max(2f, w * 0.055f));
            mPaint.setColor(GOLD);
            float pw = w * 0.30f;
            float ph = h * 0.46f;
            mRect.set((w - pw) * 0.5f, (h - ph) * 0.5f, (w + pw) * 0.5f, (h + ph) * 0.5f);
            c.drawRoundRect(mRect, w * 0.06f, w * 0.06f, mPaint);
        }
    }
}
