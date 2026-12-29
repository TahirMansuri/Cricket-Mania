package com.tahirmansuri.cricketmania;

import android.app.Activity;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.util.Collections;

/** Shows the game, which is packed inside the app, in a full-screen WebView. The page itself never reaches the internet; Updater fetches newer game files. */
public class MainActivity extends Activity {
  private static final String HOST = "appassets.androidplatform.net";
  /** Asked in this order: the second only when the first cannot give a whole game. Both are fed from the same repository. */
  private static final String[] SITES = { "https://cricket-mania.pages.dev/", "https://play.cricketmania.workers.dev/" };
  private static final long AGAIN = 6 * 3600 * 1000L;
  private WebView web;
  private Updater up;
  private long asked;
  private volatile boolean asking, ready;

  @Override protected void onCreate(Bundle state) {
    super.onCreate(state);
    requestWindowFeature(Window.FEATURE_NO_TITLE);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
    setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
    useCutout();
    web = new WebView(this);
    web.setBackgroundColor(0xFFF0B767);
    web.setOverScrollMode(View.OVER_SCROLL_NEVER);
    web.setVerticalScrollBarEnabled(false);
    web.setHorizontalScrollBarEnabled(false);
    WebSettings s = web.getSettings();
    s.setJavaScriptEnabled(true);
    s.setDomStorageEnabled(true);
    s.setMediaPlaybackRequiresUserGesture(false);
    s.setAllowFileAccess(false);
    s.setAllowContentAccess(false);
    s.setTextZoom(100);
    web.setWebViewClient(new Client());
    setContentView(web);
    hideBars();
    if (Build.VERSION.SDK_INT >= 33) Back.listen(this);
    try {
      up = new Updater(new File(getNoBackupFilesDir(), "game"), new Updater.Packed() {
        @Override public InputStream open(String p) throws IOException { return getAssets().open("www/" + p); }
      }, SITES);
    } catch (IOException e) { throw new IllegalStateException(e); }
    load();
  }

  private void load() {
    ready = false;
    up.begin();
    web.clearCache(true);   // so that nothing of the game before is mixed in
    web.postDelayed(new Runnable() { @Override public void run() { look(); } }, 60000);   // also when the game does not open: a newer one may
    web.loadUrl("https://" + HOST + "/index.html");
  }

  /** Looks for a newer game in the background, at the start and then at most every six hours. */
  private void look() {
    long t = SystemClock.elapsedRealtime();
    if (asking || ready || asked != 0 && t - asked < AGAIN) return;
    asked = t; asking = true;
    Thread w = new Thread("update") {
      @Override public void run() { try { ready = up.check(); } finally { asking = false; } }
    };
    w.setPriority(Thread.MIN_PRIORITY);
    w.start();
  }

  /** Back in the app after leaving it: a newer game that is ready is opened now, but never in the middle of a match. */
  @Override protected void onRestart() {
    super.onRestart();
    if (ready) web.evaluateJavascript("!!window.appEvent&&appEvent('fresh')===true", new ValueCallback<String>() {
      @Override public void onReceiveValue(String menu) { if (ready && "true".equals(menu)) load(); }
    });
  }

  private String version() {
    String v = "";
    try { v = getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception e) { /* only the number of the game */ }
    return v + " (" + up.number() + ")";
  }

  /** Lets the picture run up to the edge beside a camera hole (the field is newer than the SDK this is compiled with). */
  private void useCutout() {
    if (Build.VERSION.SDK_INT < 28) return;
    try {
      WindowManager.LayoutParams p = getWindow().getAttributes();
      p.getClass().getField("layoutInDisplayCutoutMode").setInt(p, 1);
      getWindow().setAttributes(p);
    } catch (Exception e) { /* the bars stay black beside the camera */ }
  }

  private void hideBars() {
    getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
        | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
  }

  @Override public void onWindowFocusChanged(boolean has) { super.onWindowFocusChanged(has); if (has) hideBars(); }
  @Override protected void onPause() { web.evaluateJavascript("window.appEvent&&appEvent('hide')", null); web.onPause(); super.onPause(); }
  @Override protected void onResume() { super.onResume(); web.onResume(); if (asked != 0) look(); web.evaluateJavascript("window.appEvent&&appEvent('show')", null); hideBars(); }
  @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }

  /** Back closes what is open in the game; on the start screen it leaves the app. */
  @Override public void onBackPressed() { goBack(); }

  void goBack() {
    web.evaluateJavascript("window.appEvent?appEvent('back'):false", new ValueCallback<String>() {
      @Override public void onReceiveValue(String used) { if (!"true".equals(used)) finish(); }
    });
  }

  /** Android 16 no longer calls onBackPressed; from Android 13 on this listener does the same work. */
  private static class Back implements OnBackInvokedCallback {
    private final MainActivity app;
    Back(MainActivity a) { app = a; }
    @Override public void onBackInvoked() { app.goBack(); }
    static void listen(MainActivity a) {
      try {
        Object d = Activity.class.getMethod("getOnBackInvokedDispatcher").invoke(a);
        ((OnBackInvokedDispatcher) d).registerOnBackInvokedCallback(0, new Back(a));
      } catch (Exception e) { /* older Android: onBackPressed is still called */ }
    }
  }

  private static String type(String p) {
    if (p.endsWith(".html")) return "text/html";
    if (p.endsWith(".js")) return "text/javascript";
    if (p.endsWith(".webp")) return "image/webp";
    if (p.endsWith(".woff2")) return "font/woff2";
    return "application/octet-stream";
  }

  private class Client extends WebViewClient {
    @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
      Uri u = r.getUrl();
      String path = u.getPath() == null || u.getPath().length() < 2 ? "index.html" : u.getPath().substring(1);
      try {
        if (!HOST.equals(u.getHost())) throw new IOException();
        if (path.equals("opened")) {   // the game tells that it has opened, and gets the version for its "about" page
          up.opened();
          runOnUiThread(new Runnable() { @Override public void run() { look(); } });
          return new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(version().getBytes("UTF-8")));
        }
        return new WebResourceResponse(type(path), path.endsWith(".js") || path.endsWith(".html") ? "utf-8" : null, 200, "OK", Collections.singletonMap("Cache-Control", "no-store"), up.open(path));
      } catch (IOException e) {
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not found", null, new ByteArrayInputStream(new byte[0]));
      }
    }
    @SuppressWarnings("deprecation")
    @Override public boolean shouldOverrideUrlLoading(WebView v, String url) { return !HOST.equals(Uri.parse(url).getHost()); }
  }
}
