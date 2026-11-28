#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""7동작 애니메이션 프레임 생성 + WebP/GIF 인코딩."""
import math
import pathlib
import sys
import numpy as np
from PIL import Image

import render as RD

OUT = pathlib.Path('/workspace/work/rig/frames'); OUT.mkdir(parents=True, exist_ok=True)
CROP = (95, 60, 1055, 1500)         # 960x1440 (0.667)
SIZE = (360, 540)


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_io(t):
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def tri(p):
    """0→1→0 삼각파(부드럽게)"""
    return math.sin(p * math.tau) * 0.5 + 0.5 if False else 0.5 - 0.5 * math.cos(p * math.tau)


# ------------------------------------------------------------------ 1. Lymphatic Hop
def hop(p):
    # 0.48초 주기 바운스 : 뒤꿈치 들림 + 몸 3cm 상승 + 손 털기
    b = 0.5 - 0.5 * math.cos(p * math.tau)          # 0(아래)~1(위)
    fl = math.sin(p * math.tau * 3.0)               # 손목 털기(빠르게)
    fl2 = math.sin(p * math.tau * 3.0 + 1.3)
    return {
        'root': (0.0, -22.0 * b),
        'heelR': 9.0 * b, 'heelL': 9.0 * b,
        'shinR_sy': 1.0 - 0.030 * b, 'shinL_sy': 1.0 - 0.030 * b,
        'shR': 11 + 6 * b + 7 * fl, 'shL': -11 - 6 * b - 7 * fl2,
        'elR': -10 - 5 * b + 4 * fl, 'elL': 10 + 5 * b + 4 * fl2,
        'wrR': 30 * fl, 'wrL': -30 * fl2,
        'torso': 0.8 * fl, 'torso_sy': 1.0 + 0.008 * b,
    }


# ------------------------------------------- 2. Side to Side Push
def push(p):
    # 5초 한 주기: 오른쪽 → 왼쪽 → 오른쪽
    s = math.sin(p * math.tau)
    return {
        'root': (40.0 * s, 0.0),
        'gsy': 1.0 - 0.02 * abs(s), 'gsx': 1.0 + 0.015 * abs(s),
        'torso': 5.0 * s, 'torso_sx': 1.0 - 0.02 * abs(s),
        'shR': -24 - 10 * s, 'shL': 24 - 10 * s,
        'elR': -38 - 8 * s, 'elL': 38 - 8 * s,
        'wrR': -8, 'wrL': 8,
        'heelR': 7 * max(0.0, -s), 'heelL': 7 * max(0.0, s),
    }


# ------------------------------------------- 3. Arm Swing
def armswing(p):
    # 한 팔씩 번갈아 머리 위로 : 2.4초 주기
    a = math.sin(p * math.tau)                 # +1 오른팔 위
    upR = 0.5 + 0.5 * a
    upL = 0.5 - 0.5 * a
    return {
        'root': (6.0 * a, -8.0 * abs(a)),
        'torso': -6.0 * a, 'torso_sy': 1.0 - 0.01 * abs(a),
        'shR': 10 + 140 * upR, 'elR': -8 - 14 * upR - 50 * math.sin(math.pi * upR),
        'shL': -10 - 140 * upL, 'elL': 8 + 14 * upL + 50 * math.sin(math.pi * upL),
        'wrR': 8 * a, 'wrL': 8 * a,
        'heelR': 5 * max(0.0, -a), 'heelL': 5 * max(0.0, a),
    }


# ------------------------------------------- 4. High Twist
def twist(p):
    t = math.sin(p * math.tau)
    return {
        'root': (8.0 * t, 0.0),
        'torso': 20.0 * t, 'torso_sx': 1.0 - 0.05 * abs(t),
        'shR': -22 - 24 * t, 'elR': -60, 'shL': 22 - 24 * t, 'elL': 60,
        'wrR': -14 * t, 'wrL': -14 * t,
        'heelR': 6 * max(0, t), 'heelL': -6 * max(0, -t),
        'hipR': 3 * t, 'hipL': 3 * t,
    }


