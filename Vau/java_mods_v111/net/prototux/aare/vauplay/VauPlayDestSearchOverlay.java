package net.prototux.aare.vauplay;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.ContextWrapper;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.location.Address;
import android.location.Geocoder;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Overlay Search Modal attached directly inside the active Display window's root ViewGroup
 * (works identically on Phone CarPreviewActivity and Head-Unit ProjectionDisplay / VirtualDisplay).
 * Supports typed search, async Geocoder + preset + recent suggestions, voice input, and Back closing.
 */
public final class VauPlayDestSearchOverlay {

    private static final String[] QUICK_SUGGESTIONS = {
            "Cây xăng gần đây",
            "Trạm sạc VinFast gần đây",
            "Sân bay Nội Bài",
            "Hồ Hoàn Kiếm, Hà Nội",
            "Chợ Bến Thành, TP.HCM",
            "Bệnh viện gần đây",
            "Quán ăn gần đây"
    };

    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static WeakReference<ViewGroup> sActiveRoot = new WeakReference<>(null);
    private static WeakReference<View> sActiveOverlay = new WeakReference<>(null);
    private static WeakReference<Dialog> sActiveDialog = new WeakReference<>(null);
    private static SpeechRecognizer sSpeechRec = null;

    private VauPlayDestSearchOverlay() {}

    public static boolean isOpen() {
        Dialog dlg = sActiveDialog.get();
        if (dlg != null && dlg.isShowing()) return true;
        View ov = sActiveOverlay.get();
        return ov != null && ov.getParent() != null;
    }

    public static void close() {
        stopSpeech();
        Dialog dlg = sActiveDialog.get();
        sActiveDialog = new WeakReference<>(null);
        if (dlg != null) {
            try { dlg.dismiss(); } catch (Throwable ignored) {}
        }
        View ov = sActiveOverlay.get();
        ViewGroup root = sActiveRoot.get();
        if (ov != null) {
            try {
                EditText et = ov.findViewWithTag("vau_dest_et");
                if (et != null) {
                    InputMethodManager imm = (InputMethodManager) ov.getContext().getSystemService(Context.INPUT_METHOD_SERVICE);
                    if (imm != null) imm.hideSoftInputFromWindow(et.getWindowToken(), 0);
                }
            } catch (Throwable ignored) {
            }
            if (root != null) {
                try { root.removeView(ov); } catch (Throwable ignored) {}
            } else if (ov.getParent() instanceof ViewGroup) {
                try { ((ViewGroup) ov.getParent()).removeView(ov); } catch (Throwable ignored) {}
            }
        }
        sActiveOverlay = new WeakReference<>(null);
        sActiveRoot = new WeakReference<>(null);
    }

    public static void show(Context ctx) {
        show(VauPlayNavGaugeView.getLastAnchorView(), ctx, false);
    }

