package cn.study.yuwen.daily;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.view.WindowInsets;
import org.json.JSONObject;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Offline content only. No network permission, analytics, account or remote pages. */
public final class MainActivity extends Activity {
    private static final int EXPORT = 41, IMPORT = 42;
    private static final int MAX_BACKUP_BYTES = 2 * 1024 * 1024;
    private WebView web;
    private SharedPreferences prefs;
    private String pendingExport;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("study-records", MODE_PRIVATE);
        if (state != null) pendingExport = state.getString("pendingExport");
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(247, 246, 239));
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((view, insets) -> {
                Insets system = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                Insets keyboard = insets.getInsets(WindowInsets.Type.ime());
                view.setPadding(system.left, system.top, system.right, Math.max(system.bottom, keyboard.bottom));
                return insets;
            });
            root.requestApplyInsets();
        }
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setTextZoom(100);
        web.setBackgroundColor(Color.rgb(247, 246, 239));
        web.addJavascriptInterface(new AppBridge(), "AndroidApp");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return new WebResourceResponse("text/plain", "UTF-8", new ByteArrayInputStream(new byte[0]));
            }
        });
        try (InputStream input = getAssets().open("index.html")) {
            String html = new String(readLimited(input), StandardCharsets.UTF_8);
            // A stable HTTPS origin enables normal DOM APIs; all content is inline in this APK.
            web.loadDataWithBaseURL("https://study.local.invalid/", html, "text/html", "UTF-8", null);
        } catch (Exception error) {
            new AlertDialog.Builder(this).setTitle("内容加载失败").setMessage("请关闭后重新打开应用，或使用新版安装包覆盖安装。").setPositiveButton("关闭", (d, w) -> finish()).show();
        }
    }

    private byte[] readLimited(InputStream input) throws Exception {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        byte[] block = new byte[8192];
        int count;
        while ((count = input.read(block)) != -1) {
            if (buffer.size() + count > MAX_BACKUP_BYTES) throw new Exception("File too large");
            buffer.write(block, 0, count);
        }
        return buffer.toByteArray();
    }

    private void toast(String text) { runOnUiThread(() -> Toast.makeText(this, text, Toast.LENGTH_LONG).show()); }

    public final class AppBridge {
        @JavascriptInterface public String readState() { return prefs.getString("state", "{}"); }
        @JavascriptInterface public boolean saveState(String value) {
            if (value == null || value.length() > MAX_BACKUP_BYTES) return false;
            try { new JSONObject(value); return prefs.edit().putString("state", value).commit(); }
            catch (Exception error) { return false; }
        }
        @JavascriptInterface public void copyText(String text) {
            if (text == null) return;
            runOnUiThread(() -> {
                ClipboardManager manager = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                manager.setPrimaryClip(ClipData.newPlainText("语文训练记录", text));
                toast("已复制，可粘贴到备忘录");
            });
        }
        @JavascriptInterface public void exportBackup(String json) {
            if (json == null || json.length() > MAX_BACKUP_BYTES) return;
            runOnUiThread(() -> {
                pendingExport = json;
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("application/json");
                intent.putExtra(Intent.EXTRA_TITLE, "语文训练备份-" + new SimpleDateFormat("yyyy-MM-dd", Locale.CHINA).format(new Date()) + ".json");
                try { startActivityForResult(intent, EXPORT); }
                catch (Exception error) { pendingExport = null; toast("无法打开文件选择器，请使用复制记录"); }
            });
        }
        @JavascriptInterface public void importBackup() {
            runOnUiThread(() -> new AlertDialog.Builder(MainActivity.this)
                .setTitle("从备份恢复")
                .setMessage("恢复会替换应用内的现有记录。建议先导出当前记录，再选择本应用导出的 JSON 备份文件。")
                .setNegativeButton("取消", null)
                .setPositiveButton("选择备份", (dialog, which) -> {
                    Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    try { startActivityForResult(intent, IMPORT); }
                    catch (Exception error) { toast("无法打开文件选择器"); }
                }).show());
        }
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent result) {
        super.onActivityResult(requestCode, resultCode, result);
        if (resultCode != RESULT_OK || result == null || result.getData() == null) {
            if (requestCode == EXPORT) pendingExport = null;
            return;
        }
        Uri uri = result.getData();
        if (requestCode == EXPORT && pendingExport != null) {
            final String content = pendingExport;
            pendingExport = null;
            new Thread(() -> {
                try (OutputStream output = getContentResolver().openOutputStream(uri, "wt")) {
                    if (output == null) throw new Exception("No output stream");
                    output.write(content.getBytes(StandardCharsets.UTF_8));
                    output.flush();
                    toast("备份已保存");
                } catch (Exception error) { toast("备份未保存，请重试或复制记录"); }
            }, "study-export").start();
        } else if (requestCode == IMPORT) {
            new Thread(() -> {
                try (InputStream input = getContentResolver().openInputStream(uri)) {
                    if (input == null) throw new Exception("No input stream");
                    String json = new String(readLimited(input), StandardCharsets.UTF_8);
                    runOnUiThread(() -> web.evaluateJavascript("window.receiveStudyBackup(" + JSONObject.quote(json) + ")", null));
                } catch (Exception error) { toast("无法读取备份，请选择有效且小于2MB的备份文件"); }
            }, "study-import").start();
        }
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        if (pendingExport != null && pendingExport.length() < 200000) state.putString("pendingExport", pendingExport);
        super.onSaveInstanceState(state);
    }

    @Override protected void onResume() {
        super.onResume();
        if (web != null) {
            web.onResume();
            web.evaluateJavascript("if(typeof refreshDate==='function')refreshDate()", null);
        }
    }

    @Override protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override public void onBackPressed() {
        web.evaluateJavascript("document.getElementById('tab-today').getAttribute('aria-selected')", selected -> {
            if ("\"true\"".equals(selected)) finish();
            else web.evaluateJavascript("document.getElementById('tab-today').click()", null);
        });
    }

    @Override protected void onDestroy() {
        if (web != null) { web.removeJavascriptInterface("AndroidApp"); web.destroy(); }
        super.onDestroy();
    }
}
