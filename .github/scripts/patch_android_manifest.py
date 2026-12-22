#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capacitor 가 만든 android/app/src/main/AndroidManifest.xml 에
   INTERNET 권한 + tel:/https: 인텐트 queries 를 추가한다 (이미 있으면 그대로 둠)."""
import pathlib
import sys

MANIFEST = pathlib.Path('android/app/src/main/AndroidManifest.xml')

USES_INTERNET = '    <uses-permission android:name="android.permission.INTERNET" />\n'

QUERIES = '''    <queries>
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
    </queries>
'''


def main():
    if not MANIFEST.exists():
        print('AndroidManifest.xml not found: %s' % MANIFEST)
        return 1
    s = MANIFEST.read_text(encoding='utf-8')
    changed = False

    if 'android.permission.INTERNET' not in s:
        idx = s.find('<application')
        if idx < 0:
            print('no <application> tag in manifest')
            return 1
        s = s[:idx] + USES_INTERNET + s[idx:]
        changed = True

    if '<queries>' not in s:
        idx = s.find('<application')
        s = s[:idx] + QUERIES + s[idx:]
        changed = True

    if changed:
        MANIFEST.write_text(s, encoding='utf-8')
        print('patched', MANIFEST)
    else:
        print('already patched', MANIFEST)
    print(s)
    return 0


if __name__ == '__main__':
    sys.exit(main())
