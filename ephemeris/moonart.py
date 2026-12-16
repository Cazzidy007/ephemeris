"""Draws the header: tonight's Moon, at its true phase, under the star ceiling of an
Egyptian royal tomb. Pure numpy and Pillow, no image assets."""
from __future__ import annotations

import io
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

NIGHT = (16, 30, 66)
STAR = (233, 185, 73)
W, H = 1280, 580

# Near side of the Moon: (latitude, longitude, size in lat, size in lon, darkness)
MARIA = [(33, -16, 17, 19, 1.0), (28, 18, 11, 11, .95), (8, 31, 12, 14, 1.0), (17, 59, 7, 9, 1.0), (-6, 51, 12, 8, .85),
         (-15, 35, 6, 6, .85), (-21, -16, 12, 13, .8), (-24, -39, 7, 7, .95), (18, -57, 23, 14, .85), (56, 0, 4, 34, .6),
         (13, 4, 5, 5, .7), (0, -30, 9, 14, .7), (-10, -23, 7, 8, .75), (2, -2, 4, 6, .5), (44, -33, 5, 7, .8)]
RAYS = [(-43, -11, .42, 11), (9.6, -20, .26, 7), (8, -38, .16, 5), (23.7, -47.5, .12, 4), (-9, 61, .13, 4)]


def _noise(n: int, cells: int, seed: int) -> np.ndarray:
    g = np.random.default_rng(seed).random((cells, cells), dtype=np.float32)
    return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255 - .5


def moon_disc(angle: float, size: int) -> Image.Image:
    """RGBA Moon. angle: 0 new, 90 first quarter (lit on the right), 180 full."""
    r = size / 2 - 2
    v, u = np.mgrid[0:size, 0:size].astype(np.float32)
    x, y = (u - size / 2 + .5) / r, -(v - size / 2 + .5) / r
    rr = x * x + y * y
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    lat, lon = np.degrees(np.arcsin(np.clip(y, -1, 1))), np.degrees(np.arctan2(x, z + 1e-6))
    rough = _noise(size, 9, 3) * .5 + _noise(size, 22, 4) * .35 + _noise(size, 60, 5) * .25
    dark = np.zeros_like(x)
    for la, lo, sa, so, k in MARIA:
        q = np.sqrt(((lat - la) / sa) ** 2 + ((lon - lo) / so) ** 2) + rough * .75
        dark = np.maximum(dark, k / (1 + np.exp(np.clip((q - 1) * 9, -50, 50))))
    albedo = .93 - .40 * dark + rough * .12 + _noise(size, 150, 6) * .06
    for la, lo, reach, spokes in RAYS:
        cy, cx = math.sin(math.radians(la)), math.cos(math.radians(la)) * math.sin(math.radians(lo))
        dist, th = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        spoke = .55 + .45 * np.cos(th * spokes + 2.2 * np.sin(th * 3))
        albedo += np.exp(-dist / (reach * .55)) * spoke * .20 + np.exp(-(dist / .022) ** 2) * .18
    # Craters, shaded by the slope they present to the Sun
    a = math.radians(angle)
    sx, sz = math.sin(a), -math.cos(a)
    rng, nx = np.random.default_rng(11), np.zeros_like(x)
    for _ in range(420):
        px, py = rng.uniform(-.97, .97, 2)
        if px * px + py * py > .93:
            continue
        rad = .008 + .045 * rng.random() ** 5 + .004
        x0, x1 = int((px - 2 * rad) * r + size / 2), int((px + 2 * rad) * r + size / 2) + 1
        y0, y1 = int((-py - 2 * rad) * r + size / 2), int((-py + 2 * rad) * r + size / 2) + 1
        s = (slice(max(y0, 0), y1), slice(max(x0, 0), x1))
        dx, dy = (x[s] - px) / rad, (y[s] - py) / rad
        d = np.hypot(dx, dy)
        soft = .45 if py > -.1 else 1.0  # southern highlands are rougher
        nx[s] += soft * dx / (d + .2) * (np.exp(-((d - .8) / .22) ** 2) * -1.0 + np.exp(-((d - 1.18) / .2) ** 2) * .8)
    light = x * sx + z * sz
    shade = np.clip(light * 3.2 + nx * .55 * sx * np.clip(1.15 - np.abs(light), 0, 1) + .02, 0, 1) ** .75
    shade *= .80 + .20 * z
    earthshine = .075 + .05 * max(0.0, math.cos(a))
    lum = np.clip(albedo, 0, 1.1) * (shade * (1 - earthshine) + earthshine)
    tint = np.stack([lum * 255, lum * 247, lum * 228], -1)
    cold = np.stack([np.full_like(x, NIGHT[0]), np.full_like(x, NIGHT[1] + 4), np.full_like(x, NIGHT[2] + 12)], -1)
    rgb = np.clip(tint + cold * (1 - shade[..., None]) * .8, 0, 255)
    alpha = np.clip((1 - np.sqrt(rr)) * r + .5, 0, 1) * 255
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")


def _star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color) -> None:
    """The five-armed star the Egyptians painted: thin arms, no outline."""
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        px, py = math.cos(a), math.sin(a)
        w = r * .17
        draw.polygon([(cx - py * w, cy + px * w), (cx + px * r * .93 - py * w * .55, cy + py * r * .93 + px * w * .55),
                      (cx + px * r, cy + py * r), (cx + px * r * .93 + py * w * .55, cy + py * r * .93 - px * w * .55),
                      (cx + py * w, cy - px * w)], fill=color)


def header(angle: float, lit: float) -> bytes:
    k = 2  # supersample the stars only
    sky = Image.new("RGB", (W * k, H * k), NIGHT)
    d = ImageDraw.Draw(sky)
    mx, my, mr, step = W / 2, H / 2 + 4, 226, 64
    for row in range(-1, int(H / (step * .86)) + 2):
        for col in range(-1, W // step + 2):
            x, y = col * step + (step / 2 if row % 2 else 0), row * step * .86 + 18
            gap = math.hypot(x - mx, y - my) - mr
            if gap < 30:
                continue
            fade = min(1, (gap - 10) / 120) * min(1, max(0.0, (H - 14 - y) / 110))
            if fade <= .02:
                continue
            c = tuple(round(NIGHT[i] + (STAR[i] - NIGHT[i]) * (.25 + .75 * fade) * min(1, fade * 3)) for i in range(3))
            _star(d, x * k, y * k, 15 * k, c)
    sky = sky.resize((W, H), Image.LANCZOS)
    if lit > .04:
        glow = Image.new("L", (W // 4, H // 4), 0)
        ImageDraw.Draw(glow).ellipse([(mx - mr - 8) / 4, (my - mr - 8) / 4, (mx + mr + 8) / 4, (my + mr + 8) / 4], fill=round(40 + 60 * lit))
        glow = glow.filter(ImageFilter.GaussianBlur(12)).resize((W, H), Image.BICUBIC)
        sky = Image.composite(Image.new("RGB", (W, H), (150, 168, 205)), sky, glow)
    moon = moon_disc(angle, mr * 2)
    sky.paste(moon, (round(mx - mr), round(my - mr)), moon)
    # The last rows must equal the live cell colour beneath the image
    px = np.asarray(sky).astype(np.float32)
    ramp = np.clip((H - np.arange(H, dtype=np.float32)) / 60, 0, 1)[:, None, None]
    px = px * ramp + np.array(NIGHT, np.float32) * (1 - ramp)
    buf = io.BytesIO()
    Image.fromarray(px.astype(np.uint8)).save(buf, "JPEG", quality=88)
    return buf.getvalue()
