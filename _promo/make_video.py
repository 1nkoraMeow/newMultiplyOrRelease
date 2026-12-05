"""Multiply or Release? - open-source promo (1920x1080 @ 60 fps, 60 s).

Everything is generated from code: footage comes from the project's own
Recordings/*.mp4 captures, all typography / cards / overlays are drawn with PIL.

usage:
    python make_video.py --stills 1.2,6.5,12,22,30,38,44,49,53,58
    python make_video.py --render out_silent.mp4
"""
import argparse
import colorsys
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 60
DUR = 60.0
NF = int(DUR * FPS)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FFMPEG = r'C:\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
ASSETS = os.path.join(ROOT, 'Assets')

# ------------------------------------------------------------------ palette
BG      = (9, 11, 16)
BG2     = (14, 17, 24)
INK     = (246, 248, 251)
DIM     = (154, 163, 176)
DIM2    = (104, 113, 126)
GREEN   = (61, 224, 106)
BLUE    = (78, 168, 255)
MAGENTA = (214, 78, 255)
ORANGE  = (255, 146, 62)
YELLOW  = (255, 214, 74)
LINE    = (38, 45, 58)

# ------------------------------------------------------------------ fonts
def fnt(name, size, index=0):
    return ImageFont.truetype(os.path.join(ASSETS, 'Resources', 'Fonts', name), size, index=index)


def sysfont(name, size, index=0):
    return ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', name), size, index=index)


F = {
    'disp120': fnt('Rajdhani-Medium.ttf', 120),
    'disp150': fnt('Rajdhani-Medium.ttf', 150),
    'disp160': fnt('Rajdhani-Medium.ttf', 160),
    'disp200': fnt('Rajdhani-Medium.ttf', 200),
    'disp96': fnt('Rajdhani-Medium.ttf', 96),
    'disp64': fnt('Rajdhani-Medium.ttf', 64),
    'disp76': fnt('Rajdhani-Medium.ttf', 76),
    'disp48': fnt('Rajdhani-Medium.ttf', 48),
    'disp34': fnt('Rajdhani-Medium.ttf', 34),
    'disp28': fnt('Rajdhani-Medium.ttf', 28),
    'disp24': fnt('Rajdhani-Medium.ttf', 24),
    'disp20': fnt('Rajdhani-Medium.ttf', 20),
    'cn96': sysfont('msyhbd.ttc', 96),
    'cn76': sysfont('msyhbd.ttc', 76),
    'cn64': sysfont('msyhbd.ttc', 64),
    'cn52': sysfont('msyhbd.ttc', 52),
    'cn44': sysfont('msyhbd.ttc', 44),
    'cn36': sysfont('msyhbd.ttc', 36),
    'cn30': sysfont('msyhbd.ttc', 30),
    'cn26': sysfont('msyh.ttc', 26),
    'cn24': sysfont('msyh.ttc', 24),
    'cn22': sysfont('msyh.ttc', 22),
    'mono36': sysfont('consolab.ttf', 36),
    'mono30': sysfont('consolab.ttf', 30),
    'mono26': sysfont('consola.ttf', 26),
    'mono22': sysfont('consola.ttf', 22),
    'mono20': sysfont('consola.ttf', 20),
    'mono40': sysfont('consolab.ttf', 40),
}

# ------------------------------------------------------------------ easing
def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def lin(a, b, x):
    return a + (b - a) * x


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def ease_out_expo(x):
    x = clamp01(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_in_out(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x, s=1.9):
    x = clamp01(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def seg(t, a, b):
    """normalised progress of t through [a,b]"""
    if b <= a:
        return 1.0
    return clamp01((t - a) / (b - a))


def appear(t, a, d=0.45):
    return ease_out(seg(t, a, a + d))


def A(color, a):
    a = int(max(0, min(255, a)))
    return (color[0], color[1], color[2], a)


def mixc(c1, c2, k):
    k = clamp01(k)
    return tuple(int(round(lin(c1[i], c2[i], k))) for i in range(3))


# ------------------------------------------------------------------ text
def text_w(s, font, tracking=0.0):
    if not s:
        return 0.0
    return sum(font.getlength(c) for c in s) + tracking * (len(s) - 1)


def draw_text(layer, xy, s, font, fill, tracking=0.0, anchor='l', stroke=0,
              stroke_fill=None, alpha=255):
    """anchor: l/center/right horizontally. xy is the top-left of the line box."""
    if not s or alpha <= 0:
        return 0.0
    x, y = xy
    w = text_w(s, font, tracking)
    if anchor == 'c':
        x -= w / 2
    elif anchor == 'r':
        x -= w
    d = ImageDraw.Draw(layer)
    col = fill if len(fill) == 4 else A(fill, alpha)
    if a_mult(col, alpha) != col:
        col = a_mult(col, alpha)
    sf = None
    if stroke:
        base = stroke_fill or col
        sf = a_mult(base, alpha) if len(base) == 4 else A(base, alpha)
    for ch in s:
        d.text((x, y), ch, font=font, fill=col, anchor='la',
               stroke_width=stroke, stroke_fill=sf)
        x += font.getlength(ch) + tracking
    return w


def a_mult(color, k):
    if k >= 255:
        return color
    if len(color) == 4:
        return (color[0], color[1], color[2], int(color[3] * k / 255))
    return (color[0], color[1], color[2], int(k))


def wrap_cjk(s, font, maxw):
    lines, cur = [], ''
    for ch in s:
        if ch == '\n':
            lines.append(cur)
            cur = ''
            continue
        if text_w(cur + ch, font) <= maxw or not cur:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def para(layer, xy, s, font, fill, maxw, leading=1.35, alpha=255, **kw):
    y = xy[1]
    w = 0
    for ln in wrap_cjk(s, font, maxw):
        w = max(w, draw_text(layer, (xy[0], y), ln, font, fill, alpha=alpha, **kw))
        y += int(font.size * leading)
    return w


# ------------------------------------------------------------------ shapes
def rrect(layer, box, r, fill=None, outline=None, width=1):
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def hline(layer, x0, x1, y, color, width=1):
    d = ImageDraw.Draw(layer)
    if width <= 1:
        d.line([(x0, y), (x1, y)], fill=color, width=1)
    else:
        d.rectangle([x0, y - width / 2, x1, y + width / 2], fill=color)


def glow_disc(size, color, blur=40, alpha=255):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([size * 0.18, size * 0.18, size * 0.82, size * 0.82], fill=A(color, alpha))
    return img.filter(ImageFilter.GaussianBlur(blur))


def vgrad(size, stops, alpha_top=0, alpha_bot=255):
    """vertical alpha gradient of a single colour"""
    w, h = size
    col = Image.new('RGBA', (1, h))
    px = col.load()
    for y in range(h):
        a = int(lin(alpha_top, alpha_bot, y / max(1, h - 1)))
        px[0, y] = (stops[0], stops[1], stops[2], a)
    return col.resize((w, h), Image.BILINEAR)


def box_blurred_shadow(size, r, color=(0, 0, 0), alpha=150):
    img = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, size[0] - 4, size[1] - 4], radius=r, fill=A(color, alpha))
    return img.filter(ImageFilter.GaussianBlur(10))


