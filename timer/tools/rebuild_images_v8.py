#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아침 순환운동 타이머 v8 — 그림 잘림 방지용 안전 여백 재구성

v7 그림 720×1192는 동작(머리·손끝·발끝·화살표)이 테두리에 바짝 붙어 있어
(최소 18px = 2.5%) 카드가 조금만 확대·크롭되어도 잘린 것처럼 보였다.
이 스크립트는

  1. 그림을 0.92배로 줄여,
  2. 내용 경계(머리·손끝·발끝·화살표)를 가로 가운데 · 발밑 기준선에 맞춰 놓고,
  3. 남는 테두리는 그림의 크림 배경(부드러운 원형 광)을 반지름 방향 밝기 곡선으로
     추정해 같은 곡선으로 이어 그린 뒤 (이음매 없이),
  4. 720×1192 PNG·WebP로 다시 저장한다.

  python3 tools/rebuild_images_v8.py            # → timer/images/
  python3 tools/rebuild_images_v8.py --out /tmp/x
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image, ImageFilter

W, H = 720, 1192
SCALE = 0.92          # 내용 축소 배율
BASELINE = 1096       # 발밑(그림자 바닥) 기준선 y
THRESH = 18           # 배경색과의 차이 합(RGB) 임계값
MIN_MARGIN_X = 56     # 재구성 후 최소 좌우 여백
MIN_MARGIN_Y = 64     # 재구성 후 최소 상하 여백


def dilate(mask, k):
    """불리언 마스크를 k×k 사각형으로 팽창 (PIL MaxFilter, scipy 없이)"""
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    return np.array(im.filter(ImageFilter.MaxFilter(k))) > 127


def gauss1d(v, sigma):
    rad = max(1, int(round(sigma * 2.5)))
    x = np.arange(-rad, rad + 1)
    k = np.exp(-(x ** 2) / (2 * sigma ** 2))
    k /= k.sum()
    out = np.empty_like(v)
    for ch in range(v.shape[1]):
        out[:, ch] = np.convolve(np.pad(v[:, ch], rad, mode='edge'), k, mode='valid')
    return out


def content_bbox(arr):
    bg = arr[0, 0].astype(int)
    diff = np.abs(arr.astype(int) - bg).sum(axis=2)
    ys, xs = np.where(diff > THRESH)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def bg_profile(arr):
    """배경(크림 + 원형 광)의 반지름 방향 밝기 곡선을 추정한다."""
    h, w, _ = arr.shape
    edge = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]]).astype(float)
    base = np.median(edge, axis=0)

    diff = np.abs(arr.astype(int) - arr[0, 0].astype(int)).sum(axis=2)
    content = dilate(diff > THRESH, 25)
    valid = ~content

    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    dev = np.clip(np.abs(arr - base).sum(axis=2), 0, 40) * valid
    if dev.sum() > 0:
        cx = (dev * xx).sum() / dev.sum()
        cy = (dev * yy).sum() / dev.sum()
    else:
        cx, cy = w / 2, h / 2

    r = np.hypot(xx - cx, yy - cy)
    nb = 96
    rmax = float(np.hypot(max(cx, w - cx), max(cy, h - cy)))
    bi = np.clip((r / rmax * nb).astype(int), 0, nb - 1)

    prof = np.zeros((nb, 3))
    for b in range(nb):
        m = (bi == b) & valid
        for ch in range(3):
            prof[b, ch] = np.median(arr[..., ch][m]) if m.sum() >= 12 else np.nan
    # 빈 구간은 이웃값으로 채우고 살짝 평탄화
    for ch in range(3):
        v = prof[:, ch]
        idx = np.arange(nb)
        good = ~np.isnan(v)
        v[~good] = np.interp(idx[~good], idx[good], v[good])
    prof = gauss1d(prof, 1.6)
    centers = (np.arange(nb) + 0.5) / nb * rmax
    return prof, centers, (cx, cy), rmax, base


