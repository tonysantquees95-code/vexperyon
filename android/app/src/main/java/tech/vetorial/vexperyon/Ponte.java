package tech.vetorial.vexperyon;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.provider.MediaStore;
import android.provider.Settings;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.widget.Toast;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.Locale;

/**
 * O que o painel não consegue fazer sozinho: atualizar o próprio app (baixar com barra e instalar só quando a pessoa tocar)
 * e salvar ou compartilhar o PDF. Só baixa do GitHub do próprio Vexperyon e confere o SHA-256 publicado.
 */
public final class Ponte {
    private static final String ORIGEM = "/tonysantquees95-code/vexperyon/releases/download/";
    private static final long MAXIMO = 80L * 1024 * 1024;

    private final Activity tela;
    private volatile String estado = "parada"; // parada, baixando, pronta, erro
    private volatile String erro = "";
    private volatile long feitos = 0, total = 0;

    Ponte(Activity tela) { this.tela = tela; }

    private File arquivo() { return new File(tela.getCacheDir(), "vexperyon-atualizacao.apk"); }

    @JavascriptInterface
    public int versao() {
        try { return (int) tela.getPackageManager().getPackageInfo(tela.getPackageName(), 0).getLongVersionCode(); } catch (Exception e) { return 0; }
    }

    static boolean urlPermitida(String url) {
        try {
            URL u = new URL(url);
            return u.getProtocol().equals("https") && u.getHost().equalsIgnoreCase("github.com") && u.getUserInfo() == null && !u.getPath().contains("..")
                && u.getPath().toLowerCase(Locale.ROOT).startsWith(ORIGEM);
        } catch (Exception e) { return false; }
    }

    @JavascriptInterface
    public synchronized String baixarAtualizacao(String url, String sha256, double tamanho) {
        if (!urlPermitida(url)) return "Endereço de atualização não permitido.";
        if (sha256 == null || !sha256.matches("[0-9a-fA-F]{64}")) return "A publicação veio sem a assinatura do arquivo.";
        if (estado.equals("baixando")) return "";
        estado = "baixando"; erro = ""; feitos = 0; total = (long) tamanho;
        new Thread(() -> baixar(url, sha256)).start();
        return "";
    }

    private void baixar(String url, String sha256) {
        File apk = arquivo();
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(20000);
            c.setReadTimeout(30000);
            if (c.getResponseCode() != 200 || !"https".equals(c.getURL().getProtocol())) throw new Exception("Não consegui baixar a atualização.");
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(apk)) {
                byte[] b = new byte[64 * 1024];
                int n;
                while ((n = in.read(b)) > 0) {
                    out.write(b, 0, n);
                    md.update(b, 0, n);
                    feitos += n;
                    if (feitos > MAXIMO) throw new Exception("O arquivo é maior que o esperado.");
                }
            }
            StringBuilder h = new StringBuilder();
            for (byte x : md.digest()) h.append(String.format("%02x", x));
            if (!sha256.equalsIgnoreCase(h.toString())) throw new Exception("O arquivo baixado não confere com o publicado. Nada foi instalado.");
            estado = "pronta";
        } catch (Exception e) {
            apk.delete();
            String m = e.getMessage();
            erro = m != null && m.endsWith(".") ? m : "Não consegui baixar a atualização. Confira a internet.";
            estado = "erro";
        }
    }

    @JavascriptInterface
    public String progresso() {
        try { return new org.json.JSONObject().put("estado", estado).put("feitos", feitos).put("total", total).put("erro", erro).toString(); }
        catch (Exception e) { return "{\"estado\":\"erro\"}"; }
    }

    @JavascriptInterface
    public String instalarAtualizacao() {
        File apk = arquivo();
        if (!estado.equals("pronta") || !apk.isFile()) return "Ainda não há atualização baixada.";
        if (!tela.getPackageManager().canRequestPackageInstalls()) {
            tela.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + tela.getPackageName())));
            return "Libere a instalação para o Vexperyon na tela que abriu e toque em Instalar de novo.";
        }
        try {
            PackageInstaller instalador = tela.getPackageManager().getPackageInstaller();
            PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            p.setAppPackageName(tela.getPackageName()); // só atualiza o próprio Vexperyon
            int id = instalador.createSession(p);
            try (PackageInstaller.Session s = instalador.openSession(id)) {
                try (OutputStream out = s.openWrite("apk", 0, apk.length()); InputStream in = new FileInputStream(apk)) {
                    byte[] b = new byte[64 * 1024];
                    int n;
                    while ((n = in.read(b)) > 0) out.write(b, 0, n);
                    s.fsync(out);
                }
                Intent resposta = new Intent(MainActivity.ACAO_INSTALAR).setPackage(tela.getPackageName());
                s.commit(PendingIntent.getBroadcast(tela, id, resposta, PendingIntent.FLAG_UPDATE_CURRENT | (android.os.Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0)).getIntentSender());
            }
            return "";
        } catch (Exception e) {
            return "Não consegui abrir a instalação.";
        }
    }

    /** Guarda o PDF em Downloads/Vexperyon e, se pedido, abre a janela de compartilhar. */
    @JavascriptInterface
    public String entregarPdf(String nome, String base64, boolean compartilhar) {
        if (nome == null || !nome.matches("[a-z0-9-]{1,60}\\.pdf") || base64 == null || base64.length() > 40_000_000) return "Arquivo inválido.";
        try {
            byte[] dados = Base64.decode(base64, Base64.DEFAULT);
            ContentValues v = new ContentValues();
            v.put(MediaStore.Downloads.DISPLAY_NAME, nome);
            v.put(MediaStore.Downloads.MIME_TYPE, "application/pdf");
            v.put(MediaStore.Downloads.RELATIVE_PATH, "Download/Vexperyon");
            Uri onde = tela.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            if (onde == null) return "Não consegui salvar o PDF.";
            try (OutputStream out = tela.getContentResolver().openOutputStream(onde)) { out.write(dados); }
            tela.runOnUiThread(() -> {
                if (!compartilhar) { Toast.makeText(tela, "PDF salvo em Downloads/Vexperyon", Toast.LENGTH_LONG).show(); return; }
                Intent i = new Intent(Intent.ACTION_SEND).setType("application/pdf").putExtra(Intent.EXTRA_STREAM, onde).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                i.setClipData(ClipData.newRawUri(nome, onde));
                tela.startActivity(Intent.createChooser(i, "Enviar o relatório"));
            });
            return "";
        } catch (Exception e) {
            return "Não consegui salvar o PDF.";
        }
    }
}
