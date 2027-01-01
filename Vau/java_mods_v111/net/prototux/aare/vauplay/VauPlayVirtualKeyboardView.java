package net.prototux.aare.vauplay;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.text.Editable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputConnection;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Self-contained touch-friendly on-screen Vietnamese / QWERTY virtual keyboard
 * designed for Android Auto / ProjectionDisplay / VirtualDisplay where the system IME
 * often fails to appear. Directly mutates the bound EditText and triggers Enter/Search.
 */
public final class VauPlayVirtualKeyboardView extends LinearLayout {

    public interface Listener {
        void onSubmit(String text);
        void onCloseKeyboard();
    }

    private static final String[] ROW_NUM = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0"};
    private static final String[] ROW_VN_DIAC = {"ă", "â", "đ", "ê", "ô", "ơ", "ư", "´", "`", "ˀ", "~", "."};
    private static final String[] ROW_1 = {"q", "w", "e", "r", "t", "y", "u", "i", "o", "p"};
    private static final String[] ROW_2 = {"a", "s", "d", "f", "g", "h", "j", "k", "l"};
    private static final String[] ROW_3 = {"z", "x", "c", "v", "b", "n", "m"};

    private final float mD;
    private EditText mTarget;
    private View mEditorView;
    private InputConnection mInputConn;
    private Listener mListener;
    private boolean mShift = false;
    private boolean mVnMode = true; // default Vietnamese quick row for VN addresses
    private final LinearLayout mTopRow;
    private final LinearLayout[] mLetterRows = new LinearLayout[3];
    private TextView mModeBtn;
    private TextView mShiftBtn;