# ------------------------------------------- 5. Golf Swing
def golf(p):
    # 두 손을 모아 크게 대각선으로 : 오른쪽 아래 → 왼쪽 위 → 되돌아오기
    u = 0.5 - 0.5 * math.cos(p * math.tau)      # 0~1
    sw = -1 + 2 * u                             # -1~1
    return {
        'root': (18.0 * sw, -12.0 * u),
        'gsy': 1.0 - 0.02 * abs(sw),
        'torso': 16.0 * sw, 'torso_sx': 1.0 - 0.05 * abs(sw),
        'shR': 12 + 140 * u, 'elR': -30 - 22 * (1 - u) - 55 * math.sin(math.pi * u),
        'shL': -14 - 46 * u, 'elL': 30 + 22 * (1 - u) + 40 * math.sin(math.pi * u),
        'wrR': 12 * sw, 'wrL': 12 * sw,
        'heelR': -8 * max(0.0, -sw), 'heelL': 8 * max(0.0, sw),
        'hipR': -4 * sw, 'hipL': -4 * sw,
    }


# ------------------------------------------- 6. Good Morning Squat
def goodmorning(p):
    # 앞반: 스쿼트, 뒤반: 상체 숙이기(굿모닝)
    q = p % 1.0
    if q < 0.5:
        amp = math.sin(q / 0.5 * math.pi)
        return {
            'gsy': 1 - 0.145 * amp, 'gsx': 1 + 0.075 * amp,
            'torso': 3.0 * amp, 'torso_sy': 1 - 0.05 * amp,
            'shR': -26 * amp, 'shL': 26 * amp, 'elR': -30 * amp, 'elL': 30 * amp,
            'heelR': 5 * amp, 'heelL': 5 * amp,
        }
    amp = math.sin((q - 0.5) / 0.5 * math.pi)
    return {
        'gsy': 1 - 0.05 * amp, 'gsx': 1 + 0.02 * amp,
        'torso': 9.0 * amp, 'torso_sy': 1 - 0.30 * amp, 'torso_sx': 1 + 0.12 * amp,
        'hipR': 7 * amp, 'hipL': -3 * amp,
        'shR': -34 * amp, 'shL': 34 * amp, 'elR': -16 * amp, 'elL': 16 * amp,
    }


# ------------------------------------------- 7. Body Wave
def bodywave(p):
    # 골반 → 허리 → 가슴 → 팔 : 아래로 감았다가 위로 말아 올리기
    w = p % 1.0
    fold = 0.5 - 0.5 * math.cos(w * math.tau)       # 0(선) ~ 1(접힘)
    arm_up = 0.5 - 0.5 * math.cos((w + 0.16) * math.tau)
    sway = math.sin(w * math.tau)
    return {
        'gsy': 1 - 0.10 * fold, 'gsx': 1 + 0.05 * fold,
        'torso': 5.0 * sway, 'torso_sy': 1 - 0.30 * fold, 'torso_sx': 1 + 0.12 * fold,
        'shR': -12 * fold + 160 * arm_up, 'shL': 12 * fold - 160 * arm_up,
        'elR': -14 * fold - 18 * arm_up - 50 * math.sin(math.pi * arm_up),
        'elL': 14 * fold + 18 * arm_up + 50 * math.sin(math.pi * arm_up),
        'wrR': 10 * sway, 'wrL': 10 * sway,
        'heelR': 4 * fold, 'heelL': 4 * fold,
    }


MOVES = [
    ('step-01', hop, 12, 40),          # 0.48s
    ('step-02', push, 25, 200),        # 5.0s
    ('step-03', armswing, 24, 100),    # 2.4s
    ('step-04', twist, 24, 100),       # 2.4s
    ('step-05', golf, 32, 150),        # 4.8s
    ('step-06', goodmorning, 32, 150),
    ('step-07', bodywave, 32, 100),
]


def render_move(rig, name, fn, n, dur, save_png=False):
    ims = []
    for i in range(n):
        pose = fn(i / n)
        img = rig.draw(pose)
        im = Image.fromarray(img).crop(CROP).resize(SIZE, Image.LANCZOS)
        ims.append(im)
        if save_png:
            im.save(OUT / f'{name}-{i:02d}.png')
    return ims


def save_webp(ims, path, dur, quality=82):
    ims[0].save(path, save_all=True, append_images=ims[1:],
                duration=[dur] * len(ims), loop=0, quality=quality, method=6)


if __name__ == '__main__':
    only = sys.argv[1] if len(sys.argv) > 1 else None
    rig = RD.Rig()
    for name, fn, n, dur in MOVES:
        if only and only not in name:
            continue
        ims = render_move(rig, name, fn, n, dur, save_png=True)
        save_webp(ims, OUT / f'{name}.webp', dur)
        print('built', name, len(ims), 'frames')
