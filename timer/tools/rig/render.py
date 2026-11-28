#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""컷아웃 리그 렌더러 v2 — 회전 + 스쿼시(원근 흉내) 지원."""
import math
import numpy as np
import cv2
from PIL import Image

import parts as PT

W, H = 1024, 1536
CW, OFF = 1200, 88   # 그리는 캔버스 폭(팔이 밖으로 나가도 잘리지 않게)


def about(deg=0.0, pivot=(0, 0), sx=1.0, sy=1.0):
    d = math.radians(deg)
    c, s = math.cos(d), math.sin(d)
    px, py = pivot
    A = np.array([[c * sx, -s * sy, 0.0], [s * sx, c * sy, 0.0], [0, 0, 1]])
    T1 = np.array([[1, 0, px], [0, 1, py], [0, 0, 1]], float)
    T0 = np.array([[1, 0, -px], [0, 1, -py], [0, 0, 1]], float)
    return T1 @ A @ T0


def trans(dx, dy):
    return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], float)


def apply(M, pt):
    v = M @ np.array([pt[0], pt[1], 1.0])
    return (v[0] / v[2], v[1] / v[2])


class Rig:
    def __init__(self):
        im, a, P, fig = PT.build_masks()
        self.a = a.astype(np.uint8)
        self.parts = {}
        for k, m in P.items():
            px, mode = PT.EXTEND.get(k, (0, 'all'))
            if px:
                rgb = self.a.copy()
                m2 = PT.extend_fill(m, rgb, px, mode)
                self.parts[k] = self._crop(m2, rgb)
            else:
                self.parts[k] = self._crop(m)
        # 배경 판 — 행마다 좌우 배경색을 선형 보간해 캐릭터를 지운다
        inner = cv2.dilate(fig.astype(np.uint8), np.ones((55, 55), np.uint8)).astype(bool)
        plate = self.a.astype(np.float32).copy()
        for y in range(H):
            row = ~inner[y]
            if row.sum() < 2:
                continue
            xs = np.flatnonzero(row)
            xL, xR = int(xs[0]), int(xs[-1])
            if xR - xL < 3:
                continue
            cL, cR = plate[y, xL], plate[y, xR]
            tt = (np.arange(xL, xR + 1, dtype=np.float32) - xL) / float(xR - xL)
            plate[y, xL:xR + 1] = cL[None] * (1 - tt)[:, None] + cR[None] * tt[:, None]
        blur = cv2.GaussianBlur(plate, (0, 0), 9)
        al = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 10)[..., None]
        plate = (blur * al + plate * (1 - al))
        self.plate = np.clip(plate, 0, 255).astype(np.uint8)
        sh = np.zeros(self.plate.shape[:2], np.float32)
        cv2.ellipse(sh, (474, 1392), (250, 34), 0, 0, 360, 1.0, -1)
        sh = cv2.GaussianBlur(sh, (0, 0), 16)[..., None]
        self.plate = (self.plate * (1 - 0.30 * sh)).astype(np.uint8)
        # 관절 보정용 색
        def med(mask):
            px = self.a[mask]
            return np.median(px, axis=0)
        self.col_skin = med(P['upperArmR'] | P['foreArmR'])
        self.col_mint = med(P['pelvis'])
        self.col_thigh = med(P['thighR'])
        self.cw = CW

    def _crop(self, m, rgb=None):
        ys, xs = np.where(m)
        y0, y1 = ys.min(), ys.max() + 1
        x0, x1 = xs.min(), xs.max() + 1
        msk = (m[y0:y1, x0:x1]).astype(np.uint8) * 255
        src = self.a if rgb is None else rgb
        return {'rgb': src[y0:y1, x0:x1], 'm': msk, 'ox': x0, 'oy': y0}

    def warp(self, part, M):
        p = self.parts[part]
        h, w = p['m'].shape
        Mc = M @ trans(p['ox'], p['oy'])
        corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float).T
        dst = Mc @ corners
        x0 = int(math.floor(dst[0].min())) - 1
        y0 = int(math.floor(dst[1].min())) - 1
        x1 = int(math.ceil(dst[0].max())) + 1
        y1 = int(math.ceil(dst[1].max())) + 1
        M2 = Mc.copy()
        M2[0, 2] -= x0
        M2[1, 2] -= y0
        bw, bh = x1 - x0, y1 - y0
        if bw <= 2 or bh <= 2:
            return None
        rgb = cv2.warpAffine(p['rgb'], M2[:2], (bw, bh), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpAffine(p['m'], M2[:2], (bw, bh), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return rgb, m, x0, y0

    def paste(self, canvas, piece):
        if piece is None:
            return
        rgb, m, x0, y0 = piece
        h, w = m.shape
        X0, Y0 = max(0, x0), max(0, y0)
        X1, Y1 = min(canvas.shape[1], x0 + w), min(canvas.shape[0], y0 + h)
        if X1 <= X0 or Y1 <= Y0:
            return
        sub = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        sm = m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        al = (sm.astype(np.float32) / 255.0)[..., None]
        dst = canvas[Y0:Y1, X0:X1]
        canvas[Y0:Y1, X0:X1] = (dst * (1 - al) + sub * al).astype(np.uint8)

    def cap(self, canvas, pos, r, color, shade=0.94):
        """관절 이음매를 덮는 부드러운 원판."""
        x0 = int(pos[0] - r - 2); y0 = int(pos[1] - r - 2)
        size = 2 * r + 5
        X0, Y0 = max(0, x0), max(0, y0)
        X1, Y1 = min(self.cw, x0 + size), min(H, y0 + size)
        if X1 <= X0 or Y1 <= Y0:
            return
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        d = np.hypot(xx - pos[0], yy - pos[1]) / r
        al = np.clip((1.02 - d) * 6.0, 0, 1)[..., None]
        # 구(球) 느낌의 아주 약한 명암
        grad = 1.0 - 0.10 * np.clip((xx - pos[0]) / r + (yy - pos[1]) / r, -1, 1)[..., None]
        col = (np.array(color, np.float32)[None, None, :] * grad)
        dst = canvas[Y0:Y1, X0:X1].astype(np.float32)
        canvas[Y0:Y1, X0:X1] = np.clip(dst * (1 - al) + col * al, 0, 255).astype(np.uint8)

    def shifted_plate(self, root):
        dx, dy = int(round(root[0] * 0.55)), int(round(root[1] * 0.25))
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        base = cv2.warpAffine(self.plate, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        out = np.zeros((H, CW, 3), np.uint8)
        out[:, OFF:OFF + W] = base
        out[:, :OFF] = base[:, :1]
        out[:, OFF + W:] = base[:, -1:]
        return out

    def draw(self, pose):
        root = pose.get('root', (0.0, 0.0))
        canvas = self.shifted_plate(root).copy()
        gsy, gsx = pose.get('gsy', 1.0), pose.get('gsx', 1.0)
        ground = pose.get('ground', (474.0, 1400.0))
        M0 = trans(OFF + root[0], root[1]) @ about(0.0, ground, gsx, gsy)
        tw = pose.get('torso', 0.0)
        tsy = pose.get('torso_sy', 1.0)
        tsx = pose.get('torso_sx', 1.0)
        Mt = M0 @ about(tw, PT.J['waist'], tsx, tsy)

        arms, legs = {}, {}
        for side in ('R', 'L'):
            sh = pose.get(f'sh{side}', 0.0)
            el = pose.get(f'el{side}', 0.0)
            wr = pose.get(f'wr{side}', 0.0)
            esy = pose.get(f'el{side}_sy', 1.0)
            asy = pose.get(f'sh{side}_sy', 1.0)
            M1 = Mt @ about(sh, PT.J[f'sh{side}'], 1, asy)
            M2 = M1 @ about(el, PT.J[f'el{side}'], 1, esy)
            M3 = M2 @ about(wr, PT.J[f'wr{side}'])
            arms[side] = (M1, M2, M3, apply(Mt, PT.J[f'sh{side}']),
                          apply(M1, PT.J[f'el{side}']), apply(M2, PT.J[f'wr{side}']))
        for side in ('R', 'L'):
            hip = pose.get(f'hip{side}', 0.0)
            knee = pose.get(f'knee{side}', 0.0)
            ank = pose.get(f'ank{side}', 0.0)
            thy = pose.get(f'thigh{side}_sy', 1.0)
            shy = pose.get(f'shin{side}_sy', 1.0)
            tdx = pose.get(f'thigh{side}_dx', 0.0)
            M1 = M0 @ about(hip, PT.J[f'hip{side}'], 1, thy) @ trans(tdx, 0)
            M2 = M1 @ about(knee, PT.J[f'knee{side}'], 1, shy)
            heel = pose.get(f'heel{side}', 0.0)
            M3 = M2 @ about(heel, PT.J[f'toe{side}'])
            legs[side] = (M1, M2, M3, apply(M0, PT.J[f'hip{side}']),
                          apply(M1, PT.J[f'knee{side}']), apply(M2, PT.J[f'ankle{side}']))

        # 다리
        for side in ('R', 'L'):
            M1, M2, M3, Hp, K, A = legs[side]
            self.paste(canvas, self.warp(f'thigh{side}', M1))
            if abs(pose.get(f'knee{side}', 0.0)) > 4 or pose.get(f'shin{side}_sy', 1) != 1:
                self.cap(canvas, K, 23, self.col_skin)
            self.paste(canvas, self.warp(f'shin{side}', M2))
            if abs(pose.get(f'ank{side}', 0.0)) > 4:
                self.cap(canvas, A, 18, self.col_skin)
            self.paste(canvas, self.warp(f'shoe{side}', M3))
        behind = []
        if pose.get('armsBehind'):
            behind = ['R', 'L']
        # 먼 팔
        for side in ('L',) + (('R',) if 'R' in behind else ()):
            M1, M2, M3, S, E, Wr = arms[side]
            if abs(pose.get(f'sh{side}', 0.0)) > 5:
                self.cap(canvas, S, 26, self.col_skin)
            self.paste(canvas, self.warp(f'upperArm{side}', M1))
            self.paste(canvas, self.warp(f'foreArm{side}', M2))
            self.paste(canvas, self.warp(f'hand{side}', M3))
        # 몸통
        if abs(tw) > 3 or tsy != 1.0:
            self.cap(canvas, apply(Mt, PT.J['waist']), 46, self.col_mint)
        self.paste(canvas, self.warp('torso', Mt))
        self.paste(canvas, self.warp('head', Mt))
        self.paste(canvas, self.warp('pelvis', M0))
        # 가까운 팔
        M1, M2, M3, S, E, Wr = arms['R']
        if abs(pose.get('shR', 0.0)) > 5:
            self.cap(canvas, S, 27, self.col_skin)
        self.paste(canvas, self.warp('upperArmR', M1))
        if abs(pose.get('elR', 0.0)) > 4:
            self.cap(canvas, E, 19, self.col_skin)
        self.paste(canvas, self.warp('foreArmR', M2))
        if abs(pose.get('wrR', 0.0)) > 3:
            self.cap(canvas, Wr, 16, self.col_skin)
        self.paste(canvas, self.warp('handR', M3))
        return canvas


if __name__ == '__main__':
    rig = Rig()
    Image.fromarray(rig.draw({})).save(PT.WORK / 'r-rest.png')
    print('ok')
