#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capacitor 가 만든 Android 런처 아이콘을 웹앱(PWA) 아이콘(icons/)과 똑같이 맞춘다.

 - icons/icon-512.png ('any' 정사각 아이콘, 풀블리드)
     → android/app/src/main/res/mipmap-*/ic_launcher.png  (48·72·96·144·192, 기존 크기 그대로 리사이즈)
 - icons/icon-512-maskable.png (안전 영역 80% 마스커블 아이콘)
     → android/app/src/main/res/mipmap-*/ic_launcher_foreground.png  (108dp 캔버스: 108·162·216·324·432)
       적응형 아이콘(API 26+)은 108dp 캔버스 중앙 72dp(2/3)만 마스크 안에 보인다.
       마스커블 아이콘을 72dp 에 꼭 맞춰 넣으면(로고는 66dp 안전 영역 안) 런처 마스크 안에서
       웹앱(PWA) maskable 아이콘과 같은 비율·같은 그림이 된다. 바깥 18dp 는 가장자리 색을
       이어 붙여(edge extension) 패럴랙스·줌 때도 이음매가 없다.
     → android/app/src/main/res/mipmap-*/ic_launcher_round.png  (기존 크기 그대로, 원형으로 잘라 채움)
 - res/values*/ic_launcher_background.xml 의 ic_launcher_background 색
     → 마스커블 아이콘 왼쪽 가장자리 중앙 픽셀(웹앱 아이콘 배경 그라데이션의 중간색, 예 #152845)

실패하면 이유를 찍고 0 이 아닌 코드로 끝낸다(빌드를 조용히 옛 아이콘으로 내보내지 않는다).
"""
import glob
import pathlib
import re
import sys

from PIL import Image

ICONS = pathlib.Path('icons')
RES = pathlib.Path('android/app/src/main/res')
SRC_ANY = ICONS / 'icon-512.png'
SRC_MASKABLE = ICONS / 'icon-512-maskable.png'
LANCZOS = getattr(Image, 'Resampling', Image).LANCZOS


def fit(im, size):
    """정사각형으로 LANCZOS 리사이즈 (RGBA)."""
    return im.resize((size, size), LANCZOS)


def edge_extend(im, size, inner):
    """inner×inner (RGBA) 이미지를 size×size 가운데에 두고, 바깥은 가장자리 픽셀을 늘려 채운다."""
    if inner == size:
        return im.copy()
    px = im.load()
    out = Image.new('RGBA', (size, size))
    op = out.load()
    off = (size - inner) // 2
    # 가운데
    out.paste(im, (off, off))
    # 위·아래 띠
    for y in range(size):
        if y < off:
            sy = 0
        elif y >= off + inner:
            sy = inner - 1
        else:
            continue
        for x in range(off, off + inner):
            op[x, y] = px[x - off, sy]
    # 왼쪽·오른쪽 띠 (위·아래 띠가 채운 모서리 포함)
    for y in range(size):
        if off <= y < off + inner:
            sy = y - off
        elif y < off:
            sy = 0
        else:
            sy = inner - 1
        left = px[0, sy]
        right = px[inner - 1, sy]
        for x in range(size):
            if x < off:
                op[x, y] = left
            elif x >= off + inner:
                op[x, y] = right
    return out


def circle_fill(im, size):
    """정사각 이미지를 원형으로 잘라 채운다(모서리 투명). 슈퍼샘플링으로 가장자리를 부드럽게."""
    base = fit(im, size).convert('RGBA')
    ss = 4
    mask = Image.new('L', (size * ss, size * ss), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(mask).ellipse((0, 0, size * ss - 1, size * ss - 1), fill=255)
    mask = mask.resize((size, size), LANCZOS)
    base.putalpha(mask)
    return base


def main():
    for p in (SRC_ANY, SRC_MASKABLE):
        if not p.is_file():
            sys.exit(f'missing source icon: {p}')
    if not RES.is_dir():
        sys.exit(f'res directory not found: {RES}')

    any512 = Image.open(SRC_ANY).convert('RGBA')
    maskable = Image.open(SRC_MASKABLE).convert('RGBA')

    # 배경색: 마스커블 아이콘 왼쪽 가장자리(배경) 중앙 픽셀 — 위(어두움)→아래(밝음) 그라데이션의 중간색
    r, g, b = maskable.convert('RGB').getpixel((0, maskable.height // 2))[:3]
    bg_hex = f'#{r:02X}{g:02X}{b:02X}'
    bg_rgb = (r, g, b)

    dirs = sorted(p for p in RES.glob('mipmap-*') if p.is_dir())
    if not dirs:
        sys.exit(f'no mipmap-* directories in {RES}')

    patched = []
    for d in dirs:
        for name in ('ic_launcher.png', 'ic_launcher_round.png', 'ic_launcher_foreground.png'):
            p = d / name
            if not p.is_file():
                continue
            w, h = Image.open(p).size
            if w != h:
                sys.exit(f'unexpected non-square icon: {p} ({w}x{h})')
            if name == 'ic_launcher.png':
                out = fit(any512, w)
            elif name == 'ic_launcher_round.png':
                out = circle_fill(maskable, w)
            else:  # ic_launcher_foreground.png — 108dp 캔버스, 중앙 72dp 가 마스크 뷰포트
                inner = round(w * 72 / 108)
                out = edge_extend(fit(maskable, inner), w, inner)
                # 배경색을 알파 255 로 같이 넣어 둔다 (전경이 완전히 불투명 → 드러날 틈 없음)
                out = out.convert('RGB')
            out.save(p, format='PNG', optimize=True)
            patched.append(f'{p} ({w}x{w})')

    if not patched:
        sys.exit(f'no launcher icon PNGs found under {RES}/mipmap-*')

    # ic_launcher_background 색 리소스 (적응형 아이콘 배경 레이어)
    bg_files = sorted(pathlib.Path(x) for x in glob.glob(str(RES / 'values*/ic_launcher_background.xml')))
    if not bg_files:
        bg_files = [RES / 'values' / 'ic_launcher_background.xml']
        bg_files[0].parent.mkdir(parents=True, exist_ok=True)
        bg_files[0].write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
            f'    <color name="ic_launcher_background">{bg_hex}</color>\n</resources>\n',
            encoding='utf-8',
        )
        bg_msg = f'created {bg_files[0]} = {bg_hex}'
    else:
        for f in bg_files:
            t = f.read_text(encoding='utf-8')
            nt, n = re.subn(
                r'(<color\s+name="ic_launcher_background"\s*>\s*)#[0-9A-Fa-f]{3,8}(\s*</color>)',
                rf'\g<1>{bg_hex}\g<2>',
                t,
            )
            if n != 1:
                sys.exit(f'failed to patch ic_launcher_background color in {f} (matches={n})')
            f.write_text(nt, encoding='utf-8')
        bg_msg = f'patched {", ".join(str(f) for f in bg_files)} = {bg_hex}'

    print(f'patched Android launcher icons from {SRC_ANY.name} / {SRC_MASKABLE.name} (bg {bg_hex} {bg_rgb}):')
    for x in patched:
        print('  ' + x)
    print('  ' + bg_msg)


if __name__ == '__main__':
    main()