    public static void show(View anchor, Context ctx, final boolean startVoiceImmediately) {
        close();
        if (anchor == null) anchor = VauPlayNavGaugeView.getLastAnchorView();
        if (ctx == null && anchor != null) ctx = anchor.getContext();
        if (ctx == null) return;

        final ViewGroup root = resolveWindowRoot(anchor, ctx);
        final Context hostCtx = root != null ? root.getContext() : ctx;
        final boolean isCarDisplay = unwrapActivity(hostCtx) == null;
        final float d = hostCtx.getResources().getDisplayMetrics().density;

        // Fix IME focus flags on the host Activity window if present so soft keyboard pops up reliably
        Activity act = unwrapActivity(hostCtx);
        if (act != null && act.getWindow() != null) {
            try {
                act.getWindow().clearFlags(
                        android.view.WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                                | android.view.WindowManager.LayoutParams.FLAG_ALT_FOCUSABLE_IM
                );
            } catch (Throwable ignored) {
            }
        }

        final FrameLayout backdrop = new FrameLayout(hostCtx);
        backdrop.setBackgroundColor(0x9E04070E);
        backdrop.setClickable(true);
        backdrop.setFocusable(true);
        backdrop.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { close(); }
        });

        final LinearLayout card = new LinearLayout(hostCtx);
        card.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(0xF6111827);
        cardBg.setCornerRadius(16f * d);
        cardBg.setStroke(Math.max(1, Math.round(1.2f * d)), 0x6660A5FA);
        card.setBackground(cardBg);
        int p = Math.round(10f * d);
        card.setPadding(p, p, p, p);
        card.setClickable(true);

        int availW = root != null ? root.getWidth() : hostCtx.getResources().getDisplayMetrics().widthPixels;
        int maxW = Math.min(Math.round(580f * d), Math.round(availW * 0.92f));
        if (maxW < Math.round(300f * d)) maxW = Math.round(480f * d);
        FrameLayout.LayoutParams cardLp = new FrameLayout.LayoutParams(maxW, ViewGroup.LayoutParams.WRAP_CONTENT);
        cardLp.gravity = Gravity.CENTER_HORIZONTAL | Gravity.TOP;
        cardLp.topMargin = Math.round(10f * d);
        backdrop.addView(card, cardLp);

        // Top search bar row
        LinearLayout bar = new LinearLayout(hostCtx);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        GradientDrawable barBg = new GradientDrawable();
        barBg.setColor(0xFF1E293B);
        barBg.setCornerRadius(12f * d);
        barBg.setStroke(Math.max(1, Math.round(d)), 0x33FFFFFF);
        bar.setBackground(barBg);
        bar.setPadding(Math.round(6f * d), Math.round(3f * d), Math.round(5f * d), Math.round(3f * d));

        TextView closeBtn = makeActionChip(hostCtx, d, "←", 0x3394A3B8, Color.WHITE);
        closeBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { close(); }
        });
        bar.addView(closeBtn);

        final EditText et = new EditText(hostCtx);
        et.setTag("vau_dest_et");
        et.setHint("Nhập điểm đến hoặc địa chỉ...");
        et.setHintTextColor(0xFF94A3B8);
        et.setTextColor(Color.WHITE);
        et.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f);
        et.setBackground(null);
        et.setSingleLine(true);
        et.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
        et.setPadding(Math.round(8f * d), Math.round(7f * d), Math.round(6f * d), Math.round(7f * d));
        LinearLayout.LayoutParams etLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        bar.addView(et, etLp);

        final TextView kbBtn = makeActionChip(hostCtx, d, "⌨", 0x4438BDF8, 0xFF7DD3FC);
        LinearLayout.LayoutParams kbLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        kbLp.leftMargin = Math.round(5f * d);
        bar.addView(kbBtn, kbLp);

        final TextView micBtn = makeActionChip(hostCtx, d, "🎤", 0x443B82F6, 0xFF93C5FD);
        LinearLayout.LayoutParams micLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        micLp.leftMargin = Math.round(5f * d);
        bar.addView(micBtn, micLp);

        TextView goBtn = makeActionChip(hostCtx, d, "Đi", 0xFF2563EB, Color.WHITE);
        LinearLayout.LayoutParams goLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        goLp.leftMargin = Math.round(5f * d);
        bar.addView(goBtn, goLp);

        card.addView(bar, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        // Voice status line (hidden unless listening)
        final TextView statusTv = new TextView(hostCtx);
        statusTv.setTextColor(0xFF60A5FA);
        statusTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f);
        statusTv.setPadding(Math.round(6f * d), Math.round(4f * d), Math.round(6f * d), 0);
        statusTv.setVisibility(View.GONE);
        card.addView(statusTv);

        // Suggestions list
        final ScrollView sv = new ScrollView(hostCtx);
        final LinearLayout.LayoutParams svLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.round(180f * d));
        svLp.topMargin = Math.round(6f * d);
        final LinearLayout listBox = new LinearLayout(hostCtx);
        listBox.setOrientation(LinearLayout.VERTICAL);
        sv.addView(listBox, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        card.addView(sv, svLp);

        // Embedded touch-friendly Vietnamese virtual keyboard (auto-shown on car Presentation/VirtualDisplay)
        final VauPlayVirtualKeyboardView vkb = new VauPlayVirtualKeyboardView(hostCtx);
        LinearLayout.LayoutParams vkbLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        vkbLp.topMargin = Math.round(6f * d);
        vkb.setVisibility(View.GONE);
        card.addView(vkb, vkbLp);

        final Runnable[] setKbVisible = new Runnable[1];
        final boolean[] kbShown = new boolean[]{false};
        final Runnable updateKbUi = new Runnable() {
            @Override public void run() {
                boolean show = kbShown[0];
                vkb.setVisibility(show ? View.VISIBLE : View.GONE);
                svLp.height = Math.round((show ? 92f : 180f) * d);
                sv.setLayoutParams(svLp);
                try {
                    if (android.os.Build.VERSION.SDK_INT >= 21) {
                        et.setShowSoftInputOnFocus(!show);
                    }
                    if (show) {
                        InputMethodManager imm = (InputMethodManager) hostCtx.getSystemService(Context.INPUT_METHOD_SERVICE);
                        if (imm != null && et.getWindowToken() != null) {
                            imm.hideSoftInputFromWindow(et.getWindowToken(), 0);
                        }
                    }
                } catch (Throwable ignored) {}
                GradientDrawable bg = new GradientDrawable();
                bg.setColor(show ? 0xFF0284C7 : 0x4438BDF8);
                bg.setCornerRadius(10f * d);
                kbBtn.setBackground(bg);
                kbBtn.setTextColor(show ? Color.WHITE : 0xFF7DD3FC);
            }
        };
        setKbVisible[0] = updateKbUi;

        vkb.bind(et, new VauPlayVirtualKeyboardView.Listener() {
            @Override public void onSubmit(String text) {
                submitDestination(hostCtx, text);
            }
            @Override public void onCloseKeyboard() {
                kbShown[0] = false;
                updateKbUi.run();
            }
        });

        kbBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                kbShown[0] = !kbShown[0];
                updateKbUi.run();
                et.requestFocus();
                if (!kbShown[0]) {
                    try {
                        InputMethodManager imm = (InputMethodManager) hostCtx.getSystemService(Context.INPUT_METHOD_SERVICE);
                        if (imm != null) imm.showSoftInput(et, InputMethodManager.SHOW_IMPLICIT);
                    } catch (Throwable ignored) {}
                }
            }
        });

        et.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (isCarDisplay && !kbShown[0]) {
                    kbShown[0] = true;
                    updateKbUi.run();
                }
            }
        });

        if (root != null) {
            sActiveRoot = new WeakReference<>(root);
            sActiveOverlay = new WeakReference<View>(backdrop);
            root.addView(backdrop, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        } else {
            try {
                Dialog dlg = new Dialog(hostCtx, android.R.style.Theme_Translucent_NoTitleBar_Fullscreen);
                if (dlg.getWindow() != null) {
                    dlg.getWindow().clearFlags(
                            android.view.WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                                    | android.view.WindowManager.LayoutParams.FLAG_ALT_FOCUSABLE_IM
                    );
                }
                dlg.setContentView(backdrop, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                dlg.setCancelable(true);
                dlg.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
                    @Override public void onDismiss(android.content.DialogInterface dialog) {
                        stopSpeech();
                        sActiveDialog = new WeakReference<>(null);
                        sActiveOverlay = new WeakReference<>(null);
                    }
                });
                sActiveDialog = new WeakReference<>(dlg);
                sActiveOverlay = new WeakReference<View>(backdrop);
                dlg.show();
            } catch (Throwable t) {
                Toast.makeText(ctx, "Không mở được khung tìm kiếm", Toast.LENGTH_SHORT).show();
                return;
            }
        }

        populateSuggestions(hostCtx, d, listBox, "", null);

        final Runnable[] geocodeTask = new Runnable[1];
        et.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {}
            @Override public void afterTextChanged(Editable s) {
                final String q = s != null ? s.toString().trim() : "";
                populateSuggestions(hostCtx, d, listBox, q, null);
                if (geocodeTask[0] != null) UI.removeCallbacks(geocodeTask[0]);
                if (q.length() >= 3) {
                    geocodeTask[0] = new Runnable() {
                        @Override public void run() {
                            fetchGeocoderAsync(hostCtx, d, listBox, q);
                        }
                    };
                    UI.postDelayed(geocodeTask[0], 350L);
                }
            }
        });

        et.setOnEditorActionListener(new TextView.OnEditorActionListener() {
            @Override
            public boolean onEditorAction(TextView v, int actionId, KeyEvent event) {
                if (actionId == EditorInfo.IME_ACTION_SEARCH || actionId == EditorInfo.IME_ACTION_GO || actionId == EditorInfo.IME_ACTION_DONE) {
                    submitDestination(hostCtx, et.getText().toString());
                    return true;
                }
                return false;
            }
        });

        goBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { submitDestination(hostCtx, et.getText().toString()); }
        });

        micBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { startVoiceRecognition(hostCtx, et, statusTv); }
        });

        if (startVoiceImmediately) {
            UI.postDelayed(new Runnable() {
                @Override public void run() { startVoiceRecognition(hostCtx, et, statusTv); }
            }, 80L);
        } else if (isCarDisplay) {
            // On car ProjectionDisplay / VirtualDisplay, open our embedded Vietnamese keyboard immediately
            kbShown[0] = true;
            updateKbUi.run();
            et.requestFocus();
        } else {
            UI.postDelayed(new Runnable() {
                @Override public void run() {
                    try {
                        et.requestFocus();
                        InputMethodManager imm = (InputMethodManager) hostCtx.getSystemService(Context.INPUT_METHOD_SERVICE);
                        if (imm != null) imm.showSoftInput(et, InputMethodManager.SHOW_IMPLICIT);
                    } catch (Throwable ignored) {}
                }
            }, 90L);
        }
    }

    private static void submitDestination(Context ctx, String raw) {
        String q = raw != null ? raw.trim() : "";
        if (q.isEmpty()) {
            Toast.makeText(ctx, "Hãy nhập điểm đến", Toast.LENGTH_SHORT).show();
            return;
        }
        close();
        VauPlayNavDataStore.navigateToQuery(ctx, q);
    }

    private static void populateSuggestions(final Context ctx, float d, LinearLayout listBox, String filter, List<String> geoResults) {
        listBox.removeAllViews();
        String lowFilter = filter != null ? filter.toLowerCase(Locale.ROOT) : "";

        if (geoResults != null && !geoResults.isEmpty()) {
            addSectionTitle(ctx, d, listBox, "KẾT QUẢ ĐỊA CHỈ");
            for (String g : geoResults) {
                addSuggestionRow(ctx, d, listBox, "📍", g);
            }
        }

        List<String> recents = VauPlayNavDataStore.getSearchHistory(ctx);
        boolean addedRecentHeader = false;
        for (String r : recents) {
            if (!lowFilter.isEmpty() && !r.toLowerCase(Locale.ROOT).contains(lowFilter)) continue;
            if (!addedRecentHeader) {
                addSectionTitle(ctx, d, listBox, "TÌM KIẾM GẦN ĐÂY");
                addedRecentHeader = true;
            }
            addSuggestionRow(ctx, d, listBox, "🕒", r);
        }

        boolean addedQuickHeader = false;
        for (String s : QUICK_SUGGESTIONS) {
            if (!lowFilter.isEmpty() && !s.toLowerCase(Locale.ROOT).contains(lowFilter)) continue;
            if (!addedQuickHeader) {
                addSectionTitle(ctx, d, listBox, "GỢI Ý NHANH");
                addedQuickHeader = true;
            }
            addSuggestionRow(ctx, d, listBox, "★", s);
        }
    }

    private static void fetchGeocoderAsync(final Context ctx, final float d, final LinearLayout listBox, final String query) {
        Thread t = new Thread(new Runnable() {
            @Override public void run() {
                final List<String> found = new ArrayList<>();
                try {
                    if (Geocoder.isPresent()) {
                        Geocoder gc = new Geocoder(ctx.getApplicationContext(), new Locale("vi", "VN"));
                        @SuppressWarnings("deprecation")
                        List<Address> addrs = gc.getFromLocationName(query, 4);
                        if (addrs != null) {
                            for (Address a : addrs) {
                                String line = a.getAddressLine(0);
                                if (line == null || line.isEmpty()) line = a.getFeatureName();
                                if (line != null && !line.isEmpty() && !found.contains(line)) found.add(line);
                            }
                        }
                    }
                } catch (Throwable ignored) {
                }
                if (!found.isEmpty()) {
                    UI.post(new Runnable() {
                        @Override public void run() {
                            if (isOpen()) populateSuggestions(ctx, d, listBox, query, found);
                        }
                    });
                }
            }
        }, "vau-geo-search");
        t.setDaemon(true);
        t.start();
    }

    private static void addSectionTitle(Context ctx, float d, LinearLayout box, String title) {
        TextView tv = new TextView(ctx);
        tv.setText(title);
        tv.setTextColor(0xFF94A3B8);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.5f);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setPadding(Math.round(6f * d), Math.round(6f * d), 0, Math.round(4f * d));
        box.addView(tv);
    }

    private static void addSuggestionRow(final Context ctx, float d, LinearLayout box, String icon, final String text) {
        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0x16FFFFFF);
        bg.setCornerRadius(10f * d);
        row.setBackground(bg);
        row.setPadding(Math.round(10f * d), Math.round(9f * d), Math.round(10f * d), Math.round(9f * d));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = Math.round(5f * d);

        TextView icTv = new TextView(ctx);
        icTv.setText(icon);
        icTv.setTextColor(0xFF60A5FA);
        icTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        icTv.setPadding(0, 0, Math.round(10f * d), 0);
        row.addView(icTv);

        TextView labelTv = new TextView(ctx);
        labelTv.setText(text);
        labelTv.setTextColor(Color.WHITE);
        labelTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        labelTv.setMaxLines(1);
        row.addView(labelTv, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        row.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { submitDestination(ctx, text); }
        });
        box.addView(row, lp);
    }

    private static void startVoiceRecognition(final Context ctx, final EditText et, final TextView statusTv) {
        stopSpeech();
        try {
            if (!SpeechRecognizer.isRecognitionAvailable(ctx)) {
                Toast.makeText(ctx, "Thiết bị chưa bật nhận dạng giọng nói", Toast.LENGTH_SHORT).show();
                return;
            }
            statusTv.setText("🎙 Đang nghe điểm đến...");
            statusTv.setVisibility(View.VISIBLE);

            sSpeechRec = SpeechRecognizer.createSpeechRecognizer(ctx.getApplicationContext());
            sSpeechRec.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(Bundle params) {}
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() { statusTv.setText("⏳ Đang xử lý..."); }
                @Override public void onError(int error) {
                    statusTv.setText("Không nghe rõ, hãy chạm mic thử lại hoặc gõ trực tiếp.");
                    stopSpeech();
                }
                @Override public void onResults(Bundle results) {
                    ArrayList<String> matches = results != null ? results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) : null;
                    stopSpeech();
                    if (matches != null && !matches.isEmpty()) {
                        String spoken = matches.get(0);
                        et.setText(spoken);
                        et.setSelection(spoken.length());
                        submitDestination(ctx, spoken);
                    } else {
                        statusTv.setVisibility(View.GONE);
                    }
                }
                @Override public void onPartialResults(Bundle partialResults) {
                    ArrayList<String> p = partialResults != null ? partialResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) : null;
                    if (p != null && !p.isEmpty()) {
                        et.setText(p.get(0));
                        et.setSelection(p.get(0).length());
                    }
                }
                @Override public void onEvent(int eventType, Bundle params) {}
            });

            Intent recIntent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            recIntent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            recIntent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "vi-VN");
            recIntent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            recIntent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3);
            sSpeechRec.startListening(recIntent);
        } catch (Throwable t) {
            statusTv.setVisibility(View.GONE);
            Toast.makeText(ctx, "Hãy cấp quyền Micro để tìm bằng giọng nói", Toast.LENGTH_SHORT).show();
        }
    }

    private static void stopSpeech() {
        SpeechRecognizer sr = sSpeechRec;
        sSpeechRec = null;
        if (sr != null) {
            try { sr.cancel(); } catch (Throwable ignored) {}
            try { sr.destroy(); } catch (Throwable ignored) {}
        }
    }

    private static TextView makeActionChip(Context ctx, float d, String text, int bgColor, int fgColor) {
        TextView tv = new TextView(ctx);
        tv.setText(text);
        tv.setTextColor(fgColor);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        tv.setGravity(Gravity.CENTER);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(bgColor);
        bg.setCornerRadius(10f * d);
        tv.setBackground(bg);
        tv.setPadding(Math.round(12f * d), Math.round(7f * d), Math.round(12f * d), Math.round(7f * d));
        return tv;
    }

    public static ViewGroup resolveWindowRoot(View anchor, Context ctx) {
        if (anchor == null) anchor = VauPlayNavGaugeView.getLastAnchorView();
        if (anchor != null) {
            View root = anchor.getRootView();
            if (root instanceof ViewGroup) {
                View content = root.findViewById(android.R.id.content);
                if (content instanceof ViewGroup) return (ViewGroup) content;
                return (ViewGroup) root;
            }
        }
        Activity act = unwrapActivity(ctx);
        if (act != null && act.getWindow() != null) {
            View v = act.getWindow().getDecorView();
            if (v instanceof ViewGroup) return (ViewGroup) v;
        }
        return null;
    }

    public static Activity unwrapActivity(Context ctx) {
        while (ctx instanceof ContextWrapper) {
            if (ctx instanceof Activity) return (Activity) ctx;
            ctx = ((ContextWrapper) ctx).getBaseContext();
        }
        return null;
    }
}
