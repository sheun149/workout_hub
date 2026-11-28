#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C 스타일 3D 클레이 캐릭터 부위 분리.

기준 이미지에서 색으로 부위를 나누고, 다른 부위에 가려져 있던 자리는
가장 가까운 색으로 채워(extend) 팔·다리가 움직여도 몸이 비어 보이지 않게 한다.
"""
import numpy as np
import cv2
from PIL import Image

SRC = '/workspace/downloads/lymph-timer-web/samples/base/base-c-3d.png'
WORK = __import__('pathlib').Path('/workspace/work/rig')

J = {
    'waist':  (487.0, 796.0),
    'hipR':   (424.0, 930.0), 'hipL': (556.0, 930.0),
    'kneeR':  (404.0, 1152.0), 'kneeL': (568.0, 1152.0),
    'ankleR': (392.0, 1272.0), 'ankleL': (578.0, 1272.0),
    'toeR':   (348.0, 1388.0), 'toeL': (588.0, 1390.0),
    'shR':    (368.0, 612.0), 'shL': (592.0, 612.0),
    'elR':    (302.0, 788.0), 'elL': (640.0, 788.0),
    'wrR':    (282.0, 958.0), 'wrL': (664.0, 958.0),
}
CUT_EL, CUT_WR, CUT_KNEE = 788.0, 958.0, 1140.0


def hsv(a):
    rgb = a / 255.0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(-1); mn = rgb.min(-1); dd = mx - mn
    h = np.zeros_like(mx); m = dd > 1e-6
    idx = (mx == r) & m; h[idx] = ((g - b)[idx] / dd[idx]) % 6
    idx = (mx == g) & m; h[idx] = ((b - r)[idx] / dd[idx]) + 2
    idx = (mx == b) & m; h[idx] = ((r - g)[idx] / dd[idx]) + 4
    s = np.where(mx > 1e-6, dd / np.maximum(mx, 1e-6), 0)
    return h * 60, s, mx


def fill_holes(m):
    m8 = m.astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m8, 8)
    if n > 1:
        i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        m8 = (lab == i).astype(np.uint8)
    ff = m8.copy(); hh, ww = m8.shape
    mm = np.zeros((hh + 2, ww + 2), np.uint8)
    cv2.floodFill(ff, mm, (0, 0), 1)
    return (m8 | (1 - ff)).astype(bool)


def smooth(m, k=5):
    m8 = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    m8 = cv2.morphologyEx(m8, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m8.astype(bool)


def clean(m, min_area=260):
    m8 = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m8, 8)
    out = np.zeros_like(m8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= min_area:
            out[lab == i] = 1
    return out.astype(bool)


def poly(size, pts):
    m = np.zeros((size[1], size[0]), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return m > 0


def grow(m, px, mode='all'):
    if mode == 'h':
        k = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * px + 1, 1))
        return cv2.dilate(m.astype(np.uint8), k).astype(bool)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    if mode == 'close':
        return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, k).astype(bool)
    return cv2.dilate(m.astype(np.uint8), k).astype(bool)


def build_masks():
    im = Image.open(SRC).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    H, W = a.shape[:2]
    size = (W, H)
    h, s, v = hsv(a)

    warm = (h > 21) & (h < 45) & (s > 0.10) & (s < 0.75) & (v > 0.55)
    hair = (v < 0.60) & (h > 4) & (h < 75) & (s > 0.15)
    lav = (h > 230) & (h < 335) & (s > 0.06)
    mint = (h > 100) & (h < 195) & (s > 0.10)
    body = fill_holes(smooth(warm | lav | mint, 7))     # 머리카락 제외(그림자 오검출 방지)
    body = body & (v > 0.50)                            # 부위 사이 '어두운 틈' 제거

    yy = np.arange(H)[:, None]
    band = lambda lo, hi: (yy >= lo) & (yy < hi)
    P = {}

    head_poly = poly(size, [(300, 130), (720, 130), (735, 520), (700, 640),
                            (600, 660), (480, 640), (360, 640), (300, 480)])
    P['head'] = fill_holes((body | hair) & head_poly)

    torso_poly = poly(size, [(350, 540), (620, 540), (636, 700), (620, 792),
                             (500, 812), (390, 806), (352, 700)])
    P['torso'] = fill_holes((body & torso_poly) & ~P['head'])

    pelvis_poly = poly(size, [(352, 748), (634, 748), (650, 880), (638, 962),
                               (560, 980), (470, 980), (382, 966), (348, 880)])
    P['pelvis'] = fill_holes(body & pelvis_poly)

    armR_poly = poly(size, [(330, 545), (400, 570), (400, 660), (380, 770), (355, 870),
                            (330, 950), (300, 1010), (250, 1022), (238, 985), (252, 915),
                            (275, 830), (295, 750), (306, 675), (312, 600)])
    armL_poly = poly(size, [(560, 540), (645, 560), (672, 650), (692, 760), (712, 870),
                            (724, 950), (700, 1020), (645, 1030), (630, 990), (626, 915),
                            (610, 820), (596, 730), (580, 640), (565, 580)])
    for side, mp in (('R', armR_poly), ('L', armL_poly)):
        m = fill_holes(body & mp & warm)
        P[f'upperArm{side}'] = m & band(0, CUT_EL)
        P[f'foreArm{side}'] = m & band(CUT_EL, CUT_WR)
        P[f'hand{side}'] = m & band(CUT_WR, 9999)

    thighR_poly = poly(size, [(374, 926), (488, 926), (482, 1010), (472, 1110),
                              (464, 1175), (402, 1185), (384, 1110), (374, 1020)])
    thighL_poly = poly(size, [(488, 926), (614, 926), (626, 1020), (622, 1120),
                              (606, 1178), (536, 1188), (512, 1100), (496, 1010)])
    legR = fill_holes(body & warm & (thighR_poly | poly(size, [
        (380, 1120), (472, 1120), (468, 1200), (458, 1268), (420, 1294), (376, 1278),
        (366, 1200)])))
    legL = fill_holes(body & warm & (thighL_poly | poly(size, [
        (526, 1120), (620, 1120), (624, 1200), (620, 1268), (584, 1298), (538, 1292),
        (522, 1200)])))
    shoeR = fill_holes(warm & poly(size, [(240, 1230), (458, 1230), (476, 1330),
                                         (470, 1400), (296, 1406), (250, 1372)]))
    shoeL = fill_holes(warm & poly(size, [(470, 1230), (650, 1230), (656, 1332),
                                         (648, 1394), (494, 1400), (466, 1362)]))
    P['thighR'] = legR & band(0, CUT_KNEE + 10)
    P['thighL'] = legL & band(0, CUT_KNEE + 10)
    P['shinR'] = (legR & band(CUT_KNEE - 20, 9999)) & ~shoeR
    P['shinL'] = (legL & band(CUT_KNEE - 20, 9999)) & ~shoeL
    P['shoeR'] = shoeR
    P['shoeL'] = shoeL
    for k in list(P):
        P[k] = clean(P[k], 400 if k in ('handR', 'handL') else 900)
    return im, a, P, body


ORDER = ['thighR', 'thighL', 'shinR', 'shinL', 'shoeR', 'shoeL',
         'torso', 'head', 'pelvis', 'upperArmR', 'foreArmR', 'handR',
         'upperArmL', 'foreArmL', 'handL']
# 다른 부위에 가려져 있던 자리를 채울 두께(px)
# (px, 'h'=가로만 / 'all'=사방)
EXTEND = {'pelvis': (12, 'close'), 'torso': (9, 'close'),
          'thighR': (8, 'close'), 'thighL': (8, 'close'),
          'upperArmR': (5, 'close'), 'upperArmL': (5, 'close')}


def extend_fill(mask, a, px, mode='all'):
    """mask를 px만큼 키우고, 늘어난 픽셀은 가장 가까운 기존 픽셀 색으로 채운다."""
    if px <= 0:
        return mask
    src = mask.astype(np.uint8)
    grown = grow(mask, px, mode) & (src == 0)
    if grown.sum() == 0:
        return mask
    dist, labels = cv2.distanceTransformWithLabels(1 - src, cv2.DIST_L2, 5,
                                                   labelType=cv2.DIST_LABEL_PIXEL)
    vals = labels[src == 1]
    table = np.zeros(int(vals.max()) + 2, np.int64)
    table[vals] = np.flatnonzero((src == 1).ravel())
    ys, xs = np.nonzero(grown)
    ii = table[labels[ys, xs]]
    yy, xx = np.divmod(ii, a.shape[1])
    a[ys, xs] = a[yy, xx]
    return mask | grown
