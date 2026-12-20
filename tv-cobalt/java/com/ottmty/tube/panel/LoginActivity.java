package com.ottmty.tube.panel;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.PorterDuff;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.util.DisplayMetrics;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Entrada de la app: pantalla de inicio de sesión (tema oscuro) ligada al panel ibo. Sin sesión no se
 * pasa de aquí; con sesión se muestra un resumen de la cuenta unos segundos y se abre YouTube (Cobalt).
 * En horizontal usa dos columnas para que todo quepa sin hacer scroll.
 */
public class LoginActivity extends Activity {
    /** Segundos que se ve la cuenta (con su vencimiento) antes de entrar sola. */
    private static final long WELCOME_MS = 4000L;

    private final Handler mMain = new Handler(Looper.getMainLooper());
    private EditText mUser;
    private EditText mPass;
    private Button mButton;
    private TextView mError;
    private ProgressBar mProgress;
    private boolean mBusy;
    private boolean mWelcomeDone;
    private final Runnable mAutoOpen = new Runnable() {
        @Override
        public void run() {
            if (!mWelcomeDone && !isFinishing()) openApp();
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        PanelServer.start(this);
        if (PanelSession.isLoggedIn(this)) {
            // Cada apertura: se revisa la cuenta y se muestra un resumen corto antes de entrar.
            PanelGate.revalidate(this, true);
            Intent in = getIntent();
            if (in != null && in.getData() != null) {
                // Enlace o "enviar a la TV": entra directo, sin pantalla de resumen.
                openApp();
                return;
            }
            buildWelcome();
            return;
        }
        buildUi();
        String notice = PanelSession.takeNotice();
        if (!notice.isEmpty()) showError(notice);
    }

    private boolean isLandscape() {
        DisplayMetrics m = getResources().getDisplayMetrics();
        return m.widthPixels > m.heightPixels;
    }

    private int heightDp() {
        DisplayMetrics m = getResources().getDisplayMetrics();
        return Math.round(m.heightPixels / m.density);
    }

    private static LinearLayout.LayoutParams lp(int w, int h) {
        return new LinearLayout.LayoutParams(w, h);
    }

    /** Raíz común: horizontal (dos columnas) en pantalla ancha, vertical en pantalla alta. */
    private LinearLayout newRoot(Context c) {
        LinearLayout outer = new LinearLayout(c);
        outer.setOrientation(isLandscape() ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        outer.setGravity(Gravity.CENTER);
        outer.setBackgroundColor(PanelUi.BG);
        int pad = PanelUi.dp(c, isLandscape() ? 24 : 24);
        outer.setPadding(pad, pad, pad, pad);
        return outer;
    }

    private LinearLayout newColumn(Context c, LinearLayout outer) {
        LinearLayout col = new LinearLayout(c);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER_HORIZONTAL | Gravity.CENTER_VERTICAL);
        int gap = PanelUi.dp(c, 16);
        if (isLandscape()) {
            LinearLayout.LayoutParams p = lp(0, ViewGroup.LayoutParams.WRAP_CONTENT);
            p.weight = 1;
            p.leftMargin = gap;
            p.rightMargin = gap;
            outer.addView(col, p);
        } else {
            outer.addView(col, lp(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        }
        return col;
    }

    private void addBrand(Context c, LinearLayout col, String subtitleText) {
        boolean compact = heightDp() < 420;
        PanelUi.MarkView mark = new PanelUi.MarkView(c);
        int markSize = PanelUi.dp(c, compact ? 72 : 96);
        col.addView(mark, lp(markSize, markSize));

        TextView title = PanelUi.text(c, PanelConfig.APP_NAME, compact ? 28 : 32, PanelUi.WHITE, true);
        title.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tl = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tl.topMargin = PanelUi.dp(c, 12);
        col.addView(title, tl);

        if (subtitleText != null) {
            TextView sub = PanelUi.text(c, subtitleText, 15, PanelUi.GRAY, false);
            sub.setGravity(Gravity.CENTER);
            LinearLayout.LayoutParams sl = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            sl.topMargin = PanelUi.dp(c, 4);
            col.addView(sub, sl);
        }
    }

    /** Pantalla corta con la cuenta: entra sola; con OK (o tocando) se puede continuar o cerrar sesión. */
    private void buildWelcome() {
        final Context c = this;
        LinearLayout outer = newRoot(c);

        LinearLayout left = newColumn(c, outer);
        addBrand(c, left, null);

        LinearLayout right = newColumn(c, outer);
        String info = "Cuenta: " + PanelSession.getUser(c);
        long exp = PanelSession.getExpires(c);
        if (exp > 0) {
            info += "\nVence: " + new SimpleDateFormat("dd/MM/yyyy", new Locale("es", "MX")).format(new Date(exp * 1000L));
        }
        TextView acc = PanelUi.text(c, info, 18, PanelUi.WHITE, false);
        acc.setGravity(Gravity.CENTER);
        right.addView(acc, lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        final LinearLayout buttons = new LinearLayout(c);
        buttons.setOrientation(LinearLayout.VERTICAL);
        buttons.setVisibility(View.GONE);
        final Button go = PanelUi.button(c, "Continuar", true);
        go.setOnClickListener(v -> openApp());
        Button out = PanelUi.button(c, "Cerrar sesión", false);
        out.setOnClickListener(v -> {
            mWelcomeDone = true;
            PanelGate.userLogout(this);
            finish();
        });
        buttons.addView(go, lp(PanelUi.dp(c, 280), PanelUi.dp(c, 52)));
        LinearLayout.LayoutParams ol = lp(PanelUi.dp(c, 280), PanelUi.dp(c, 52));
        ol.topMargin = PanelUi.dp(c, 12);
        buttons.addView(out, ol);
        LinearLayout.LayoutParams bl = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bl.topMargin = PanelUi.dp(c, 22);
        right.addView(buttons, bl);

        final TextView hint = PanelUi.text(c, "Entrando… (OK para opciones)", 13, PanelUi.GRAY, false);
        hint.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams hl = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hl.topMargin = PanelUi.dp(c, 22);
        right.addView(hint, hl);

        final ProgressBar bar = new ProgressBar(c);
        bar.getIndeterminateDrawable().setColorFilter(PanelUi.RED, PorterDuff.Mode.SRC_IN);
        LinearLayout.LayoutParams pl = lp(PanelUi.dp(c, 32), PanelUi.dp(c, 32));
        pl.topMargin = PanelUi.dp(c, 12);
        right.addView(bar, pl);

        setContentView(outer);
        final Runnable showOptions = () -> {
            if (mWelcomeDone || buttons.getVisibility() == View.VISIBLE) return;
            mMain.removeCallbacks(mAutoOpen);
            hint.setVisibility(View.GONE);
            bar.setVisibility(View.GONE);
            buttons.setVisibility(View.VISIBLE);
            go.requestFocus();
        };
        // Cualquier tecla (OK, flechas) o un toque detiene la entrada automática y muestra las opciones.
        outer.setFocusable(true);
        outer.setFocusableInTouchMode(true);
        outer.requestFocus();
        outer.setOnKeyListener((v, keyCode, event) -> {
            if (event.getAction() == KeyEvent.ACTION_DOWN && keyCode != KeyEvent.KEYCODE_BACK) {
                showOptions.run();
                return true;
            }
            return false;
        });
        // Aviso de vencimiento (4 días o menos): la entrada automática espera a que se cierre.
        boolean notice = PanelNotice.showIfDue(this, () -> {
            if (!mWelcomeDone && buttons.getVisibility() != View.VISIBLE) mMain.postDelayed(mAutoOpen, 1500L);
        });
        if (!notice) mMain.postDelayed(mAutoOpen, WELCOME_MS);
        checkScript(right);
    }

    /** Revisa que el panel entregue el script de YouTube; si no, lo avisa en pantalla. */
    private void checkScript(final LinearLayout where) {
        final Context c = this;
        new Thread(() -> {
            int code = -1;
            String type = "";
            try {
                java.net.HttpURLConnection h = (java.net.HttpURLConnection) new java.net.URL(PanelConfig.PANEL_BASE + "/api/yt.php").openConnection();
                h.setConnectTimeout(6000);
                h.setReadTimeout(6000);
                h.setRequestMethod("HEAD");
                h.setInstanceFollowRedirects(false);
                code = h.getResponseCode();
                type = String.valueOf(h.getContentType());
                h.disconnect();
            } catch (Exception ignored) {
            }
            final boolean ok = code == 200 && type.toLowerCase(Locale.US).contains("javascript");
            final String msg = code < 0 ? "Sin conexión al panel: YouTube abrirá sin las mejoras."
                    : "No se encontró el script del panel (" + code + "): YouTube abrirá sin las mejoras.";
            if (!ok) mMain.post(() -> {
                if (isFinishing() || mWelcomeDone) return;
                TextView t = PanelUi.text(c, msg, 12, PanelUi.ERROR, false);
                t.setGravity(Gravity.CENTER);
                LinearLayout.LayoutParams p = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                p.topMargin = PanelUi.dp(c, 14);
                where.addView(t, p);
            });
        }).start();
    }

    @Override
    protected void onDestroy() {
        mMain.removeCallbacks(mAutoOpen);
        super.onDestroy();
    }

    private void buildUi() {
        final Context c = this;
        ScrollView scroll = new ScrollView(c);
        scroll.setBackgroundColor(PanelUi.BG);
        scroll.setFillViewport(true);

        LinearLayout outer = newRoot(c);
        scroll.addView(outer, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        // El ScrollView solo hace de red de seguridad: en horizontal todo cabe sin desplazarse.
        outer.setMinimumHeight(getResources().getDisplayMetrics().heightPixels);

        LinearLayout left = newColumn(c, outer);
        addBrand(c, left, "Inicia sesión con tu cuenta");

        LinearLayout col = isLandscape() ? newColumn(c, outer) : left;
        if (!isLandscape()) {
            // En vertical, un poco de aire entre el título y los campos.
            View gap = new View(c);
            col.addView(gap, lp(1, PanelUi.dp(c, 20)));
        }

        mUser = field(c, "Usuario", false);
        mPass = field(c, "Contraseña", true);
        mUser.setImeOptions(EditorInfo.IME_ACTION_NEXT);
        mPass.setImeOptions(EditorInfo.IME_ACTION_DONE);
        mPass.setOnEditorActionListener((v, actionId, event) -> {
            submit();
            return true;
        });
        int fieldW = ViewGroup.LayoutParams.MATCH_PARENT;
        col.addView(mUser, fieldParams(c, 0, fieldW));
        col.addView(mPass, fieldParams(c, 12, fieldW));

        mError = PanelUi.text(c, "", 14, PanelUi.ERROR, false);
        mError.setGravity(Gravity.CENTER);
        mError.setVisibility(View.GONE);
        LinearLayout.LayoutParams errLp = lp(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        errLp.topMargin = PanelUi.dp(c, 10);
        col.addView(mError, errLp);

        mButton = PanelUi.button(c, "Entrar", true);
        mButton.setOnClickListener(v -> submit());
        LinearLayout.LayoutParams btnLp = lp(ViewGroup.LayoutParams.MATCH_PARENT, PanelUi.dp(c, 52));
        btnLp.topMargin = PanelUi.dp(c, 16);
        col.addView(mButton, btnLp);

        mProgress = new ProgressBar(c);
        mProgress.getIndeterminateDrawable().setColorFilter(PanelUi.RED, PorterDuff.Mode.SRC_IN);
        mProgress.setVisibility(View.GONE);
        LinearLayout.LayoutParams progLp = lp(PanelUi.dp(c, 28), PanelUi.dp(c, 28));
        progLp.topMargin = PanelUi.dp(c, 8);
        col.addView(mProgress, progLp);

        TextView footer = PanelUi.text(c, "Usa el usuario y la contraseña que te dieron.", 13, PanelUi.GRAY, false);
        footer.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams footLp = lp(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        footLp.topMargin = PanelUi.dp(c, 12);
        col.addView(footer, footLp);

        setContentView(scroll);
        mUser.requestFocus();
    }

    private EditText field(Context c, String hint, boolean password) {
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setHintTextColor(PanelUi.GRAY);
        e.setTextColor(PanelUi.WHITE);
        e.setTextSize(16);
        e.setSingleLine(true);
        e.setBackground(PanelUi.fieldBackground(c));
        int h = PanelUi.dp(c, 16);
        e.setPadding(h, PanelUi.dp(c, 14), h, PanelUi.dp(c, 14));
        e.setInputType(password
                ? (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD)
                : (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS));
        e.setFocusable(true);
        return e;
    }

    private LinearLayout.LayoutParams fieldParams(Context c, int topDp, int width) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(width, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = PanelUi.dp(c, topDp);
        return lp;
    }

    private void submit() {
        if (mBusy) return;
        final String user = mUser.getText().toString().trim();
        final String pass = mPass.getText().toString();
        if (user.isEmpty() || pass.isEmpty()) {
            showError("Ingresa tu usuario y tu contraseña.");
            return;
        }
        hideKeyboard();
        setBusy(true);
        new Thread(() -> {
            final PanelLogin.Result result = PanelLogin.login(user, pass, PanelSession.getDeviceId(this), PanelSession.getDeviceLabel());
            mMain.post(() -> onResult(user, pass, result));
        }).start();
    }

    private void onResult(String user, String pass, PanelLogin.Result r) {
        if (isFinishing()) return;
        setBusy(false);
        switch (r.status) {
            case SUCCESS:
                PanelSession.save(this, user, pass, r);
                buildWelcome();
                break;
            case EXPIRED:
                showError("Tu cuenta venció. Renuévala para entrar.");
                break;
            case DEVICE_LIMIT:
                showError("Esta cuenta ya tiene sus " + (r.deviceMax > 0 ? r.deviceMax : 4)
                        + " dispositivos registrados. Cierra sesión en otro equipo o pide que lo quiten.");
                break;
            case INVALID:
                showError("Usuario o contraseña incorrectos.");
                break;
            default:
                showError("No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.");
                break;
        }
    }

    private void setBusy(boolean busy) {
        mBusy = busy;
        mButton.setEnabled(!busy);
        mButton.setText(busy ? "Verificando…" : "Entrar");
        mProgress.setVisibility(busy ? View.VISIBLE : View.GONE);
        if (busy) mError.setVisibility(View.GONE);
    }

    private void showError(String message) {
        mError.setText(message);
        mError.setVisibility(View.VISIBLE);
    }

    private void hideKeyboard() {
        InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
        View focus = getCurrentFocus();
        if (imm != null && focus != null) imm.hideSoftInputFromWindow(focus.getWindowToken(), 0);
    }

    private void openApp() {
        if (mWelcomeDone) return;
        mWelcomeDone = true;
        Intent i = new Intent();
        i.setClassName(getPackageName(), PanelConfig.SPLASH_CLASS);
        // Enlaces o "enviar a la TV" que llegaron a esta pantalla pasan tal cual a YouTube.
        Intent src = getIntent();
        if (src != null) {
            if (src.getAction() != null && !Intent.ACTION_MAIN.equals(src.getAction())) i.setAction(src.getAction());
            if (src.getData() != null) i.setData(src.getData());
            if (src.getExtras() != null) i.putExtras(src.getExtras());
        }
        startActivity(i);
        finish();
    }
}