# ------------------------------------------------------------------ cached assets
_cache = {}


def icon_image():
    if 'icon' not in _cache:
        img = Image.open(os.path.join(ASSETS, 'Art', 'AppIcon_1024.png')).convert('RGBA')
        img = img.crop((60, 60, 964, 964)).resize((512, 512), Image.LANCZOS)
        _cache['icon'] = img
    return _cache['icon']


def circle_icon(diameter):
    key = ('circ', diameter)
    if key not in _cache:
        im = icon_image().resize((diameter, diameter), Image.LANCZOS)
        mask = Image.new('L', (diameter, diameter), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, diameter - 1, diameter - 1], fill=255)
        im.putalpha(mask)
        _cache[key] = im
    return _cache[key]


def radial_glow(cx, cy, rx, ry, color, peak=30, gamma=1.7):
    sw, sh = 160, 90
    yy, xx = np.mgrid[0:sh, 0:sw]
    px = (xx + 0.5) / sw * W
    py = (yy + 0.5) / sh * H
    d = ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2
    a = (np.clip(1 - d, 0, 1) ** gamma * peak)
    arr = np.dstack([np.full_like(a, color[0]), np.full_like(a, color[1]),
                     np.full_like(a, color[2]), a]).astype(np.uint8)
    im = Image.fromarray(arr, 'RGBA').resize((W, H), Image.BICUBIC)
    return im.filter(ImageFilter.GaussianBlur(24))


def grid_bg(name='main', accent=(70, 92, 120), step=96, glow=None, grid_alpha=16,
            radial=True, offset=0.0):
    key = ('bg', name, step, glow, grid_alpha, radial)
    if key in _cache:
        return _cache[key]
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img, 'RGBA')
    if radial:
        cx, cy = glow if glow else (W * 0.5, H * 0.42)
        img = Image.alpha_composite(img.convert('RGBA'),
                                    radial_glow(cx, cy, W * 0.62, H * 0.55, accent, 34)).convert('RGB')
        d = ImageDraw.Draw(img, 'RGBA')
    for x in range(0, W + step, step):
        d.line([(x, 0), (x, H)], fill=A(accent, grid_alpha))
    for y in range(0, H + step, step):
        d.line([(0, y), (W, y)], fill=A(accent, grid_alpha))
    # slight bottom darkening
    dark = vgrad((W, H), (3, 4, 7), 0, 120)
    img = Image.alpha_composite(img.convert('RGBA'), dark).convert('RGB')
    _cache[key] = img
    return img


def vignette():
    if 'vig' not in _cache:
        mask = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(mask)
        for i in range(60):
            k = i / 60
            d.ellipse([-W * 0.3 + W * 0.62 * k, -H * 0.3 + H * 0.62 * k,
                       W * 1.3 - W * 0.62 * k, H * 1.3 - H * 0.62 * k],
                      outline=int(255 * (1 - k) ** 2 * 0.55), width=14)
        mask = mask.filter(ImageFilter.GaussianBlur(40))
        _cache['vig'] = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        _cache['vig'].putalpha(mask)
    return _cache['vig']


# ------------------------------------------------------------------ footage
def read_exact(f, n):
    buf = bytearray(n)
    mv = memoryview(buf)
    pos = 0
    while pos < n:
        k = f.readinto(mv[pos:])
        if not k:
            return None
        pos += k
    return bytes(buf)


