#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capacitor 가 만든 android/app/build.gradle 을 패치한다.
 - versionCode = 100 + GITHUB_RUN_NUMBER (매 실행마다 단조 증가), versionName = version.json 의 version (예: v25)
 - debug buildType 을 고정 서명키(donggu-fixed.p12)로 서명하도록 signingConfigs.fixed 를 추가
   (키스토어 비밀번호는 build.gradle 에 쓰지 않고 환경 변수로만 전달: ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD)
"""
import json
import os
import pathlib
import re
import sys

GRADLE = pathlib.Path('android/app/build.gradle')
VERSION_JSON = pathlib.Path('version.json')


def main():
    version = json.loads(VERSION_JSON.read_text(encoding='utf-8'))['version']
    run_number = os.environ.get('GITHUB_RUN_NUMBER', '')
    if not run_number.isdigit():
        sys.exit('GITHUB_RUN_NUMBER is missing or not a number')
    version_code = 100 + int(run_number)

    g = GRADLE.read_text(encoding='utf-8')

    g, n1 = re.subn(r'versionCode\s+\d+', f'versionCode {version_code}', g, count=1)
    g, n2 = re.subn(r'versionName\s+"[^"]*"', f'versionName "{version}"', g, count=1)
    if n1 != 1 or n2 != 1:
        sys.exit(f'versionCode/versionName patch failed (versionCode={n1}, versionName={n2})')

    if 'donggu-fixed.p12' in g:
        sys.exit('build.gradle is already patched')
    if re.search(r'^\s*signingConfigs\s*\{', g, re.M):
        sys.exit('unexpected signingConfigs block already present')

    signing = '''    signingConfigs {
        fixed {
            storeFile file("donggu-fixed.p12")
            storeType "PKCS12"
            storePassword System.getenv("ANDROID_KEYSTORE_PASSWORD")
            keyAlias System.getenv("ANDROID_KEY_ALIAS")
            keyPassword System.getenv("ANDROID_KEY_PASSWORD")
        }
    }
'''
    m = re.search(r'^([ \t]*)buildTypes\s*\{', g, re.M)
    if not m:
        sys.exit('buildTypes block not found')
    g = g[:m.start()] + signing + g[m.start():]

    m = re.search(r'buildTypes\s*\{', g)
    if not m:
        sys.exit('buildTypes block not found after insert')
    brace = g.index('{', m.start())
    following = g[brace + 1:brace + 400]
    if re.search(r'\bdebug\s*\{', following):
        sys.exit('unexpected debug buildType already present')
    g = g[:brace + 1] + '\n        debug {\n            signingConfig signingConfigs.fixed\n        }' + g[brace + 1:]

    GRADLE.write_text(g, encoding='utf-8')
    print(f'patched android/app/build.gradle: versionCode={version_code}, versionName={version}')


if __name__ == '__main__':
    main()
