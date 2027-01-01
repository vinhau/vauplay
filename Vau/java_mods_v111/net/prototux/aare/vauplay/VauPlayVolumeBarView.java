package net.prototux.aare.vauplay;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.PorterDuff;
import android.graphics.Typeface;
import android.graphics.drawable.ClipDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.media.AudioManager;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewParent;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;

/**
 * Floating SeekBar volume & car audio gain overlay triggered by the dock speaker icon.
 * Uses a real Android SeekBar inside a pill card container, controls BOTH VauPlay car PCM
 * output (VauPlayAudioGain) and local STREAM_MUSIC, and blocks ALL touch pass-through.
 */
public final class VauPlayVolumeBarView extends FrameLayout {
    private final float density;
    private final LinearLayout card;
    private final SeekBar seekBar;
    private final TextView pctText;
    private final TextView btnMinus;
    private final TextView btnPlus;
    private final TextView btnGain0;
    private final TextView btnGain3;
    private final TextView btnGain6;
    private final TextView btnClose;

    private boolean panelVisible = false;
    private boolean syncingSeek = false;

    public VauPlayVolumeBarView(Context context) {
        super(context);
        this.density = context.getResources().getDisplayMetrics().density;

        setClipChildren(false);
        setClipToPadding(false);
        setClickable(true);
        setFocusable(true);

        int pad4 = dp(4);
        setPadding(pad4, pad4, pad4, pad4);

        card = new LinearLayout(context);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setClickable(true);
        card.setFocusable(true);
        card.setPadding(dp(8), dp(4), dp(8), dp(4));

        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setShape(GradientDrawable.RECTANGLE);
        cardBg.setColor(0xF2111827);
        cardBg.setCornerRadius(dp(26));
        cardBg.setStroke(Math.max(1, dp(1)), 0x55FFFFFF);
        card.setBackground(cardBg);

        if (Build.VERSION.SDK_INT >= 21) {
            card.setElevation(dp(8));
        }

        btnMinus = makePillBtn(context, "\u2212", 14f, 0x33FFFFFF);
        btnMinus.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.touchDockActivity();
                stepVolume(-10);
            }
        });

        seekBar = new SeekBar(context);
        seekBar.setMax(100);
        seekBar.setPadding(dp(8), dp(6), dp(8), dp(6));
        styleSeekBar(seekBar);
        seekBar.setOnTouchListener(new OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                ViewParent p = VauPlayVolumeBarView.this.getParent();
                if (p != null) {
                    p.requestDisallowInterceptTouchEvent(true);
                }
                ViewParent sp = v.getParent();
                if (sp != null) {
                    sp.requestDisallowInterceptTouchEvent(true);
                }
                return false;
            }
        });
        seekBar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar sb, int progress, boolean fromUser) {
                if (fromUser && !syncingSeek) {
                    VauPlayVip3State.touchDockActivity();
                    applyVolumePercent(progress, false);
                }
            }

            @Override
            public void onStartTrackingTouch(SeekBar sb) {
                VauPlayVip3State.touchDockActivity();
                ViewParent p = getParent();
                if (p != null) p.requestDisallowInterceptTouchEvent(true);
            }

            @Override
            public void onStopTrackingTouch(SeekBar sb) {
                applyVolumePercent(sb.getProgress(), false);
            }
        });

        pctText = new TextView(context);
        pctText.setTextColor(0xFFFFFFFF);
        pctText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f);
        pctText.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        pctText.setGravity(Gravity.CENTER);
        pctText.setSingleLine(true);

        btnPlus = makePillBtn(context, "+", 14f, 0x33FFFFFF);
        btnPlus.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.touchDockActivity();
                stepVolume(10);
            }
        });

        btnGain0 = makeGainPill(context, "0dB", 0);
        btnGain3 = makeGainPill(context, "+3", 3);
        btnGain6 = makeGainPill(context, "+6", 6);

        btnClose = makePillBtn(context, "\u00D7", 13f, 0x40EF4444);
        btnClose.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                VauPlayVip3State.closeVolumePanel();
            }
        });

        LinearLayout.LayoutParams lpMinus = new LinearLayout.LayoutParams(dp(28), dp(28));
        lpMinus.rightMargin = dp(2);
        card.addView(btnMinus, lpMinus);

        LinearLayout.LayoutParams lpSeek = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        card.addView(seekBar, lpSeek);

        LinearLayout.LayoutParams lpPct = new LinearLayout.LayoutParams(dp(36), ViewGroup.LayoutParams.WRAP_CONTENT);
        lpPct.rightMargin = dp(4);
        card.addView(pctText, lpPct);

        LinearLayout.LayoutParams lpPlus = new LinearLayout.LayoutParams(dp(28), dp(28));
        lpPlus.rightMargin = dp(6);
        card.addView(btnPlus, lpPlus);

        LinearLayout.LayoutParams lpG0 = new LinearLayout.LayoutParams(dp(28), dp(26));
        lpG0.rightMargin = dp(3);
        card.addView(btnGain0, lpG0);

        LinearLayout.LayoutParams lpG3 = new LinearLayout.LayoutParams(dp(26), dp(26));
        lpG3.rightMargin = dp(3);
        card.addView(btnGain3, lpG3);

        LinearLayout.LayoutParams lpG6 = new LinearLayout.LayoutParams(dp(26), dp(26));
        lpG6.rightMargin = dp(6);
        card.addView(btnGain6, lpG6);

        LinearLayout.LayoutParams lpClose = new LinearLayout.LayoutParams(dp(26), dp(26));
        card.addView(btnClose, lpClose);

        FrameLayout.LayoutParams cardLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        );
        addView(card, cardLp);

        refreshUi();
        syncVisible(VauPlayVip3State.isVolumePanelVisible());
    }

    private int dp(int v) {
        return Math.round(v * density);
    }

    private void styleSeekBar(SeekBar sb) {
        GradientDrawable track = new GradientDrawable();
        track.setShape(GradientDrawable.RECTANGLE);
        track.setCornerRadius(dp(3));
        track.setColor(0x40FFFFFF);
        track.setSize(-1, dp(5));

        GradientDrawable fill = new GradientDrawable();
        fill.setShape(GradientDrawable.RECTANGLE);
        fill.setCornerRadius(dp(3));
        fill.setColor(0xFF38BDF8);
        fill.setSize(-1, dp(5));
        ClipDrawable clip = new ClipDrawable(fill, Gravity.START, ClipDrawable.HORIZONTAL);

        LayerDrawable layers = new LayerDrawable(new Drawable[]{track, clip});
        layers.setId(0, android.R.id.background);
        layers.setId(1, android.R.id.progress);
        sb.setProgressDrawable(layers);

        GradientDrawable thumb = new GradientDrawable();
        thumb.setShape(GradientDrawable.OVAL);
        thumb.setColor(0xFFFFFFFF);
        thumb.setStroke(dp(2), 0xFF38BDF8);
        thumb.setSize(dp(16), dp(16));
        sb.setThumb(thumb);
        if (Build.VERSION.SDK_INT >= 21) {
            sb.setSplitTrack(false);
        } else {
            sb.getProgressDrawable().setColorFilter(0xFF38BDF8, PorterDuff.Mode.SRC_IN);
        }
    }

    private TextView makePillBtn(Context ctx, String label, float sp, int bgColor) {
        TextView tv = new TextView(ctx);
        tv.setText(label);
        tv.setTextColor(0xFFFFFFFF);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        tv.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        GradientDrawable gd = new GradientDrawable();
        gd.setShape(GradientDrawable.RECTANGLE);
        gd.setCornerRadius(dp(14));
        gd.setColor(bgColor);
        tv.setBackground(gd);
        return tv;
    }

    private TextView makeGainPill(Context ctx, String label, final int gainDb) {
        TextView tv = makePillBtn(ctx, label, 9.5f, 0x2EFFFFFF);
        tv.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                try {
                    VauPlayAudioGain.setGainDb(gainDb);
                } catch (Throwable ignored) {
                }
                refreshGainPills();
            }
        });
        return tv;
    }

    private void refreshGainPills() {
        int gain = 0;
        try {
            gain = VauPlayAudioGain.getGainDb();
        } catch (Throwable ignored) {
        }
        setPillColor(btnGain0, gain == 0 ? 0xFF0284C7 : 0x2EFFFFFF);
        setPillColor(btnGain3, gain == 3 ? 0xFF0284C7 : 0x2EFFFFFF);
        setPillColor(btnGain6, gain == 6 ? 0xFF0284C7 : 0x2EFFFFFF);
    }

    private static void setPillColor(View v, int color) {
        Drawable bg = v.getBackground();
        if (bg instanceof GradientDrawable) {
            ((GradientDrawable) bg).setColor(color);
        } else {
            v.setBackgroundTintList(ColorStateList.valueOf(color));
        }
    }

    private void refreshUi() {
        int pct = getVolumePercent();
        syncingSeek = true;
        seekBar.setProgress(pct);
        syncingSeek = false;
        pctText.setText(pct + "%");
        refreshGainPills();
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        super.onLayout(changed, left, top, right, bottom);
        if (panelVisible) {
            VauPlayVip3State.updateVolumeBarBounds(this);
        }
    }

    public void syncVisible(boolean show) {
        this.panelVisible = show;
        setVisibility(show ? VISIBLE : GONE);
        setClickable(show);
        setFocusable(show);
        if (show) {
            refreshUi();
            bringToFront();
            post(new Runnable() {
                @Override
                public void run() {
                    VauPlayVip3State.updateVolumeBarBounds(VauPlayVolumeBarView.this);
                }
            });
        }
    }

    private AudioManager audioManager() {
        return (AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE);
    }

    private int getVolumePercent() {
        try {
            return VauPlayAudioGain.getCarVolumePct();
        } catch (Throwable ignored) {
        }
        try {
            AudioManager am = audioManager();
            if (am == null) return 100;
            int max = Math.max(1, am.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
            if (am.isStreamMute(AudioManager.STREAM_MUSIC)) return 0;
            int cur = am.getStreamVolume(AudioManager.STREAM_MUSIC);
            return Math.max(0, Math.min(100, Math.round(cur * 100f / max)));
        } catch (Throwable ignored) {
            return 100;
        }
    }

    private void applyVolumePercent(int pct, boolean updateSeekBar) {
        int clamped = Math.max(0, Math.min(100, pct));
        try {
            VauPlayAudioGain.setCarVolumePct(clamped);
        } catch (Throwable ignored) {
        }
        try {
            AudioManager am = audioManager();
            if (am != null) {
                int max = Math.max(1, am.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
                int target = Math.max(0, Math.min(max, Math.round((clamped / 100f) * max)));
                am.setStreamVolume(AudioManager.STREAM_MUSIC, target, 0);
            }
        } catch (Throwable ignored) {
        }
        if (updateSeekBar) {
            syncingSeek = true;
            seekBar.setProgress(clamped);
            syncingSeek = false;
        }
        pctText.setText(clamped + "%");
    }

    private void stepVolume(int delta) {
        applyVolumePercent(getVolumePercent() + delta, true);
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        if (!panelVisible) return false;
        ViewParent p = getParent();
        if (p != null) p.requestDisallowInterceptTouchEvent(true);
        super.dispatchTouchEvent(event);
        return true;
    }

    @Override
    public boolean onInterceptTouchEvent(MotionEvent ev) {
        if (!panelVisible) return false;
        ViewParent p = getParent();
        if (p != null) p.requestDisallowInterceptTouchEvent(true);
        return false;
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        return panelVisible;
    }
}
