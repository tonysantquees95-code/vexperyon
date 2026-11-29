package tech.vetorial.vexperyon;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Vexperyon no Android: abre o painel do servidor da Vetorial Tech (o mesmo visual da web).
 * Só o endereço do servidor abre aqui dentro, porque a ponte nativa (atualização e PDF) fica visível para a página.
 */
public class MainActivity extends Activity {
    private static final String SERVIDOR = "venus-servidor.tonysantquees95.workers.dev";
    private static final String PAINEL = "https://" + SERVIDOR + "/vexperyon";
    static final String ACAO_INSTALAR = "tech.vetorial.vexperyon.INSTALAR";

    private WebView web;
    private View semConexao;

    private final BroadcastReceiver instalacao = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) {
            // o Android pede a confirmação da pessoa; abrimos a tela dele
            int situacao = i.getIntExtra(android.content.pm.PackageInstaller.EXTRA_STATUS, -999);
            if (situacao == android.content.pm.PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent confirmar = Build.VERSION.SDK_INT >= 33 ? i.getParcelableExtra(Intent.EXTRA_INTENT, Intent.class) : antigo(i);
                if (confirmar != null) startActivity(confirmar.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            }
        }
    };

    @SuppressWarnings("deprecation")
    private static Intent antigo(Intent i) { return i.getParcelableExtra(Intent.EXTRA_INTENT); }

    static boolean doPainel(Uri u) {
        return u != null && "https".equals(u.getScheme()) && SERVIDOR.equals(u.getHost()) && u.getPort() == -1 && u.getUserInfo() == null;
    }

    @Override protected void onCreate(Bundle estado) {
        super.onCreate(estado);
        FrameLayout raiz = new FrameLayout(this);
        raiz.setBackgroundColor(Color.parseColor("#05070F"));
        // o app fica ENTRE a barra de notificações e a barra de navegação (e acima do teclado)
        raiz.setOnApplyWindowInsetsListener((v, insets) -> {
            android.graphics.Insets b = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(b.left, b.top, b.right, b.bottom);
            return WindowInsets.CONSUMED;
        });

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#05070F"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.addJavascriptInterface(new Ponte(this), "VexperyonAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !doPainel(r.getUrl()); // qualquer outro endereço é recusado
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) semConexao.setVisibility(View.VISIBLE);
            }
        });
        raiz.addView(web);
        semConexao = telaSemConexao();
        semConexao.setVisibility(View.GONE);
        raiz.addView(semConexao);
        setContentView(raiz);

        IntentFilter filtro = new IntentFilter(ACAO_INSTALAR);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(instalacao, filtro, Context.RECEIVER_NOT_EXPORTED);
        else registrarAntigo(filtro);
        web.loadUrl(PAINEL);
    }

    @SuppressWarnings("UnspecifiedRegisterReceiverFlag")
    private void registrarAntigo(IntentFilter filtro) { registerReceiver(instalacao, filtro); }

    private View telaSemConexao() {
        LinearLayout caixa = new LinearLayout(this);
        caixa.setOrientation(LinearLayout.VERTICAL);
        caixa.setGravity(Gravity.CENTER);
        caixa.setBackgroundColor(Color.parseColor("#05070F"));
        int m = (int) (24 * getResources().getDisplayMetrics().density);
        caixa.setPadding(m, m, m, m);
        TextView t = new TextView(this);
        t.setText("Sem conexão com o servidor.\nConfira a internet.");
        t.setTextColor(Color.parseColor("#EEF3FB"));
        t.setTextSize(16);
        t.setGravity(Gravity.CENTER);
        t.setPadding(0, 0, 0, m);
        Button b = new Button(this);
        b.setText("Tentar de novo");
        b.setAllCaps(false);
        b.setTextColor(Color.parseColor("#03121A"));
        android.graphics.drawable.GradientDrawable fundo = new android.graphics.drawable.GradientDrawable(
            android.graphics.drawable.GradientDrawable.Orientation.LEFT_RIGHT, new int[]{Color.parseColor("#22D3EE"), Color.parseColor("#A78BFA")});
        fundo.setCornerRadius(m);
        b.setBackground(fundo);
        b.setPadding(m, 0, m, 0);
        b.setOnClickListener(v -> { semConexao.setVisibility(View.GONE); web.loadUrl(PAINEL); });
        caixa.addView(t);
        caixa.addView(b);
        return caixa;
    }

    /** Voltar: o painel fecha o menu ou volta ao Início; no Início, o app sai. */
    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() {
        web.evaluateJavascript("window.vexperyonVoltar ? window.vexperyonVoltar() : false", usou -> {
            if ("true".equals(usou)) return;
            if (web.canGoBack()) web.goBack(); else finish();
        });
    }

    @Override protected void onDestroy() {
        unregisterReceiver(instalacao);
        web.destroy();
        super.onDestroy();
    }
}
