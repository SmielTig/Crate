package local.crate;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

public class MainActivity extends Activity {
    static int port;
    private static WebView page;

    static void js(String code) {
        if (page != null) page.post(() -> page.evaluateJavascript(code, null));
    }

    public class Bridge {
        @android.webkit.JavascriptInterface
        public void busy(boolean busy) {
            android.content.Intent i = new android.content.Intent(MainActivity.this, DownloadService.class)
                .putExtra("busy", busy);
            try {
                if (busy && android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(i);
                else startService(i);
            } catch (RuntimeException e) {
                android.util.Log.w("Crate", "Could not change the download service", e);
            }
        }

        @android.webkit.JavascriptInterface
        public void state(String title, String artist, String id, boolean playing) {
            android.content.Intent i = new android.content.Intent(MainActivity.this, PlayerService.class)
                .putExtra("title", title).putExtra("artist", artist)
                .putExtra("id", id).putExtra("playing", playing);
            if (android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(i);
            else startService(i);
        }
    }

    @Override
    public void onBackPressed() {
        if (page == null) { moveTaskToBack(true); return; }
        // Back leaves an open playlist first, then sends the app to the background
        page.evaluateJavascript("goBack()", left -> { if (!"true".equals(left)) moveTaskToBack(true); });
    }

    @Override
    protected void onDestroy() {
        stopService(new android.content.Intent(this, PlayerService.class));
        stopService(new android.content.Intent(this, DownloadService.class));
        if (page != null) page.destroy();
        page = null;
        super.onDestroy();
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        if (android.os.Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0)
            requestPermissions(new String[] {"android.permission.POST_NOTIFICATIONS"}, 1);
        if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
        if (port == 0) port = Python.getInstance().getModule("android")
            .callAttr("start", getApplicationInfo().nativeLibraryDir + "/libqjs.so").toInt();
        WebView web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "Android");
        page = web;
        setContentView(web);
        web.loadUrl("http://127.0.0.1:" + port);
    }
}