class Footage:
    def __init__(self, path, start, frames, loop_hold=True):
        self.n = frames
        self.i = 0
        self.last = None
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H}:(iw-{W})/2:0,fps={FPS}")
        cmd = [FFMPEG, '-v', 'error', '-ss', f'{start:.3f}', '-i', path,
               '-vf', vf, '-frames:v', str(frames + 2),
               '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=10 ** 8)

    def frame(self):
        if self.i >= self.n and self.last is not None:
            return self.last
        raw = read_exact(self.p.stdout, W * H * 3)
        self.i += 1
        if raw is None:
            return self.last if self.last is not None else Image.new('RGB', (W, H), BG)
        im = Image.frombytes('RGB', (W, H), raw)
        self.last = im
        return im

    def close(self):
        try:
            self.p.kill()
        except Exception:
            pass


# ------------------------------------------------------------------ shared ui
def chapter(layer, x, y, num, label, accent, alpha=255, scale=1.0, bg=False):
    if alpha <= 0:
        return
    s = 13 * scale
    left = text_w(num, F['mono26'], 1) + text_w(label, F['mono26'], 2) + 62
    if bg:
        rrect(layer, [x - 14, y - 8, x + left + 14, y + 34], 6,
              fill=A((5, 7, 11), int(alpha * 0.78)))
    d = ImageDraw.Draw(layer)
    d.rectangle([x, y + 2, x + s, y + 2 + s], fill=A(accent, alpha))
    tx = x + s + 12
    draw_text(layer, (tx, y - 2), num, F['mono26'], a_mult(accent, alpha), tracking=1)
    w = text_w(num, F['mono26'], 1)
    draw_text(layer, (tx + w + 10, y - 2), '/', F['mono26'], a_mult(DIM2, alpha))
    draw_text(layer, (tx + w + 26, y - 2), label, F['mono26'], a_mult(DIM, alpha), tracking=2)


def scrim_bottom(layer, h=420, alpha=232):
    img = vgrad((W, h), (4, 5, 8), 0, alpha)
    layer.alpha_composite(img, (0, H - h))


def caption(layer, x, y, kicker, main, sub, accent, alpha=255, slide=0.0):
    if alpha <= 0:
        return
    x = x + (1 - slide) * 24
    d = ImageDraw.Draw(layer)
    # accent bar
    d.rectangle([x, y + 4, x + 4, y + 118], fill=A(accent, alpha))
    tx = x + 24
    if kicker:
        draw_text(layer, (tx, y), kicker, F['mono22'], a_mult(accent, alpha), tracking=3)
        yy = y + 34
    else:
        yy = y + 2
    if main:
        draw_text(layer, (tx, yy), main, F['cn52'], a_mult(INK, alpha))
        yy += 74
    if sub:
        draw_text(layer, (tx, yy + 2), sub, F['cn26'], a_mult(DIM, alpha))


def pill(layer, x, y, s, font, accent, alpha=255, padx=16, pady=9, mono=True):
    w = text_w(s, font, 1)
    h = font.size + pady * 2
    rrect(layer, [x, y, x + w + padx * 2, y + h], 6,
          fill=A(mixc(BG, accent, 0.10), alpha), outline=A(mixc(BG, accent, 0.45), alpha))
    draw_text(layer, (x + padx, y + pady - 2), s, font, a_mult(accent, alpha), tracking=1)
    return w + padx * 2


def arrow(layer, x0, x1, y, color, alpha=255, w=2, head=9):
    d = ImageDraw.Draw(layer)
    d.line([(x0, y), (x1 - head, y)], fill=A(color, alpha), width=w)
    d.polygon([(x1, y), (x1 - head, y - head * 0.62), (x1 - head, y + head * 0.62)],
              fill=A(color, alpha))


def leader(layer, p0, p1, color, alpha=255, prog=1.0):
    d = ImageDraw.Draw(layer)
    x0, y0 = p0
    x1, y1 = p1
    prog = clamp01(prog)
    if prog < 1:
        x1 = lin(x0, x1, prog)
        y1 = lin(y0, y1, prog)
        d.line([(x0, y0), (x1, y1)], fill=A(color, alpha), width=1)
        return
    d.line([(x0, y0), (x1, y1)], fill=A(color, alpha), width=1)
    d.ellipse([x1 - 4, y1 - 4, x1 + 4, y1 + 4], outline=A(color, alpha), width=1)
    d.ellipse([x1 - 1.6, y1 - 1.6, x1 + 1.6, y1 + 1.6], fill=A(color, alpha))


def flash_cuts(over, t, cuts, color=(255, 255, 255), strength=72):
    for c in cuts:
        dt = t - c
        if -0.02 <= dt < 0.09:
            k = 1 - clamp01((dt + 0.02) / 0.11)
            over.alpha_composite(Image.new('RGBA', (W, H), A(color, int(strength * k ** 3))))
        if -0.34 <= dt < 0.05:
            u = clamp01((dt + 0.34) / 0.39)
            x = lin(-300, W + 300, ease_out_cubic_local(u))
            h = 3
            band = Image.new('RGBA', (420, 120), (0, 0, 0, 0))
            ImageDraw.Draw(band).rectangle([0, 58, 420, 62], fill=A(color, 120))
            band = band.filter(ImageFilter.GaussianBlur(10))
            over.alpha_composite(band, (int(x - 210), int(H * 0.5 - 60)))


def ease_out_cubic_local(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


# ------------------------------------------------------------------ shots
CUTS = [5.0, 10.0, 19.0, 26.0, 33.5, 41.0, 46.0, 51.0, 52.6, 54.3, 56.0]

STATE = {}


def shot_intro(t, base, under, over, u):
    """0.0 - 5.0  title"""
    base.paste(grid_bg('intro', (60, 96, 130), 96, (W * 0.5, H * 0.40)))
    ga = 255 * (1 - seg(t, 4.45, 5.0))
    # sweep
    if t < 0.9:
        p = ease_out(t / 0.85)
        x = lin(-200, W + 200, p)
        band = Image.new('RGBA', (520, H), (0, 0, 0, 0))
        ImageDraw.Draw(band).line([(0, 0), (0, H)], fill=A(GREEN, 130), width=2)
        band = band.filter(ImageFilter.GaussianBlur(3))
        over.alpha_composite(band, (int(x - 260), 0))
        over.alpha_composite(Image.new('RGBA', (W, H), A(GREEN, int(14 * (1 - p)))))
    # icon
    k = seg(t, 0.12, 1.25)
    if k > 0:
        sc = ease_out_back(k, 2.1)
        r = int(112 * sc)
        if r > 6:
            cx, cy = W // 2, 318
            glow = glow_disc(int(r * 3.6), GREEN, blur=int(r * 0.42), alpha=int(70 * k * ga / 255))
            over.alpha_composite(glow, (cx - glow.width // 2, cy - glow.height // 2))
            ic = circle_icon(r * 2)
            a = a_mult((255, 255, 255, 255), ga)
            ic = a_mult_img(ic, int(255 * k * ga / 255))
            over.alpha_composite(ic, (cx - r, cy - r))
            # dashed ring
            d = ImageDraw.Draw(over)
            rr = r * 1.38
            for i in range(24):
                a0 = i * 15 + t * 26
                if i % 3 == 0:
                    continue
                d.arc([cx - rr, cy - rr, cx + rr, cy + rr], a0, a0 + 9,
                      fill=A(mixc(GREEN, INK, 0.35), int(120 * k * ga / 255)), width=2)
    # title
    k1 = seg(t, 0.75, 1.45)
    k2 = seg(t, 0.95, 1.65)
    for kk, txt, yy, acc in ((k1, 'MULTIPLY', 452, None), (k2, 'OR RELEASE', 586, '?')):
        if kk <= 0:
            continue
        off = int(34 * (1 - ease_out(kk)))
        a = int(255 * kk * ga / 255)
        font = F['disp150']
        w = text_w(txt, font, 3)
        x = (W - w) / 2
        draw_text(over, (x, yy + off), txt, font, a_mult(INK, a), tracking=3)
        if acc:
            draw_text(over, (x + w + 6, yy + off), acc, font, a_mult(GREEN, a), tracking=3)
    # subtitle
    k3 = seg(t, 1.6, 2.4)
    if k3 > 0:
        off = int(18 * (1 - ease_out(k3)))
        a = int(255 * k3 * ga / 255)
        draw_text(over, (W / 2, 780 + off), '用 Unity 复刻 Algodoo 的自动对战模拟',
                  F['cn36'], a_mult((200, 207, 218), a), anchor='c')
    # footer meta
    k4 = seg(t, 2.35, 3.05)
    if k4 > 0:
        a = int(255 * k4 * ga / 255)
        meta = 'UNITY 2023.2.20f1      ZERO ART ASSETS      OPEN SOURCE'
        draw_text(over, (W / 2, 968), meta, F['disp28'], a_mult(DIM2, a), tracking=6, anchor='c')
        d = ImageDraw.Draw(over)
        w = text_w(meta, F['disp28'], 6)
        d.line([(W / 2 - w / 2, 1012), (W / 2 - w / 2 + 60 * k4, 1012)], fill=A(GREEN, a), width=2)
        d.line([(W / 2 + w / 2 - 60 * k4, 1012), (W / 2 + w / 2, 1012)], fill=A(GREEN, a), width=2)


def a_mult_img(img, a):
    if a >= 255:
        return img
    out = img.copy()
    al = out.split()[3].point(lambda v: int(v * a / 255))
    out.putalpha(al)
    return out


def shot_assets(t, base, under, over, u):
    """5.0 - 10.0  zero art assets"""
    base.paste(grid_bg('assets', (76, 104, 96), 120, (W * 0.30, H * 0.30), grid_alpha=13))
    ga = 255 * (1 - seg(t, 9.45, 10.0))
    chapter(over, 72, 64, '01', 'ZERO ASSETS', GREEN, int(ga))
    k = appear(t, 5.02, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (72, 176 + int(22 * (1 - k))), '零外部美术资源', F['cn76'], a_mult(INK, a))
    k = appear(t, 5.2, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        d = ImageDraw.Draw(over)
        d.rectangle([74, 286, 74 + int(180 * k), 290], fill=A(GREEN, a))
        draw_text(over, (72, 316), '零美术资源 · 零预制体 · 零贴图，只有代码', F['cn30'], a_mult(DIM, a))

    # checklist
    checks = [('不需要特定场景', 5.45), ('没有预制体 / 材质', 5.65), ('没有一张贴图', 5.85)]
    for i, (s, t0) in enumerate(checks):
        k = seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        a = int(255 * k * ga / 255)
        y = 392 + i * 56
        d = ImageDraw.Draw(over)
        d.rectangle([72, y + 6, 90, y + 24], outline=A(GREEN, a), width=2)
        d.line([(76, y + 16), (81, y + 21), (88, y + 9)], fill=A(GREEN, a), width=2)
        draw_text(over, (108, y - 2), s, F['cn30'], a_mult((216, 222, 231), a))

    k = appear(t, 6.3, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        x = 72
        for s in ('Primitives.cs', 'WeaponIcons.cs'):
            x += pill(over, x, 590, s, F['mono22'], GREEN, alpha=a) + 10
        draw_text(over, (72, 660), '唯一的外部输入是字体；图形全部运行时生成。',
                  F['cn26'], a_mult(DIM2, a))

    tiles = [('QUAD', BLUE, 5.45, 1190, 350), ('CIRCLE', GREEN, 5.65, 1560, 350),
             ('RING', MAGENTA, 5.85, 1190, 720), ('WEDGE', ORANGE, 6.05, 1560, 720)]
    size = 300
    for name, col, t0, cx, cy in tiles:
        k = seg(t, t0, t0 + 0.5)
        if k <= 0:
            continue
        sc = ease_out_back(k, 1.6)
        s = size * (0.6 + 0.4 * sc)
        a = int(235 * k * ga / 255)
        box = [cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2]
        rrect(under, box, 16, fill=A(mixc(BG, col, 0.10), a), outline=A(mixc(BG, col, 0.45), a))
        d = ImageDraw.Draw(over)
        rr = s / 2 - 46
        if name == 'QUAD':
            d.rectangle([cx - rr, cy - rr, cx + rr, cy + rr], outline=A(col, a), width=5)
        elif name == 'CIRCLE':
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=A(col, a))
        elif name == 'RING':
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=A(col, a), width=16)
        elif name == 'WEDGE':
            pts = [(cx, cy - rr), (cx + rr * 0.94, cy + rr * 0.76), (cx - rr * 0.94, cy + rr * 0.76)]
            d.line([pts[0], pts[1], pts[2], pts[0]], fill=A(col, a), width=5)
        draw_text(over, (box[0] + 18, box[1] + size - 40), name, F['mono22'],
                  a_mult(col, int(220 * k * ga / 255)), tracking=4)


def shot_match(t, base, under, over, u):
    """10.0 - 19.0  gameplay: what a match looks like"""
    base.paste(u['foot'].frame())
    base.paste(vignette(), (0, 0), vignette())
    ga = 255
    chapter(over, 72, 56, '02', 'A MATCH', GREEN, int(ga * (1 - seg(t, 18.5, 19.0))), bg=True)
    scrim_bottom(under, 400, 210)

    # callout A
    k = seg(t, 10.9, 11.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        tx, ty = 300, 512
        bx, by = 150, 700
        leader(over, (bx + 250, by + 4), (tx, ty), mixc(GREEN, INK, 0.3), a, seg(t, 11.0, 11.35))
        rrect(under, [bx - 12, by - 30, bx + 330, by + 92], 8, fill=A((6, 8, 12), 208),
              outline=A(mixc(BG, GREEN, 0.35), int(a * 0.9)))
        draw_text(over, (bx, by - 18), '左栏 · 增倍区', F['cn30'], a_mult(INK, a))
        draw_text(over, (bx, by + 26), '投球 → 乘门 → 换武器', F['cn24'], a_mult(GREEN, int(a * 0.9)))
    # callout B
    k = seg(t, 12.1, 12.7)
    if k > 0:
        a = int(255 * k * ga / 255)
        tx, ty = 1600, 455
        bx, by = 1180, 760
        leader(over, (bx + 392, by + 18), (tx, ty), mixc(BLUE, INK, 0.3), a, seg(t, 12.2, 12.55))
        rrect(under, [bx - 12, by - 30, bx + 392, by + 92], 8, fill=A((6, 8, 12), 208),
              outline=A(mixc(BG, BLUE, 0.35), int(a * 0.9)))
        draw_text(over, (bx, by - 18), '右栏 · 战场', F['cn30'], a_mult(INK, a))
        draw_text(over, (bx, by + 26), '1024×1024 像素 · 四角炮台', F['cn24'], a_mult(BLUE, int(a * 0.9)))

    k = appear(t, 14.2, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        if a > 0:
            draw_text(over, (76, 812), 'CORE ACCOUNTING', F['mono22'], a_mult(GREEN, a), tracking=3)
            draw_text(over, (76, 846), '所有花销都从数值里扣，不凭空产生', F['cn44'], a_mult(INK, a))
            draw_text(over, (76, 906), '数值 = 球的大小 = 子弹大小 = 能涂多少格', F['cn26'], a_mult(DIM, a))


def shot_numbers(t, base, under, over, u):
    """19.0 - 26.0  the accounting chain"""
    base.paste(grid_bg('numbers', (86, 84, 132), 96, (W * 0.5, H * 0.52)))
    ga = 255 * (1 - seg(t, 25.5, 26.0))
    chapter(over, 72, 64, '03', 'THE ACCOUNTING', MAGENTA, int(ga))

    k = appear(t, 19.08, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (72, 176), '数值既是大小，也是花销', F['cn64'], a_mult(INK, a))

    # chain
    y = 520
    nodes = [
        ('1', '投出一颗球', 'BALL', GREEN, 19.5),
        ('×16', '从下往上穿过', 'GATE', BLUE, 19.9),
        ('×1024', '两组乘法门', 'BANK', MAGENTA, 20.3),
        ('16 384', '一颗球的数值', 'VALUE', ORANGE, 20.85),
        ('8', '格武器栏 · 换武器', 'WEAPON', YELLOW, 21.4),
    ]
    xs = [150, 520, 900, 1300, 1680]
    for i, (big, sub, tag, col, t0) in enumerate(nodes):
        k = seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        a = int(255 * k * ga / 255)
        cx = xs[i]
        draw_text(over, (cx, y - 96), tag, F['mono20'], a_mult(col, int(a * 0.85)), tracking=3, anchor='c')
        sc = 0.82 + 0.18 * ease_out_back(k, 1.4)
        font = F['disp96'] if i == 3 else F['disp64']
        draw_text(over, (cx, y - 56), big, font, a_mult(INK, a), anchor='c')
        draw_text(over, (cx, y + 40), sub, F['cn26'], a_mult(DIM, a), anchor='c')
        if i < len(nodes) - 1:
            kk = seg(t, t0 + 0.3, t0 + 0.6)
            if kk > 0:
                arrow(over, cx + 130, xs[i + 1] - 130, y - 10, a_mult(DIM2, int(200 * kk * ga / 255)))
    # formula
    k = appear(t, 21.95, 0.6)
    if k > 0:
        a = int(255 * k * ga / 255)
        d = ImageDraw.Draw(over)
        d.line([(72, 700), (1848, 700)], fill=A(LINE, a), width=1)
        draw_text(over, (72, 740), '1 × 16 × (2 × 8 × 4 × 8 × 2) = 16 384', F['mono36'], a_mult(GREEN, a))
        draw_text(over, (72, 800), '球越大 → 穿门越多 → 换的武器越贵；反过来，武器花掉的也是这颗球的数值。',
                  F['cn26'], a_mult(DIM, a))
    k = appear(t, 22.85, 0.6)
    if k > 0:
        a = int(255 * k * ga / 255)
        rrect(under, [72, 872, 1100, 992], 10, fill=A((14, 17, 24), 230), outline=A(LINE, a))
        draw_text(over, (100, 892), '数值归 1 → 重新投球', F['cn30'], a_mult(INK, a))
        draw_text(over, (100, 938), '球被打光、被卖掉，都会回到发射口重来。', F['cn24'], a_mult(DIM, a))


def shot_map(t, base, under, over, u):
    """26.0 - 33.5  the map"""
    base.paste(u['foot'].frame())
    base.paste(vignette(), (0, 0), vignette())
    ga = 255
    scrim_bottom(under, 540, 238)
    chapter(over, 72, 56, '04', 'THE MAP', BLUE, int(ga * (1 - seg(t, 33.0, 33.5))), bg=True)
    k = appear(t, 26.5, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (76, 760), '1 像素 = 1 点数值', F['cn76'], a_mult(INK, a))
    k = appear(t, 27.4, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (78, 862), '1024 × 1024 像素 · 世界边长 14 m · 脏块增量上传', F['cn26'], a_mult(DIM, a))
    # paint note (slow-pan)
    k = appear(t, 29.1, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        x = int(lin(W + 40, 1488, ease_out(k)))
        rrect(under, [x, 120, x + 360, 252], 8, fill=A((6, 8, 12), 214),
              outline=A(mixc(BG, BLUE, 0.55), a))
        draw_text(over, (x + 24, 138), 'BULLET → CELL', F['mono20'], a_mult(BLUE, a), tracking=3)
        draw_text(over, (x + 24, 172), '子弹沿弹道逐格涂领土', F['cn30'], a_mult(INK, a))
        draw_text(over, (x + 24, 214), '涂到的格，就是这一家的领土', F['cn22'], a_mult(DIM, a))
    k = appear(t, 31.0, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (1748, 1006), 'Battlefield.cs', F['mono22'], a_mult(DIM2, a), anchor='r')


def shot_rules(t, base, under, over, u):
    """33.5 - 41.0  a few rules, split layout"""
    base.paste((6, 7, 10), (0, 0, W, H))
    fr = u['foot'].frame().crop((800, 0, W, H))
    base.paste(fr, (800, 0))
    base.paste(vignette(), (0, 0), vignette())
    # left panel
    panelw = 800
    d = ImageDraw.Draw(under)
    d.rectangle([0, 0, panelw - 1, H], fill=A((8, 10, 15), 255))
    # soft edge
    for i in range(80):
        d.line([(panelw + i, 0), (panelw + i, H)], fill=A((8, 10, 15), int(255 * (1 - i / 80) ** 1.5)))
    d.line([(panelw - 1, 0), (panelw - 1, H)], fill=A(mixc(BG, GREEN, 0.5), 90))
    ga = 255 * (1 - seg(t, 40.5, 41.0))
    chapter(over, 48, 56, '05', 'RULES', GREEN, int(ga))
    k = appear(t, 33.7, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (46, 130), '几条规则', F['cn36'], a_mult(INK, a))

    rules = [
        ('01', '大球相撞', '双方各扣 min(a,b) × 1/4', '3/4 只用于同阵营引力吸收', ORANGE, 34.1),
        ('02', '吸血球', '敌方 < 自身 ×0.5 → 吸 50%', '只在大球撞大球时生效，子弹不吸血', GREEN, 35.55),
        ('03', '子弹不是刚体', '一个 Update 统一推进', '数量没有上限，不占物理开销', BLUE, 37.0),
        ('04', '单发数值', '总子弹数 ÷ 32768 + 1', '开局约 4，前 8 分钟封顶 192', YELLOW, 38.45),
    ]
    for i, (num, head, main, sub, col, t0) in enumerate(rules):
        k = seg(t, t0, t0 + 0.5)
        if k <= 0:
            continue
        a = int(255 * k * ga / 255)
        y = 202 + i * 178
        draw_text(over, (46, y), num, F['mono26'], a_mult(col, a), tracking=2)
        draw_text(over, (100, y - 8), head, F['cn30'], a_mult(INK, a))
        draw_text(over, (46, y + 50), main, F['cn24'], a_mult(col, int(a * 0.95)))
        draw_text(over, (46, y + 92), sub, F['cn22'], a_mult(DIM2, a))
        d = ImageDraw.Draw(over)
        d.line([(46, y + 132), (46 + int(420 * k), y + 132)], fill=A(LINE, a), width=1)

    k = appear(t, 39.35, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (46, 946), 'RULES.md / Cfg.cs —— 所有数值都在这里', F['cn24'], a_mult(DIM2, a))


def swatches(layer, x, y, colors, t, t0, alpha=255):
    for i, c in enumerate(colors):
        k = seg(t, t0 + i * 0.05, t0 + i * 0.05 + 0.4)
        if k <= 0:
            continue
        a = int(alpha * k)
        yy = y + int(12 * (1 - ease_out(k)))
        d = ImageDraw.Draw(layer)
        d.rectangle([x + i * 56, yy, x + i * 56 + 40, yy + 40], fill=A(c, a))


def hsv_color(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h / 360.0, min(s, 1.0), min(v, 1.0))
    return int(r * 255), int(g * 255), int(b * 255)


def shot_factions(t, base, under, over, u):
    """41.0 - 46.0  faction palettes"""
    base.paste(u['foot'].frame())
    base.paste(vignette(), (0, 0), vignette())
    scrim_bottom(under, 430, 220)
    ga = 255 * (1 - seg(t, 45.5, 46.0))
    chapter(over, 72, 56, '06', 'FACTIONS', YELLOW, int(ga), bg=True)
    k = appear(t, 41.2, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (76, 796), '2 / 4 / 8 / 16 家阵营', F['cn64'], a_mult(INK, a))
    k = appear(t, 41.9, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (78, 890), '颜色是 HSV 三元组，改个数字就换一套战场', F['cn26'], a_mult(DIM, a))
    cols = [hsv_color(106, 0.95, 1.0), hsv_color(182, 0.85, 1.0), hsv_color(241, 1.0, 1.0),
            hsv_color(59, 1.0, 1.0), hsv_color(27, 1.0, 1.0), hsv_color(4, 1.0, 1.0),
            hsv_color(296, 0.9, 1.0), hsv_color(267, 1.0, 1.0)]
    rrect(under, [1386, 758, 1848, 900], 10, fill=A((6, 8, 12), 200))
    swatches(over, 1410, 786, cols, t, 42.4, alpha=int(ga))
    k = appear(t, 43.2, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (1410, 846), 'FactionSet8.cs', F['mono22'], a_mult(DIM, a))


def shot_code(t, base, under, over, u):
    """46.0 - 51.0  code"""
    base.paste(grid_bg('code', (70, 100, 120), 96, (W * 0.72, H * 0.3), grid_alpha=12))
    ga = 255 * (1 - seg(t, 50.5, 51.0))
    chapter(over, 72, 64, '07', 'THE CODE', BLUE, int(ga))
    k = appear(t, 46.05, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (72, 150), '纯代码搭出世界', F['cn52'], a_mult(INK, a))

    # terminal window
    box = [72, 260, 1330, 900]
    rrect(under, [box[0] + 6, box[1] + 14, box[2] + 6, box[3] + 14], 18, fill=A((0, 0, 0), 120))
    rrect(under, box, 16, fill=A((12, 15, 21), 248), outline=A(LINE, 255))
    d = ImageDraw.Draw(under)
    d.rectangle([box[0] + 1, box[1] + 1, box[2] - 1, box[1] + 54], fill=A((18, 22, 30), 255))
    d.line([(box[0], box[1] + 54), (box[2], box[1] + 54)], fill=A(LINE, 255))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([box[0] + 24 + i * 26, box[1] + 19, box[0] + 24 + i * 26 + 14, box[1] + 33],
                  fill=A(mixc(c, (30, 30, 30), 0.25), 220))
    draw_text(over, (box[0] + 120, box[1] + 18), 'MultiplyOrRelease / Assets / Scripts', F['mono22'],
              A(DIM, int(255 * ga / 255)))

    lines = [
        ('$ ls Core/Sim/Battle/', None, 46.35),
        ('Bootstrap.cs', '// [RuntimeInitializeOnLoadMethod] 运行时搭出世界', 46.85),
        ('Cfg.cs', '// 全部可调参数，改玩法先看这里', 47.35),
        ('SmokeTest.Run', '// 0 errors，规则自检不用人盯', 47.85),
        ('README.md', '// 打开工程 → Play → 改 Cfg.cs', 48.35),
    ]
    y = 360
    for cmd, note, t0 in lines:
        p = seg(t, t0, t0 + 0.55)
        if p <= 0:
            continue
        a = int(255 * ga / 255)
        s = cmd[:max(1, int(len(cmd) * ease_out(p)))]
        w = draw_text(over, (120, y), s, F['mono26'], a_mult(INK, a))
        if note and p > 0.92:
            draw_text(over, (120 + w + 16, y + 4), note, F['cn22'], a_mult(DIM, int(a * 0.95)))
        if p < 0.92:
            d = ImageDraw.Draw(over)
            d.rectangle([122 + w, y + 2, 132 + w, y + 26], fill=A(GREEN, int(a * 0.9)))
        y += 76
    k = appear(t, 49.0, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (120, 806), '// 改数值不用碰逻辑；改逻辑不用碰场景。',
                  F['cn26'], a_mult(GREEN, int(a * 0.9)))

    # Cfg.cs cheat-sheet card
    card = [1370, 260, 1848, 640]
    rrect(under, [card[0] + 6, card[1] + 12, card[2] + 6, card[3] + 12], 16, fill=A((0, 0, 0), 110))
    rrect(under, card, 14, fill=A((14, 17, 24), 244), outline=A(LINE, 255))
    k = appear(t, 47.1, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (card[0] + 24, card[1] + 20), 'Cfg.cs', F['mono26'], a_mult(INK, a))
        draw_text(over, (card[0] + 24, card[1] + 58), '// 出厂默认值', F['cn22'], a_mult(DIM2, a))
        rows = [('StartShield', '15 388 608', 47.35),
                ('MapWorldSize', '14 m', 47.6),
                ('StartBullets', '100 000', 47.85)]
        for i, (name, val, t0) in enumerate(rows):
            kk = seg(t, t0, t0 + 0.4)
            if kk <= 0:
                continue
            aa = int(255 * kk * ga / 255)
            ry = card[1] + 108 + i * 62
            draw_text(over, (card[0] + 24, ry), name, F['mono22'], a_mult(DIM, aa))
            draw_text(over, (card[2] - 24, ry - 4), val, F['mono26'], a_mult(GREEN, aa), anchor='r')
            d = ImageDraw.Draw(over)
            d.line([(card[0] + 24, ry + 44), (card[2] - 24, ry + 44)], fill=A(LINE, int(aa * 0.7)))
    k = appear(t, 48.3, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (1370, 690), '所有玩法数值都在一个文件里', F['cn24'], a_mult(DIM, a))


def shot_montage(t, base, under, over, u):
    """51.0 - 56.0  quick cuts"""
    idx = 0 if t < 52.6 else (1 if t < 54.3 else 2)
    base.paste(u['foot'].frame())
    base.paste(vignette(), (0, 0), vignette())
    # dark wash for legibility
    over.alpha_composite(Image.new('RGBA', (W, H), (4, 5, 8, 118)))
    words = [('×16', '乘法门的一侧', GREEN), ('1B', '一颗大球的数值', ORANGE), ('1/4', '大球相撞，各扣 min(a,b) × 1/4', MAGENTA)]
    t0 = [51.0, 52.6, 54.3][idx]
    p = seg(t, t0, t0 + 0.5)
    w, label, col = words[idx]
    sc = 0.9 + 0.1 * ease_out_back(p, 2.0)
    a = int(255 * clamp01(p * 1.6) * (1 - seg(t, t0 + 1.42, t0 + 1.6)))
    font = F['disp200'] if len(w) <= 3 else F['disp150']
    draw_text(over, (W / 2, 380), w, font, a_mult(INK, a), anchor='c', stroke=2, stroke_fill=A(col, int(a * 0.4)))
    draw_text(over, (W / 2, 668), label, F['cn30'], a_mult(mixc(col, INK, 0.55), a), anchor='c',
              stroke=4, stroke_fill=A((0, 0, 0), int(a * 0.65)))


def shot_outro(t, base, under, over, u):
    """56.0 - 60.0  outro"""
    base.paste(grid_bg('outro', (60, 96, 130), 96, (W * 0.5, H * 0.42)))
    ga = 255 * (1 - seg(t, 59.2, 60.0))
    k = appear(t, 56.02, 0.6)
    if k > 0:
        r = int(104 * (0.7 + 0.3 * ease_out_back(k, 1.8)))
        cx, cy = W // 2, 254
        g = glow_disc(int(r * 3.2), GREEN, blur=int(r * 0.4), alpha=int(60 * k * ga / 255))
        over.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))
        ic = a_mult_img(circle_icon(r * 2), int(255 * k * ga / 255))
        over.alpha_composite(ic, (cx - r, cy - r))
    k = appear(t, 56.22, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (W / 2, 400), 'MULTIPLY OR RELEASE', F['disp76'], a_mult(INK, a),
                  tracking=6, anchor='c')
        draw_text(over, (W / 2, 492), '开源 · Unity 2023.2.20f1', F['cn30'], a_mult(DIM, a), anchor='c')
    k = appear(t, 56.75, 0.5)
    if k > 0:
        a = int(255 * k * ga / 255)
        url = 'github.com/1nkoraMeow/newMultiplyOrRelease'
        draw_text(over, (W / 2, 606), url, F['mono30'], a_mult(INK, a), anchor='c')
        d = ImageDraw.Draw(over)
        w = text_w(url, F['mono30'])
        d.line([(W / 2 - w / 2, 654), (W / 2 - w / 2 + w * ease_out(k), 654)], fill=A(GREEN, a), width=2)
    k = appear(t, 57.25, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        draw_text(over, (W / 2, 702), 'README.md → 三步跑起来', F['cn30'], a_mult(DIM, a), anchor='c')
    k = appear(t, 57.8, 0.55)
    if k > 0:
        a = int(255 * k * ga / 255)
        chips = ['README.md', 'RULES.md', 'README_HISTORY.md', 'Tools/CompileCheck']
        widths = [text_w(c, F['mono22'], 1) + 32 for c in chips]
        x = (W - (sum(widths) + 12 * (len(chips) - 1))) / 2
        for c, wd in zip(chips, widths):
            rrect(under, [x, 852, x + wd, 898], 6, fill=A((10, 13, 19), int(230 * a / 255)),
                  outline=A(LINE, a))
            draw_text(over, (x + 16, 858), c, F['mono22'], a_mult(DIM, a), tracking=1)
            x += wd + 12
        draw_text(over, (W / 2, 926), '改玩法先看 Cfg.cs · 改规则跑 SmokeTest · 111 轮开发日志在 README_HISTORY',
                  F['cn24'], a_mult(DIM2, a), anchor='c')


# ------------------------------------------------------------------ timeline
SHOTS = [
    (0.0, 5.0, shot_intro),
    (5.0, 10.0, shot_assets),
    (10.0, 19.0, shot_match),      # footage m106 @38
    (19.0, 26.0, shot_numbers),
    (26.0, 33.5, shot_map),        # footage m108 @320
    (33.5, 41.0, shot_rules),      # footage m108 @880 (right part)
    (41.0, 46.0, shot_factions),   # footage m105 @90
    (46.0, 51.0, shot_code),
    (51.0, 56.0, shot_montage),    # three quick clips
    (56.0, 60.0, shot_outro),
]

CLIPS = {
    'm106': os.path.join(ROOT, 'Recordings', 'Movie_106.mp4'),
    'm108': os.path.join(ROOT, 'Recordings', 'Movie_108.mp4'),
    'm105': os.path.join(ROOT, 'Recordings', 'Movie_105.mp4'),
}


def setup_footage():
    # start, clip, duration
    STATE['foot_match'] = Footage(CLIPS['m106'], 38.0, int(9.0 * FPS) + 4)
    STATE['foot_map'] = Footage(CLIPS['m108'], 320.0, int(7.5 * FPS) + 4)
    STATE['foot_rules'] = Footage(CLIPS['m108'], 880.0, int(7.5 * FPS) + 4)
    STATE['foot_fac'] = Footage(CLIPS['m105'], 90.0, int(5.0 * FPS) + 4)
    STATE['foot_mont'] = Footage(CLIPS['m105'], 120.0, int(1.62 * FPS) + 2)
    STATE['foot_mont2'] = Footage(CLIPS['m108'], 500.0, int(1.72 * FPS) + 2)
    STATE['foot_mont3'] = Footage(CLIPS['m108'], 960.0, int(1.72 * FPS) + 2)


FOOT_FOR = {2: 'foot_match', 4: 'foot_map', 5: 'foot_rules', 6: 'foot_fac'}


def render(t):
    u = {}
    idx = len(SHOTS) - 1
    for i, (t0, t1, fn) in enumerate(SHOTS):
        if t0 <= t < t1 or (i == len(SHOTS) - 1 and t >= t1):
            idx = i
            break
    if idx in FOOT_FOR:
        u['foot'] = STATE[FOOT_FOR[idx]]
    elif idx == 8:
        if t < 52.6:
            u['foot'] = STATE['foot_mont']
        elif t < 54.3:
            u['foot'] = STATE['foot_mont2']
        else:
            u['foot'] = STATE['foot_mont3']
    base = Image.new('RGB', (W, H), BG)
    under = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    over = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    t0, t1, fn = SHOTS[idx]
    fn(min(t, t1 - 1e-6), base, under, over, u)
    flash_cuts(over, t, CUTS)
    out = base.convert('RGBA')
    out.alpha_composite(under)
    out.alpha_composite(over)
    return out.convert('RGB')


def stills(times):
    setup_footage()
    os.makedirs(os.path.join(HERE, 'stills'), exist_ok=True)
    for tt in times:
        f = int(round(tt * FPS))
        f = min(f, NF - 1)
        t0 = time.time()
        img = render(f / FPS)
        p = os.path.join(HERE, 'stills', f'f{f:05d}.png')
        img.save(p)
        print(f'{tt:6.2f}s -> {p}  ({time.time() - t0:.2f}s)')


def render_all(out_path):
    setup_footage()
    cmd = [FFMPEG, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
           '-x264-params', 'keyint=120:min-keyint=60', out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, bufsize=0)
    t_start = time.time()
    for f in range(NF):
        img = render(f / FPS)
        p.stdin.write(img.tobytes())
        if f % 120 == 0:
            el = time.time() - t_start
            print(f'frame {f}/{NF}  {el:6.1f}s  ({f / max(el, 1e-6):.1f} fps)', flush=True)
    p.stdin.close()
    p.wait()
    print('encoded', out_path, f'{time.time() - t_start:.1f}s')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default='')
    ap.add_argument('--render', default='')
    a = ap.parse_args()
    if a.stills:
        stills([float(x) for x in a.stills.split(',')])
    if a.render:
        render_all(a.render)
