#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capacitor 가 만든 android/app/src/main/AndroidManifest.xml 과 MainActivity.java 를 패치한다.
 - AndroidManifest: INTERNET · ACCESS_FINE_LOCATION · ACCESS_COARSE_LOCATION 권한 + tel:/https:/nmap: 인텐트 queries 추가 (이미 있으면 그대로 둠)
   v40: <queries> 에 <package android:name="com.nhn.android.nmap" /> 추가 (Android 11+ 패키지 가시성 — 네이버지도 앱 확인/연결용)
 - MainActivity: 앱 첫 실행 시 위치 권한(ACCESS_FINE_LOCATION · ACCESS_COARSE_LOCATION) 런타임 요청 추가
   (이미 허용돼 있으면 다시 묻지 않고, 한 번 물은 뒤에는 자동으로 다시 묻지 않으며, 거부해도 앱이 그대로 동작한다)
   v40: WebViewClient 를 확장해 intent://(네이버지도 패키지 com.nhn.android.nmap) · nmap:// 링크를
   네이버지도 네이티브 앱으로 넘기고, 앱이 없으면 S.browser_fallback_url(https://map.naver.com/...)로 폴백한다.
   v44: onBackPressed — 전체화면 지도·시트/모달이 열려 있으면 앱을 끄지 않고 웹앱의 __wasteHandleBack() 을 통해
   history.back() → popstate 로 가장 위 오버레이부터 닫는다. 닫을 오버레이가 없으면 WebView 기록이 남아 있을 때만
   한 번 되돌리고, 아니면 기본 뒤로가기로 앱을 닫는다.
   v45: 메인 화면에서 뒤로가기 두 번(2초 안) → 앱 종료. 처음 누르면 안내 토스트(뒤로 버튼을 한 번 더 누르면 종료돼요),
   오버레이를 닫았을 때('1')는 lastBackAt = 0 으로 타이머를 초기화한다.
   v49: onCreate 에서 WebView 텍스트 배율 setTextZoom(100) 고정 — 휴대폰 시스템 글자 크기를 키워 놔도 APK 안 글씨가 커지지 않는다
   (앱 내부 큰 글씨 토글은 CSS html.large-text 로 그대로 동작 · v40 intent://·nmap:// 처리와 v45 두 번 뒤로가기 종료 토스트는 그대로).
   v95: 앱 안 자동 라이브 업데이트 — WebView origin(https://localhost)은 그대로 두고(localStorage 보존)
   MainActivity 가 https://localhost/ · /index.html 요청을 가로채 getFilesDir()/live_web/index.html 로 응답한다.
   · live_web/version.txt 가 APK 내장 versionName 보다 새로울 때만 서빙(새 APK 설치 시 옛 라이브 파일 정리)
   · onCreate/onResume(5분 스로틀) 때 백그라운드에서 https://monokuro9799.github.io/donggu-waste-app/version.json 확인
   · 더 새 버전이면 index.html 을 index.html.tmp 로 받아 검증(HTTP 200 · 1MB 이상 · meta app-version 일치 · </html> 종료 · app-live-update-ready 포함) 후 원자적 교체
   · 성공하면 window 로 CustomEvent(app-live-update-ready, detail.version) 를 쏘아 새 버전 배너에 [지금 적용] 표시
   · 페이지 로드 8초 뒤 window.__wasteBootAt 확인, 없으면 라이브 파일 삭제 후 번들로 롤백(그 버전은 live_bad_version 으로 다시 받지 않음)
   · 예전 APK 가 등록한 서비스 워커 요청도 ServiceWorkerController 클라이언트로 라이브 index 응답(API 24+)
"""
import glob
import pathlib
import re
import sys

MANIFEST = pathlib.Path('android/app/src/main/AndroidManifest.xml')

USES_INTERNET = '    <uses-permission android:name="android.permission.INTERNET" />\n'
USES_LOCATION = (
    '    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />\n'
    '    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />\n'
)

NAVER_PKG_QUERY = '        <package android:name="com.nhn.android.nmap" />\n'

QUERIES = '''    <queries>
        <!-- v40: 네이버지도 앱 패키지 (Android 11+ 패키지 가시성) -->
        <package android:name="com.nhn.android.nmap" />
        <!-- 전화 버튼(tel:) -->
        <intent>
            <action android:name="android.intent.action.DIAL" />
            <data android:scheme="tel" />
        </intent>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="tel" />
        </intent>
        <!-- 네이버지도·구글지도·카카오 지도 링크(https:) -->
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="https" />
        </intent>
        <!-- 네이버지도 앱 바로가기(nmap:) -->
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="nmap" />
        </intent>
    </queries>
'''

MAIN_ACTIVITY_TEMPLATE = '''package {package};

import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.ServiceWorkerClient;
import android.webkit.ServiceWorkerController;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.widget.Toast;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class MainActivity extends BridgeActivity {{

    private static final int REQ_FIRST_LOCATION = 24001;
    private static final String PREFS_NAME = "donggu_waste_prefs";
    private static final String KEY_ASKED_LOCATION = "asked_location_once";
    /* v45: 메인 화면 두 번 뒤로가기 종료 — 마지막으로 뒤로가기를 누른 시각(ms). 2초 안에 다시 누르면 종료 */
    private long lastBackAt = 0;

    /* v95: 앱 안 자동 라이브 업데이트 — WebView origin 을 https://localhost 그대로 두고
       (localStorage w.* / t2.* / w.cfg.* / w.sync.* 보존) GitHub Pages 의 index.html 을 내려받아
       getFilesDir()/live_web/index.html 에 보관했다가, APK 내장 버전보다 새 버전일 때만 그 파일로 응답한다. */
    private static final String LIVE_URL_BASE = "https://monokuro9799.github.io/donggu-waste-app/";
    private static final String LIVE_DIR_NAME = "live_web";
    private static final String LIVE_INDEX_NAME = "index.html";
    private static final String LIVE_VERSION_NAME = "version.txt";
    private static final String LIVE_EVENT = "app-live-update-ready";
    private static final int LIVE_MIN_BYTES = 1000000;
    private static final int LIVE_MAX_BYTES = 8 * 1024 * 1024;
    private static final long LIVE_CHECK_MIN_MS = 5L * 60L * 1000L;
    private static final String PREFS_LIVE_LAST_CHECK = "live_last_check_at";
    private static final String PREFS_LIVE_BAD_VERSION = "live_bad_version";
    /* v95: index.html 의 부팅 완료 표시 — 라이브 index 가 8초 안에 이 표시를 못 남기면 번들로 되돌린다 */
    private static final String LIVE_BOOT_CHECK_JS = "(function(){{try{{return (window.__wasteBootAt ? '1' : '0');}}catch(e){{return '0';}} }})()";
    private final Object liveLock = new Object();
    private volatile String liveServedVersion = "";
    private volatile int liveServedNum = 0;
    private volatile boolean liveChecking = false;
    private volatile boolean liveBootCheckArmed = false;
    private String bundledVersion = "";
    private int bundledNum = 0;

    private boolean hasLocationPermission() {{
        boolean fine = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        boolean coarse = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        return fine || coarse;
    }}

    /* v95: "v95" → 95, "v100" → 100 (숫자만 뽑아 정수 비교 — 문자열 비교로 v100 이 v99 보다 작아지지 않게) */
    private static int versionNumOf(String v) {{
        if (v == null) return 0;
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < v.length(); i++) {{
            char c = v.charAt(i);
            if (c >= '0' && c <= '9') sb.append(c);
        }}
        if (sb.length() == 0 || sb.length() > 9) return 0;
        try {{
            return Integer.parseInt(sb.toString());
        }} catch (Exception e) {{
            return 0;
        }}
    }}

    private void loadBundledVersion() {{
        try {{
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            bundledVersion = (pi != null && pi.versionName != null) ? pi.versionName : "";
            bundledNum = versionNumOf(bundledVersion);
        }} catch (Exception e) {{
            bundledVersion = "";
            bundledNum = 0;
        }}
    }}

    private static String readSmallFile(File f) throws Exception {{
        FileInputStream in = new FileInputStream(f);
        try {{
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int r;
            while ((r = in.read(buf)) > 0 && bo.size() < 65536) {{
                bo.write(buf, 0, r);
            }}
            return new String(bo.toByteArray(), StandardCharsets.UTF_8);
        }} finally {{
            try {{ in.close(); }} catch (Exception e) {{}}
        }}
    }}

    private static String readStreamText(InputStream in) throws Exception {{
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int r;
        while ((r = in.read(buf)) > 0) {{
            bo.write(buf, 0, r);
            if (bo.size() > 262144) break;
        }}
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }}

    private static String parseVersionJson(String body) {{
        if (body == null) return "";
        try {{
            Matcher m = Pattern.compile("\\"version\\"\\\\s*:\\\\s*\\"(v[0-9]+)\\"").matcher(body);
            return m.find() ? m.group(1) : "";
        }} catch (Exception e) {{
            return "";
        }}
    }}

    private void cleanupLiveFiles(File dir) {{
        try {{
            File[] fs = dir.listFiles();
            if (fs == null) return;
            for (int i = 0; i < fs.length; i++) {{
                File f = fs[i];
                if (f == null) continue;
                String n = f.getName();
                /* 다운로드 중인 .tmp 는 건드리지 않는다 */
                if (n.equals(LIVE_INDEX_NAME) || n.equals(LIVE_VERSION_NAME)) {{
                    try {{ f.delete(); }} catch (Exception e) {{}}
                }}
            }}
        }} catch (Exception e) {{}}
    }}

    /* v95: live_web/version.txt 가 APK 내장 버전보다 새로울 때만 라이브를 활성화한다.
       내장 버전이 같거나 더 새로우면(새 APK 설치) 옛 라이브 파일을 정리해 새 APK 가 옛 화면으로 되돌아가지 않게 한다. */
    private void refreshLiveState() {{
        synchronized (liveLock) {{
            try {{
                File dir = new File(getFilesDir(), LIVE_DIR_NAME);
                File idx = new File(dir, LIVE_INDEX_NAME);
                File ver = new File(dir, LIVE_VERSION_NAME);
                String lv = "";
                if (ver.isFile()) {{
                    try {{ lv = readSmallFile(ver).trim(); }} catch (Exception e) {{ lv = ""; }}
                }}
                int ln = versionNumOf(lv);
                boolean ok = bundledNum > 0 && ln > bundledNum && idx.isFile() && idx.length() >= LIVE_MIN_BYTES;
                if (ok) {{
                    liveServedVersion = lv;
                    liveServedNum = ln;
                    return;
                }}
                liveServedVersion = "";
                liveServedNum = 0;
                if (dir.isDirectory()) cleanupLiveFiles(dir);
            }} catch (Exception e) {{
                liveServedVersion = "";
                liveServedNum = 0;
            }}
        }}
    }}

    private boolean isAppLocalUrl(Uri u) {{
        if (u == null) return false;
        try {{
            String p = u.getPath();
            if (p == null) return false;
            if (!(p.equals("/") || p.equals("/index.html"))) return false;
            Bridge b = getBridge();
            String local = (b != null) ? b.getLocalUrl() : null;
            Uri app = Uri.parse((local != null && local.length() > 0) ? local : "https://localhost");
            String s1 = (u.getScheme() != null) ? u.getScheme().toLowerCase(Locale.US) : "";
            String s2 = (app.getScheme() != null) ? app.getScheme().toLowerCase(Locale.US) : "https";
            String h1 = (u.getHost() != null) ? u.getHost() : "";
            String h2 = (app.getHost() != null) ? app.getHost() : "localhost";
            return s1.equals(s2) && h1.equalsIgnoreCase(h2);
        }} catch (Exception e) {{
            return false;
        }}
    }}

    /* v95: 라이브 index.html 을 text/html 응답으로 만든다. Capacitor 플러그인 주입(JSInjector)도 그대로 태운다. */
    private WebResourceResponse serveLiveIndex() {{
        try {{
            if (liveServedNum <= 0) return null;
            File idx = new File(new File(getFilesDir(), LIVE_DIR_NAME), LIVE_INDEX_NAME);
            if (!idx.isFile() || idx.length() < LIVE_MIN_BYTES) return null;
            InputStream fis = new FileInputStream(idx);
            InputStream in = fis;
            try {{
                Bridge b = getBridge();
                if (b != null && b.getLocalServer() != null) {{
                    in = b.getLocalServer().getJavaScriptInjectedStream(fis);
                }}
            }} catch (Exception e) {{
                try {{ fis.close(); }} catch (Exception e2) {{}}
                fis = new FileInputStream(idx);
                in = fis;
            }}
            if (in != fis) {{
                try {{ fis.close(); }} catch (Exception e) {{}}
            }}
            if (in == null) return null;
            HashMap<String, String> headers = new HashMap<String, String>();
            headers.put("Cache-Control", "no-store, no-cache, must-revalidate");
            headers.put("Pragma", "no-cache");
            return new WebResourceResponse("text/html", "utf-8", 200, "OK", headers, in);
        }} catch (Exception e) {{
            return null;
        }}
    }}

    private WebResourceResponse interceptLive(WebResourceRequest request) {{
        try {{
            if (request == null || liveServedNum <= 0) return null;
            if (!isAppLocalUrl(request.getUrl())) return null;
            return serveLiveIndex();
        }} catch (Exception e) {{
            return null;
        }}
    }}

    private void startLiveCheck() {{
        if (bundledNum <= 0) return;
        try {{
            SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
            long now = System.currentTimeMillis();
            long last = sp.getLong(PREFS_LIVE_LAST_CHECK, 0L);
            if (last > 0 && now >= last && (now - last) < LIVE_CHECK_MIN_MS) return;
            sp.edit().putLong(PREFS_LIVE_LAST_CHECK, now).apply();
        }} catch (Exception e) {{
            return;
        }}
        Thread t = new Thread(new Runnable() {{
            @Override
            public void run() {{
                if (liveChecking) return;
                liveChecking = true;
                try {{
                    checkLiveUpdate();
                }} catch (Exception e) {{
                    /* 오프라인·서버 오류는 조용히 넘어간다 */
                }} finally {{
                    liveChecking = false;
                }}
            }}
        }}, "donggu-live-update");
        t.setDaemon(true);
        t.start();
    }}

    private HttpURLConnection openLiveConnection(String url, int connectMs, int readMs) throws Exception {{
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(connectMs);
        c.setReadTimeout(readMs);
        c.setUseCaches(false);
        c.setRequestProperty("Cache-Control", "no-cache");
        c.setRequestProperty("Pragma", "no-cache");
        c.setRequestProperty("User-Agent", "DongguWasteApp/" + bundledVersion);
        return c;
    }}

    /* v95: version.json 확인 → 더 새 버전이면 index.html 을 tmp 로 받아 검증 후 원자적으로 교체 */
    private void checkLiveUpdate() {{
        String remoteVersion = "";
        HttpURLConnection conn = null;
        try {{
            conn = openLiveConnection(LIVE_URL_BASE + "version.json?t=" + System.currentTimeMillis(), 5000, 5000);
            if (conn.getResponseCode() != 200) return;
            InputStream in = conn.getInputStream();
            String body;
            try {{ body = readStreamText(in); }} finally {{ try {{ in.close(); }} catch (Exception e) {{}} }}
            remoteVersion = parseVersionJson(body);
        }} catch (Exception e) {{
            return;
        }} finally {{
            if (conn != null) {{ try {{ conn.disconnect(); }} catch (Exception e) {{}} }}
            conn = null;
        }}
        int remoteNum = versionNumOf(remoteVersion);
        if (remoteNum <= 0) return;
        int activeNum = (liveServedNum > bundledNum) ? liveServedNum : bundledNum;
        if (remoteNum <= activeNum) return;
        try {{
            SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
            if (remoteVersion.equals(sp.getString(PREFS_LIVE_BAD_VERSION, ""))) return; /* 부팅 실패로 되돌린 버전은 다시 받지 않는다 */
        }} catch (Exception e) {{}}

        File dir = new File(getFilesDir(), LIVE_DIR_NAME);
        if (!dir.exists() && !dir.mkdirs()) return;
        File tmp = new File(dir, "index.html.tmp");
        FileOutputStream out = null;
        try {{
            conn = openLiveConnection(LIVE_URL_BASE + "index.html?t=" + System.currentTimeMillis(), 8000, 30000);
            if (conn.getResponseCode() != 200) {{ try {{ tmp.delete(); }} catch (Exception e) {{}} return; }}
            InputStream in = conn.getInputStream();
            out = new FileOutputStream(tmp);
            byte[] buf = new byte[65536];
            long total = 0;
            int r;
            boolean over = false;
            while ((r = in.read(buf)) > 0) {{
                total += r;
                if (total > LIVE_MAX_BYTES) {{ over = true; break; }}
                out.write(buf, 0, r);
            }}
            try {{ out.close(); }} catch (Exception e) {{}}
            out = null;
            try {{ in.close(); }} catch (Exception e) {{}}
            if (over || total < LIVE_MIN_BYTES) {{ tmp.delete(); return; }}
            if (!validateLiveFile(tmp, remoteVersion)) {{ tmp.delete(); return; }}
        }} catch (Exception e) {{
            try {{ if (out != null) out.close(); }} catch (Exception e2) {{}}
            try {{ tmp.delete(); }} catch (Exception e2) {{}}
            return;
        }} finally {{
            if (conn != null) {{ try {{ conn.disconnect(); }} catch (Exception e) {{}} }}
        }}

        boolean published = false;
        synchronized (liveLock) {{
            try {{
                if (bundledNum <= 0 || remoteNum <= bundledNum) {{ try {{ tmp.delete(); }} catch (Exception e) {{}} return; }}
                if (liveServedNum >= remoteNum) {{ try {{ tmp.delete(); }} catch (Exception e) {{}} return; }}
                File idx = new File(dir, LIVE_INDEX_NAME);
                File ver = new File(dir, LIVE_VERSION_NAME);
                boolean renamed = tmp.renameTo(idx);
                if (!renamed) {{
                    try {{ idx.delete(); }} catch (Exception e) {{}}
                    renamed = tmp.renameTo(idx);
                }}
                if (!renamed) {{ try {{ tmp.delete(); }} catch (Exception e) {{}} return; }}
                File vtmp = new File(dir, "version.txt.tmp");
                try {{
                    FileOutputStream fo = new FileOutputStream(vtmp);
                    fo.write(remoteVersion.getBytes(StandardCharsets.UTF_8));
                    fo.close();
                    if (ver.exists()) {{ try {{ ver.delete(); }} catch (Exception e) {{}} }}
                    if (!vtmp.renameTo(ver)) {{
                        FileOutputStream fo2 = new FileOutputStream(ver);
                        fo2.write(remoteVersion.getBytes(StandardCharsets.UTF_8));
                        fo2.close();
                    }}
                }} catch (Exception e) {{
                    /* version.txt 를 못 썼으면 라이브를 활성화하지 않는다(다음 검사 때 다시 시도) */
                    try {{ idx.delete(); }} catch (Exception e2) {{}}
                    try {{ vtmp.delete(); }} catch (Exception e2) {{}}
                    return;
                }}
                liveServedVersion = remoteVersion;
                liveServedNum = remoteNum;
                liveBootCheckArmed = false;
                published = true;
            }} catch (Exception e) {{
                return;
            }}
        }}
        if (published) notifyLiveReady(remoteVersion);
    }}

    /* v95: 받은 파일 검증 — 크기 · meta app-version 일치 · </html> 종료 · 라이브 수신부 코드 포함 */
    private boolean validateLiveFile(File f, String version) {{
        try {{
            long len = f.length();
            if (len < LIVE_MIN_BYTES || len > LIVE_MAX_BYTES) return false;
            FileInputStream in = new FileInputStream(f);
            ByteArrayOutputStream bo = new ByteArrayOutputStream((int) len);
            try {{
                byte[] buf = new byte[65536];
                int r;
                while ((r = in.read(buf)) > 0) bo.write(buf, 0, r);
            }} finally {{
                try {{ in.close(); }} catch (Exception e) {{}}
            }}
            String s = new String(bo.toByteArray(), StandardCharsets.UTF_8);
            if (!s.contains("<meta name=\\"app-version\\" content=\\"" + version + "\\">")) return false;
            if (!s.contains("</html>")) return false;
            if (!s.trim().endsWith("</html>")) return false;
            if (!s.contains(LIVE_EVENT)) return false;
            return true;
        }} catch (Exception e) {{
            return false;
        }}
    }}

    private void notifyLiveReady(final String version) {{
        if (version == null || version.length() == 0) return;
        runOnUiThread(new Runnable() {{
            @Override
            public void run() {{
                try {{
                    Bridge b = getBridge();
                    WebView wv = (b != null) ? b.getWebView() : null;
                    if (wv == null) return;
                    String js = "(function(){{try{{window.dispatchEvent(new CustomEvent('" + LIVE_EVENT + "',{{detail:{{version:'" + version + "'}} }}));}}catch(e){{ }} }})();";
                    wv.evaluateJavascript(js, null);
                }} catch (Exception e) {{}}
            }}
        }});
    }}

    /* v95: 라이브 index 로 페이지가 뜬 뒤 8초 안에 window.__wasteBootAt 이 없으면(스크립트 오류 등) 번들로 되돌린다 */
    private void armLiveBootCheck(final WebView wv, final String version) {{
        if (wv == null || version == null || version.length() == 0) return;
        liveBootCheckArmed = true;
        try {{
            wv.postDelayed(new Runnable() {{
                @Override
                public void run() {{
                    try {{
                        if (!liveBootCheckArmed || liveServedNum <= 0) return;
                        if (!version.equals(liveServedVersion)) return;
                        wv.evaluateJavascript(LIVE_BOOT_CHECK_JS, new ValueCallback<String>() {{
                            @Override
                            public void onReceiveValue(String value) {{
                                try {{
                                    if (value == null) return; /* 페이지 이동 중 등 — 판단 보류 */
                                    if (value.indexOf('1') >= 0) return; /* 부팅 성공 */
                                    if (value.indexOf('0') >= 0) rollbackLive(version);
                                }} catch (Exception e) {{}}
                            }}
                        }});
                    }} catch (Exception e) {{}}
                }}
            }}, 8000);
        }} catch (Exception e) {{}}
    }}

    private void rollbackLive(String badVersion) {{
        final String bad = (badVersion != null) ? badVersion : "";
        synchronized (liveLock) {{
            try {{
                if (!bad.equals(liveServedVersion)) return;
                liveServedNum = 0;
                liveServedVersion = "";
                liveBootCheckArmed = false;
                File dir = new File(getFilesDir(), LIVE_DIR_NAME);
                cleanupLiveFiles(dir);
                try {{
                    getSharedPreferences(PREFS_NAME, MODE_PRIVATE).edit().putString(PREFS_LIVE_BAD_VERSION, bad).apply();
                }} catch (Exception e) {{}}
            }} catch (Exception e) {{}}
        }}
        runOnUiThread(new Runnable() {{
            @Override
            public void run() {{
                try {{
                    Bridge b = getBridge();
                    WebView wv = (b != null) ? b.getWebView() : null;
                    if (wv != null) {{
                        String local = b.getLocalUrl();
                        wv.loadUrl((local != null && local.length() > 0) ? local : "https://localhost");
                    }}
                }} catch (Exception e) {{}}
            }}
        }});
    }}

    @Override
    public void onCreate(Bundle savedInstanceState) {{
        /* v95: BridgeActivity.onCreate → Bridge → loadUrl 이 첫 페이지를 요청하기 전에 라이브 상태를 먼저 읽는다 */
        loadBundledVersion();
        refreshLiveState();
        super.onCreate(savedInstanceState);
        /* v49: 휴대폰 시스템 글자 크기 확대 차단 — WebView 텍스트 배율을 100% 로 고정한다.
           (앱 안의 큰 글씨 토글은 CSS html.large-text 가 따로 키우므로 영향 없음) */
        try {{
            final Bridge tb = getBridge();
            if (tb != null && tb.getWebView() != null) {{
                tb.getWebView().getSettings().setTextZoom(100);
            }}
        }} catch (Exception e) {{
            /* 글자 크기 고정 실패가 앱 실행을 막지 않게 한다 */
        }}
        /* v24: 첫 실행 시 위치 권한 허용 창 — 이미 허용돼 있으면 다시 묻지 않는다 */
        try {{
            SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
            if (!hasLocationPermission() && !sp.getBoolean(KEY_ASKED_LOCATION, false)) {{
                sp.edit().putBoolean(KEY_ASKED_LOCATION, true).apply();
                ActivityCompat.requestPermissions(this, new String[] {{
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION
                }}, REQ_FIRST_LOCATION);
            }}
        }} catch (Exception e) {{
            /* 권한 요청 실패가 앱 실행을 막지 않게 한다 */
        }}
        /* v40: 네이버지도 앱 바로 열기 — intent://(package=com.nhn.android.nmap) · nmap:// 링크를
           네이버지도 앱으로 연결하고, 앱이 없으면 S.browser_fallback_url 로 폴백한다.
           v95: 같은 WebViewClient 에서 라이브 업데이트 index.html 가로채기(shouldInterceptRequest)와
           페이지 로드 완료 처리(onPageFinished)도 함께 한다. */
        try {{
            final Bridge b = getBridge();
            if (b != null && b.getWebView() != null) {{
                b.setWebViewClient(new BridgeWebViewClient(b) {{
                    @Override
                    public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {{
                        Uri u = request.getUrl();
                        String sc = (u != null && u.getScheme() != null) ? u.getScheme().toLowerCase() : "";
                        if (sc.equals("intent") || sc.equals("nmap")) {{
                            if (openNaverUri(u, view)) return true;
                        }}
                        return super.shouldOverrideUrlLoading(view, request);
                    }}

                    @Override
                    public boolean shouldOverrideUrlLoading(WebView view, String url) {{
                        if (url == null) return false;
                        String low = url.toLowerCase();
                        if (low.startsWith("intent:") || low.startsWith("nmap:")) {{
                            if (openNaverUri(Uri.parse(url), view)) return true;
                        }}
                        return b.launchIntent(Uri.parse(url));
                    }}

                    /* v95: https://localhost · https://localhost/index.html 요청이면 라이브 index.html 로 응답
                       (origin 이 https://localhost 그대로라 localStorage 보존 · 오프라인도 문제 없음) */
                    @Override
                    public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {{
                        try {{
                            WebResourceResponse live = interceptLive(request);
                            if (live != null) return live;
                        }} catch (Exception e) {{}}
                        return super.shouldInterceptRequest(view, request);
                    }}

                    @Override
                    public void onPageFinished(WebView view, String url) {{
                        super.onPageFinished(view, url);
                        try {{
                            if (liveServedNum > 0) {{
                                String lv = liveServedVersion;
                                notifyLiveReady(lv);
                                if (isAppLocalUrl(Uri.parse(url != null ? url : ""))) armLiveBootCheck(view, lv);
                            }}
                        }} catch (Exception e) {{}}
                    }}
                }});
            }}
        }} catch (Exception e) {{
            /* WebViewClient 패치 실패가 앱 실행을 막지 않게 한다 */
        }}
        /* v95: 예전 APK 가 https://localhost 에 등록해 둔 서비스 워커의 요청도 라이브 index 로 응답(API 24+) */
        if (Build.VERSION.SDK_INT >= 24) {{
            try {{
                ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {{
                    @Override
                    public WebResourceResponse shouldInterceptRequest(WebResourceRequest request) {{
                        try {{
                            WebResourceResponse live = interceptLive(request);
                            if (live != null) return live;
                            Bridge bb = getBridge();
                            if (bb != null && bb.getLocalServer() != null) return bb.getLocalServer().shouldInterceptRequest(request);
                        }} catch (Exception e) {{}}
                        return null;
                    }}
                }});
            }} catch (Exception e) {{}}
        }}
        /* v95: 백그라운드에서 새 버전 확인 — 실행할 때마다 · 5분 스로틀 */
        startLiveCheck();
    }}

    @Override
    public void onResume() {{
        super.onResume();
        try {{
            refreshLiveState();
            startLiveCheck();
        }} catch (Exception e) {{}}
    }}

    /* v40: intent:// · nmap:// 링크를 네이버지도 앱으로 연다.
       앱이 없거나 연결에 실패하면 S.browser_fallback_url 의 https://map.naver.com/... 주소를
       기본 브라우저로 열고, 브라우저도 없으면 WebView 로 그 주소를 연다. */
    private boolean openNaverUri(Uri uri, WebView view) {{
        if (uri == null) return false;
        String s = uri.toString();
        String fb = "";
        int fi = s.indexOf("S.browser_fallback_url=");
        if (fi >= 0) {{
            fb = s.substring(fi + "S.browser_fallback_url=".length());
            int ei = fb.indexOf(';');
            if (ei >= 0) fb = fb.substring(0, ei);
            try {{ fb = Uri.decode(fb); }} catch (Exception ignored) {{}}
        }}
        try {{
            Intent intent;
            if (s.startsWith("intent:")) {{
                intent = Intent.parseUri(s, Intent.URI_INTENT_SCHEME);
            }} else {{
                intent = new Intent(Intent.ACTION_VIEW, uri);
            }}
            intent.addCategory(Intent.CATEGORY_BROWSABLE);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
            return true;
        }} catch (ActivityNotFoundException e) {{
            /* 네이버지도 앱이 설치돼 있지 않음 → 웹 URL 폴백 */
        }} catch (Exception e) {{
            /* 기타 파싱/실행 오류 → 웹 URL 폴백 */
        }}
        if (fb.startsWith("https://map.naver.com/")) {{
            try {{
                Intent web = new Intent(Intent.ACTION_VIEW, Uri.parse(fb));
                web.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(web);
                return true;
            }} catch (Exception e2) {{
                if (view != null) {{
                    try {{
                        view.loadUrl(fb);
                        return true;
                    }} catch (Exception ignored) {{}}
                }}
            }}
        }}
        return false;
    }}

    /* v44: 안드로이드 하드웨어·제스처 뒤로가기 — 전체화면 지도나 시트·모달이 열려 있으면 앱을 끄지 않고
       웹앱의 history 기록을 한 단계 되돌려 popstate 로 가장 위 오버레이부터 닫는다.
       웹앱(__wasteHandleBack)이 닫을 오버레이가 없다고 하면(0) WebView 기록이 남아 있을 때만 한 번 되돌리고
       아니면 v45: 메인 화면 두 번 뒤로가기 종료 — 2초 안에 한 번 더 누르면 앱을 닫고, 처음이면 안내 토스트를 띄운다. */
    @Override
    public void onBackPressed() {{
        try {{
            final Bridge b = getBridge();
            final WebView wv = (b != null) ? b.getWebView() : null;
            if (wv != null) {{
                wv.evaluateJavascript("(window.__wasteHandleBack ? (window.__wasteHandleBack() ? 1 : 0) : 0)", new ValueCallback<String>() {{
                    @Override
                    public void onReceiveValue(String value) {{
                        if (value != null && value.indexOf('1') >= 0) {{
                            lastBackAt = 0; /* 웹앱이 오버레이를 닫음(history.back → popstate) → 두 번 누르기 타이머 초기화 */
                            return;
                        }}
                        if (wv.canGoBack()) {{ lastBackAt = 0; wv.goBack(); return; }}
                        long now = System.currentTimeMillis();
                        if (lastBackAt > 0 && (now - lastBackAt) < 2000) {{
                            lastBackAt = 0;
                            performDefaultBack(); /* 2초 안에 두 번째 뒤로가기 → 앱 종료 */
                            return;
                        }}
                        lastBackAt = now;
                        Toast.makeText(MainActivity.this, "뒤로 버튼을 한 번 더 누르면 종료돼요", Toast.LENGTH_SHORT).show();
                    }}
                }});
                return;
            }}
        }} catch (Exception e) {{
            /* 웹앱이 응답하지 않아도 앱이 멈추지 않게 기본 뒤로가기로 넘어간다 */
        }}
        super.onBackPressed();
    }}

    private void performDefaultBack() {{
        super.onBackPressed();
    }}
}}
'''


def patch_manifest():
    if not MANIFEST.exists():
        print('AndroidManifest.xml not found: %s' % MANIFEST)
        return False
    s = MANIFEST.read_text(encoding='utf-8')
    changed = False
    idx = s.find('<application')
    if idx < 0:
        print('no <application> tag in manifest')
        return False
    idx = s.rfind('\n', 0, idx) + 1  # <application 줄의 시작 위치 (들여쓰기 앞)에 삽입

    if 'android.permission.INTERNET' not in s:
        s = s[:idx] + USES_INTERNET + s[idx:]
        changed = True
        idx = s.rfind('\n', 0, s.find('<application')) + 1

    if 'android.permission.ACCESS_FINE_LOCATION' not in s or 'android.permission.ACCESS_COARSE_LOCATION' not in s:
        add = ''
        if 'android.permission.ACCESS_FINE_LOCATION' not in s:
            add += '    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />\n'
        if 'android.permission.ACCESS_COARSE_LOCATION' not in s:
            add += '    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />\n'
        s = s[:idx] + add + s[idx:]
        changed = True
        idx = s.rfind('\n', 0, s.find('<application')) + 1

    if '<queries>' not in s:
        s = s[:idx] + QUERIES + s[idx:]
        changed = True
    elif 'com.nhn.android.nmap' not in s:
        # 이미 다른 <queries> 가 있으면 네이버지도 패키지만 추가한다 (v40)
        qi = s.find('<queries>') + len('<queries>')
        s = s[:qi] + '\n' + NAVER_PKG_QUERY + s[qi:]
        changed = True

    MANIFEST.write_text(s, encoding='utf-8')
    print(('patched ' if changed else 'already patched ') + str(MANIFEST))
    print(s)
    return True


def patch_main_activity():
    files = sorted(glob.glob('android/app/src/main/java/**/MainActivity.java', recursive=True))
    if not files:
        print('MainActivity.java not found under android/app/src/main/java')
        return False
    path = pathlib.Path(files[0])
    old = path.read_text(encoding='utf-8')
    if 'REQ_FIRST_LOCATION' in old and 'donggu_waste_prefs' in old and 'openNaverUri' in old and '__wasteHandleBack' in old and 'lastBackAt' in old and 'Toast.makeText' in old and 'setTextZoom(100)' in old and 'LIVE_URL_BASE' in old and 'app-live-update-ready' in old and 'ServiceWorkerController' in old and '__wasteBootAt' in old:
        print('already patched ' + str(path))
        return True
    m = re.search(r'^\s*package\s+([A-Za-z0-9_.]+)\s*;', old, re.M)
    pkg = m.group(1) if m else 'com.donggu.wastepickup'
    path.write_text(MAIN_ACTIVITY_TEMPLATE.format(package=pkg), encoding='utf-8')
    print('patched ' + str(path) + ' (package ' + pkg + ')')
    print(path.read_text(encoding='utf-8'))
    return True


def main():
    ok = patch_manifest()
    if not ok:
        return 1
    ok2 = patch_main_activity()
    return 0 if ok2 else 1


if __name__ == '__main__':
    sys.exit(main())
