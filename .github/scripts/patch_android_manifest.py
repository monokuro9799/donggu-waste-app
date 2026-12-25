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
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.widget.Toast;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;

public class MainActivity extends BridgeActivity {{

    private static final int REQ_FIRST_LOCATION = 24001;
    private static final String PREFS_NAME = "donggu_waste_prefs";
    private static final String KEY_ASKED_LOCATION = "asked_location_once";
    /* v45: 메인 화면 두 번 뒤로가기 종료 — 마지막으로 뒤로가기를 누른 시각(ms). 2초 안에 다시 누르면 종료 */
    private long lastBackAt = 0;

    private boolean hasLocationPermission() {{
        boolean fine = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        boolean coarse = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        return fine || coarse;
    }}

    @Override
    public void onCreate(Bundle savedInstanceState) {{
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
           네이버지도 앱으로 연결하고, 앱이 없으면 S.browser_fallback_url 로 폴백한다. */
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
                }});
            }}
        }} catch (Exception e) {{
            /* WebViewClient 패치 실패가 앱 실행을 막지 않게 한다 */
        }}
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
    if 'REQ_FIRST_LOCATION' in old and 'donggu_waste_prefs' in old and 'openNaverUri' in old and '__wasteHandleBack' in old and 'lastBackAt' in old and 'Toast.makeText' in old and 'setTextZoom(100)' in old:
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