    public VauPlayVirtualKeyboardView(Context context) {
        super(context);
        mD = context.getResources().getDisplayMetrics().density;
        setOrientation(VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xF50B1120);
        bg.setCornerRadius(14f * mD);
        bg.setStroke(Math.max(1, Math.round(1.0f * mD)), 0x4438BDF8);
        setBackground(bg);
        int padH = dp(6);
        int padV = dp(6);
        setPadding(padH, padV, padH, padV);
        setClickable(true);

        mTopRow = makeRow();
        addView(mTopRow, rowParams(4));

        for (int i = 0; i < 3; i++) {
            mLetterRows[i] = makeRow();
            addView(mLetterRows[i], rowParams(4));
        }

        // Bottom control row: [Dấu/123] [Xóa hết] [Khoảng trắng] [Ẩn] [Tìm]
        LinearLayout bottomRow = makeRow();
        mModeBtn = makeKey(mVnMode ? "123" : "Dấu", 0xFF1E3A5F, 0xFF7DD3FC, 1.35f, false);
        mModeBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                mVnMode = !mVnMode;
                mModeBtn.setText(mVnMode ? "123" : "Dấu");
                rebuildTopRow();
            }
        });
        bottomRow.addView(mModeBtn, keyLp(1.35f, 3));

        TextView clearBtn = makeKey("Xóa", 0xFF334155, 0xFFFCA5A5, 1.15f, false);
        clearBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                if (mTarget != null) {
                    mTarget.setText("");
                } else {
                    clearEditorView();
                }
            }
        });
        bottomRow.addView(clearBtn, keyLp(1.15f, 3));

        TextView spaceBtn = makeKey("Khoảng trắng", 0xFF1E293B, Color.WHITE, 3.6f, false);
        spaceBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) { insertText(" "); }
        });
        bottomRow.addView(spaceBtn, keyLp(3.6f, 3));

        TextView hideBtn = makeKey("⌨↓", 0xFF334155, 0xFFCBD5E1, 1.1f, false);
        hideBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                if (mListener != null) mListener.onCloseKeyboard();
            }
        });
        bottomRow.addView(hideBtn, keyLp(1.1f, 3));

        TextView goBtn = makeKey("Tìm", 0xFF2563EB, Color.WHITE, 1.6f, false);
        goBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                String txt = (mTarget != null && mTarget.getText() != null) ? mTarget.getText().toString() : "";
                if (mTarget == null) sendEnterToEditor();
                if (mListener != null) mListener.onSubmit(txt);
            }
        });
        bottomRow.addView(goBtn, keyLp(1.6f, 0));
        addView(bottomRow, rowParams(0));

        rebuildTopRow();
        rebuildLetterRows();
    }

    public void bind(EditText target, Listener listener) {
        mTarget = target;
        mEditorView = null;
        mInputConn = null;
        mListener = listener;
    }

    /** Bind any text-editor View (including Jetpack Compose TextField / AndroidComposeView). */
    public void bindEditor(View editorView, Listener listener) {
        mTarget = null;
        mEditorView = editorView;
        mInputConn = null;
        mListener = listener;
        refreshInputConn();
    }

    private InputConnection refreshInputConn() {
        if (mEditorView == null) return null;
        if (mInputConn == null) {
            try {
                EditorInfo ei = new EditorInfo();
                mInputConn = mEditorView.onCreateInputConnection(ei);
            } catch (Throwable ignored) {}
        }
        return mInputConn;
    }

    private void clearEditorView() {
        InputConnection ic = refreshInputConn();
        if (ic != null) {
            try {
                ic.deleteSurroundingText(200, 200);
                return;
            } catch (Throwable ignored) {}
        }
        for (int i = 0; i < 32; i++) dispatchKeyToEditor(KeyEvent.KEYCODE_DEL);
    }

    private void sendEnterToEditor() {
        InputConnection ic = refreshInputConn();
        if (ic != null) {
            try {
                ic.performEditorAction(EditorInfo.IME_ACTION_SEARCH);
                return;
            } catch (Throwable ignored) {}
        }
        dispatchKeyToEditor(KeyEvent.KEYCODE_ENTER);
    }

    private void dispatchKeyToEditor(int keyCode) {
        if (mEditorView == null) return;
        try {
            long now = SystemClock.uptimeMillis();
            mEditorView.dispatchKeyEvent(new KeyEvent(now, now, KeyEvent.ACTION_DOWN, keyCode, 0));
            mEditorView.dispatchKeyEvent(new KeyEvent(now, now, KeyEvent.ACTION_UP, keyCode, 0));
        } catch (Throwable ignored) {}
    }

    private void rebuildTopRow() {
        mTopRow.removeAllViews();
        String[] keys = mVnMode ? ROW_VN_DIAC : ROW_NUM;
        for (int i = 0; i < keys.length; i++) {
            final String k = keys[i];
            int rightGap = (i < keys.length - 1) ? 3 : 0;
            int bg = mVnMode ? 0xFF1B2B44 : 0xFF1E293B;
            int fg = mVnMode ? 0xFFBAE6FD : Color.WHITE;
            final boolean isTone = mVnMode && ("´".equals(k) || "`".equals(k) || "ˀ".equals(k) || "~".equals(k) || ".".equals(k));
            String display = k;
            if ("´".equals(k)) display = "sắc";
            else if ("`".equals(k)) display = "huy";
            else if ("ˀ".equals(k)) display = "hỏi";
            else if ("~".equals(k)) display = "ngã";
            else if (".".equals(k)) display = "nặng";
            TextView tv = makeKey(display, bg, fg, 1.0f, true);
            if (isTone) tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 9.5f);
            final String keyVal = k;
            tv.setOnClickListener(new OnClickListener() {
                @Override public void onClick(View v) {
                    if (isTone) {
                        applyToneToPrevVowel(keyVal);
                    } else {
                        insertText(mShift ? keyVal.toUpperCase(java.util.Locale.ROOT) : keyVal);
                    }
                }
            });
            mTopRow.addView(tv, keyLp(1.0f, rightGap));
        }
    }

    private void rebuildLetterRows() {
        // Row 1
        mLetterRows[0].removeAllViews();
        for (int i = 0; i < ROW_1.length; i++) {
            final String ch = mShift ? ROW_1[i].toUpperCase(java.util.Locale.ROOT) : ROW_1[i];
            TextView tv = makeKey(ch, 0xFF1E293B, Color.WHITE, 1.0f, true);
            tv.setOnClickListener(new OnClickListener() {
                @Override public void onClick(View v) { insertChar(ch); }
            });
            mLetterRows[0].addView(tv, keyLp(1.0f, i < ROW_1.length - 1 ? 3 : 0));
        }

        // Row 2
        mLetterRows[1].removeAllViews();
        for (int i = 0; i < ROW_2.length; i++) {
            final String ch = mShift ? ROW_2[i].toUpperCase(java.util.Locale.ROOT) : ROW_2[i];
            TextView tv = makeKey(ch, 0xFF1E293B, Color.WHITE, 1.0f, true);
            tv.setOnClickListener(new OnClickListener() {
                @Override public void onClick(View v) { insertChar(ch); }
            });
            mLetterRows[1].addView(tv, keyLp(1.0f, i < ROW_2.length - 1 ? 3 : 0));
        }

        // Row 3: [⇧] Z..M [⌫]
        mLetterRows[2].removeAllViews();
        mShiftBtn = makeKey(mShift ? "⬆" : "⇧", mShift ? 0xFF2563EB : 0xFF334155, Color.WHITE, 1.45f, false);
        mShiftBtn.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) {
                mShift = !mShift;
                rebuildLetterRows();
                if (mVnMode) rebuildTopRow();
            }
        });
        mLetterRows[2].addView(mShiftBtn, keyLp(1.45f, 3));

        for (int i = 0; i < ROW_3.length; i++) {
            final String ch = mShift ? ROW_3[i].toUpperCase(java.util.Locale.ROOT) : ROW_3[i];
            TextView tv = makeKey(ch, 0xFF1E293B, Color.WHITE, 1.0f, true);
            tv.setOnClickListener(new OnClickListener() {
                @Override public void onClick(View v) { insertChar(ch); }
            });
            mLetterRows[2].addView(tv, keyLp(1.0f, 3));
        }

        TextView bk = makeKey("⌫", 0xFF334155, Color.WHITE, 1.45f, false);
        bk.setOnClickListener(new OnClickListener() {
            @Override public void onClick(View v) { backspace(); }
        });
        mLetterRows[2].addView(bk, keyLp(1.45f, 0));
    }

    private void insertChar(String ch) {
        insertText(ch);
        if (mShift) {
            mShift = false;
            rebuildLetterRows();
            if (mVnMode) rebuildTopRow();
        }
    }

    private void insertText(String txt) {
        if (txt == null) return;
        if (mTarget != null) {
            Editable ed = mTarget.getText();
            if (ed == null) return;
            int start = Math.max(0, mTarget.getSelectionStart());
            int end = Math.max(0, mTarget.getSelectionEnd());
            if (start > end) { int tmp = start; start = end; end = tmp; }
            ed.replace(start, end, txt);
            mTarget.requestFocus();
            return;
        }
        InputConnection ic = refreshInputConn();
        if (ic != null) {
            try {
                ic.commitText(txt, 1);
                return;
            } catch (Throwable ignored) {}
        }
        if (mEditorView != null) {
            try {
                long now = SystemClock.uptimeMillis();
                mEditorView.dispatchKeyEvent(new KeyEvent(now, txt, 0, 0));
            } catch (Throwable ignored) {}
        }
    }

    private void backspace() {
        if (mTarget != null) {
            Editable ed = mTarget.getText();
            if (ed == null || ed.length() == 0) return;
            int start = Math.max(0, mTarget.getSelectionStart());
            int end = Math.max(0, mTarget.getSelectionEnd());
            if (start > end) { int tmp = start; start = end; end = tmp; }
            if (start == end && start > 0) {
                ed.delete(start - 1, start);
            } else if (end > start) {
                ed.delete(start, end);
            }
            mTarget.requestFocus();
            return;
        }
        InputConnection ic = refreshInputConn();
        if (ic != null) {
            try {
                ic.deleteSurroundingText(1, 0);
                return;
            } catch (Throwable ignored) {}
        }
        dispatchKeyToEditor(KeyEvent.KEYCODE_DEL);
    }

    private void applyToneToPrevVowel(String toneKey) {
        int toneIdx = -1;
        if ("´".equals(toneKey)) toneIdx = 0;      // sắc
        else if ("`".equals(toneKey)) toneIdx = 1; // huyền
        else if ("ˀ".equals(toneKey)) toneIdx = 2; // hỏi
        else if ("~".equals(toneKey)) toneIdx = 3; // ngã
        else if (".".equals(toneKey)) toneIdx = 4; // nặng
        if (toneIdx < 0) return;

        if (mTarget == null) {
            InputConnection ic = refreshInputConn();
            if (ic != null) {
                try {
                    CharSequence before = ic.getTextBeforeCursor(4, 0);
                    if (before != null && before.length() > 0) {
                        int n = before.length();
                        for (int i = n - 1; i >= 0; i--) {
                            char c = before.charAt(i);
                            if (c == ' ') break;
                            char rep = mapVietnameseTone(c, toneIdx);
                            if (rep != 0) {
                                int tailLen = n - i;
                                StringBuilder sb = new StringBuilder(tailLen);
                                sb.append(rep);
                                for (int j = i + 1; j < n; j++) sb.append(before.charAt(j));
                                ic.deleteSurroundingText(tailLen, 0);
                                ic.commitText(sb.toString(), 1);
                                return;
                            }
                        }
                    }
                } catch (Throwable ignored) {}
            }
            return;
        }

        Editable ed = mTarget.getText();
        if (ed == null || ed.length() == 0) return;
        int pos = Math.max(0, mTarget.getSelectionStart());
        if (pos == 0) return;

        // Replace last vowel inside current word (look back up to 3 chars)
        int limit = Math.max(0, pos - 4);
        for (int i = pos - 1; i >= limit; i--) {
            char c = ed.charAt(i);
            if (c == ' ') break;
            char rep = mapVietnameseTone(c, toneIdx);
            if (rep != 0) {
                ed.replace(i, i + 1, String.valueOf(rep));
                return;
            }
        }
    }

    private static final String[] VN_BASE = {
            "aáàảãạ", "ăắằẳẵặ", "âấầẩẫậ",
            "eéèẻẽẹ", "êếềểễệ",
            "iíìỉĩị",
            "oóòỏõọ", "ôốồổỗộ", "ơớờởỡợ",
            "uúùủũụ", "ưứừửữự",
            "yýỳỷỹỵ"
    };

    private static char mapVietnameseTone(char c, int toneIdx) {
        boolean upper = Character.isUpperCase(c);
        char low = Character.toLowerCase(c);
        for (String group : VN_BASE) {
            if (group.indexOf(low) >= 0) {
                char out = group.charAt(1 + toneIdx);
                return upper ? Character.toUpperCase(out) : out;
            }
        }
        return 0;
    }

    private LinearLayout makeRow() {
        LinearLayout row = new LinearLayout(getContext());
        row.setOrientation(HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        return row;
    }

    private LinearLayout.LayoutParams rowParams(int bottomMarginDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(33));
        lp.bottomMargin = dp(bottomMarginDp);
        return lp;
    }

    private LinearLayout.LayoutParams keyLp(float weight, int rightMarginDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, weight);
        lp.rightMargin = dp(rightMarginDp);
        return lp;
    }

    private TextView makeKey(String label, int bgColor, int fgColor, float weight, boolean singleLetter) {
        TextView tv = new TextView(getContext());
        tv.setText(label);
        tv.setTextColor(fgColor);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, singleLetter ? 13.5f : 11.5f);
        tv.setGravity(Gravity.CENTER);
        tv.setIncludeFontPadding(false);
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(bgColor);
        gd.setCornerRadius(8f * mD);
        gd.setStroke(Math.max(1, Math.round(0.8f * mD)), 0x22FFFFFF);
        tv.setBackground(gd);
        tv.setClickable(true);
        return tv;
    }

    private int dp(float v) {
        return Math.round(v * mD);
    }
}