def make_background(prof, centers, center, rmax, base, ox, oy):
    """캔버스 좌표에서 (x-ox)/SCALE 로 원본 좌표를 되짚어 같은 광 곡선을 그린다."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ux = (xx - ox) / SCALE
    uy = (yy - oy) / SCALE
    r = np.hypot(ux - center[0], uy - center[1])
    out = np.empty((H, W, 3), float)
    for ch in range(3):
        out[..., ch] = np.interp(r, centers, prof[:, ch], left=prof[0, ch], right=prof[-1, ch])
    # 곡선 밖(먼 모서리)은 기준 배경색으로
    far = r > rmax
    out[far] = base
    return out


def rebuild(path, out_dir):
    im = Image.open(path).convert('RGB')
    if im.size != (W, H):
        raise SystemExit(f'{path.name}: 크기가 {im.size}, 720×1192 아님')
    arr = np.array(im)
    x0, y0, x1, y1 = content_bbox(arr)
    prof, centers, center, rmax, base = bg_profile(arr)

    nw, nh = round(W * SCALE), round(H * SCALE)
    small = np.array(im.resize((nw, nh), Image.LANCZOS), dtype=float)

    cx = (x0 + x1) / 2 * SCALE
    ox = int(round(W / 2 - cx))
    oy = int(round(BASELINE - y1 * SCALE))

    bg = make_background(prof, centers, center, rmax, base, ox, oy)

    # 축소 그림을 얹고, 그림 테두리 28px은 부드럽게 섞어 이음매를 지운다
    alpha = np.zeros((H, W))
    ax0, ay0 = max(0, ox), max(0, oy)
    ax1, ay1 = min(W, ox + nw), min(H, oy + nh)
    alpha[ay0:ay1, ax0:ax1] = 1.0
    feather = 28
    ramp = np.clip(
        np.minimum(np.minimum(np.arange(W)[None, :] - ax0, ax1 - 1 - np.arange(W)[None, :]),
                   np.minimum(np.arange(H)[:, None] - ay0, ay1 - 1 - np.arange(H)[:, None]))
        / feather, 0, 1)
    alpha = alpha * np.clip(ramp, 0, 1)

    canvas = bg.copy()
    sy0, sx0 = max(0, -oy), max(0, -ox)
    block = small[sy0:sy0 + (ay1 - ay0), sx0:sx0 + (ax1 - ax0)]
    a3 = alpha[ay0:ay1, ax0:ax1][..., None]
    canvas[ay0:ay1, ax0:ax1] = block * a3 + bg[ay0:ay1, ax0:ax1] * (1 - a3)

    canvas = np.clip(np.round(canvas), 0, 255).astype(np.uint8)
    out = Image.fromarray(canvas)
    out.save(out_dir / path.name, optimize=True)
    out.save(out_dir / (path.stem + '.webp'), quality=84, method=6)

    bx0, by0, bx1, by1 = content_bbox(canvas)
    margins = (bx0, by0, W - 1 - bx1, H - 1 - by1)
    ok = margins[0] >= MIN_MARGIN_X and margins[2] >= MIN_MARGIN_X \
        and margins[1] >= MIN_MARGIN_Y and margins[3] >= MIN_MARGIN_Y
    # 이음매 점검: 동작에서 40px 이상 떨어진 배경의 이웃 픽셀 최대 차이
    ca = canvas.astype(int)
    d = np.abs(ca - ca[0, 0]).sum(axis=2)
    far = ~dilate(d > THRESH, 81)
    dx = np.abs(np.diff(ca, axis=1)).sum(axis=2)
    m = far[:, :-1] & far[:, 1:]
    step = int(dx[m].max()) if m.any() else 0
    print(f'{path.name}: 여백 L{margins[0]} T{margins[1]} R{margins[2]} B{margins[3]} '
          f'(내용 {bx1-bx0+1}×{by1-by0+1}) 배경이음매 최대 {step} {"OK" if ok and step <= 14 else "FAIL"}')
    return ok and step <= 14


def main():
    ap = argparse.ArgumentParser()
    here = pathlib.Path(__file__).resolve().parent
    ws = here.parents[3]  # <workspace>/repos/workout_hub/timer/tools
    ap.add_argument('--src', default=str(ws / 'downloads/lymph-timer-v8/src-v7'),
                    help='v7 원본 폴더 (기본: downloads/lymph-timer-v8/src-v7)')
    ap.add_argument('--out', default=None, help='출력 폴더 (기본: 이 스크립트의 ../images)')
    a = ap.parse_args()

    src = pathlib.Path(a.src).resolve()
    out = pathlib.Path(a.out).resolve() if a.out else here.parent / 'images'
    out.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in src.glob('*.png') if not p.name.startswith('raw-'))
    if len(files) != 7:
        raise SystemExit(f'{src} 에 PNG가 {len(files)}장 (7장이어야 함)')
    allok = all([rebuild(p, out) for p in files])
    print('전체:', 'OK' if allok else 'FAIL')
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main())
