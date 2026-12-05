#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — make.fun entry.

Renders one original 1024x1024 PNG photograph-style illustration of a
legendary breakfast made from a single egg and plain kitchen ingredients:
a sunny-side-up egg on toast, avocado, tomato and herbs, plated on a
white plate over a linen napkin on a wooden table, with a caption strip.

Pure Python 3.13 standard library only — no network, no third-party
packages — so it runs identically in the grader sandbox.

Output: /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
Gate enforced at runtime: whole PNG, at most 1 MiB (1,048,576 bytes)
and at most 1024x1024 pixels.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
MAX_BYTES = 1_048_576
MAX_DIM = 1024
# Keep a small safety margin under the sealed scorer's 1 MiB cap so a
# re-encode on the grader can never tip the file over the gate.
SIZE_HEADROOM = 8_192
MAX_BYTES_SAFE = MAX_BYTES - SIZE_HEADROOM

# ---------------------------------------------------------------- canvas

# rows[y] is a bytearray of 3*W RGB bytes.
rows = [bytearray(W * 3) for _ in range(H)]


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (int(lerp(c1[0], c2[0], t)),
            int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = x * 3
        rows[y][i] = color[0]
        rows[y][i + 1] = color[1]
        rows[y][i + 2] = color[2]


def blend_px(x, y, color, alpha):
    """Alpha-blend color (0..255) over the pixel at x, y."""
    if not (0 <= x < W and 0 <= y < H) or alpha <= 0:
        return
    if alpha >= 255:
        set_px(x, y, color)
        return
    i = x * 3
    row = rows[y]
    inv = 255 - alpha
    row[i] = (color[0] * alpha + row[i] * inv) // 255
    row[i + 1] = (color[1] * alpha + row[i + 1] * inv) // 255
    row[i + 2] = (color[2] * alpha + row[i + 2] * inv) // 255


def hspan(y, x0, x1, color, alpha=255):
    if not (0 <= y < H):
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = rows[y]
    if alpha >= 255:
        r, g, b = color
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = r
            row[i + 1] = g
            row[i + 2] = b
    else:
        for x in range(x0, x1 + 1):
            blend_px(x, y, color, alpha)


def fill_circle(cx, cy, r, color, alpha=255):
    r = int(r)
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hspan(y, cx - dx, cx + dx, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=255):
    for y in range(cy - int(ry), cy + int(ry) + 1):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        hspan(y, cx - dx, cx + dx, color, alpha)


def fill_poly(points, color, alpha=255):
    """Scanline fill of a simple polygon given as [(x, y), ...]."""
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                t = (y - yy1) / (yy2 - yy1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, xs[i], xs[i + 1], color, alpha)


def rot_rect(cx, cy, w, h, angle_deg, color, alpha=255):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    hw, hh = w / 2.0, h / 2.0
    pts = []
    for sx, sy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        pts.append((cx + sx * ca - sy * sa, cy + sx * sa + sy * ca))
    fill_poly(pts, color, alpha)


def thick_line(x0, y0, x1, y1, width, color, alpha=255):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        fill_circle(int(x), int(y), width // 2, color, alpha)


# ---------------------------------------------------------------- scene

def draw_table():
    top = (138, 90, 51)
    bottom = (104, 64, 34)
    for y in range(H):
        c = mix(top, bottom, y / (H - 1))
        hspan(y, 0, W - 1, c)
    # plank seams
    for y in (170, 340, 510, 680, 850):
        hspan(y, 0, W - 1, (88, 54, 28))
        hspan(y + 1, 0, W - 1, (150, 100, 58), alpha=90)
    # soft warm light from upper left
    for y in range(0, 500):
        for x in range(0, 500):
            d = math.sqrt((x - 200) ** 2 + (y - 120) ** 2)
            if d < 420:
                blend_px(x, y, (255, 214, 150), int(26 * (1 - d / 420)))


def draw_napkin():
    # linen napkin under the plate: rounded rect, cream with woven edge
    x0, y0, x1, y1, r = 118, 128, 906, 908, 46
    for y in range(y0, y1 + 1):
        xa, xb = x0, x1
        if y - y0 < r:
            dx = int(math.sqrt(max(0, r * r - (r - (y - y0)) ** 2)))
            xa, xb = x0 + r - dx, x1 - r + dx
        elif y1 - y < r:
            dx = int(math.sqrt(max(0, r * r - (r - (y1 - y)) ** 2)))
            xa, xb = x0 + r - dx, x1 - r + dx
        hspan(y, xa, xb, (243, 234, 214))
    # woven border
    for y in range(y0 + 14, y1 - 13):
        blend_px(x0 + 14, y, (214, 196, 160), 160)
        blend_px(x1 - 14, y, (214, 196, 160), 160)


def draw_plate():
    cx, cy = 512, 478
    # soft shadow under the plate
    fill_ellipse(cx + 6, cy + 14, 372, 356, (60, 35, 18), alpha=70)
    fill_circle(cx, cy, 352, (216, 208, 190))          # plate underside
    fill_circle(cx, cy, 338, (239, 233, 218))          # rim
    fill_circle(cx, cy, 306, (253, 251, 246))          # well
    # thin gold rim line
    for ang in range(0, 360):
        a = math.radians(ang)
        x = int(cx + 322 * math.cos(a))
        y = int(cy + 322 * math.sin(a))
        blend_px(x, y, (196, 164, 110), 150)
        blend_px(x, y + 1, (196, 164, 110), 90)


def draw_toast():
    # two golden toast slices peeking out behind the egg
    rot_rect(330, 372, 300, 208, -16, (176, 106, 40))
    rot_rect(330, 372, 272, 182, -16, (232, 185, 106))
    rot_rect(698, 388, 300, 208, 14, (176, 106, 40))
    rot_rect(698, 388, 272, 182, 14, (232, 185, 106))
    # toast crumb texture: a few darker speckles
    for (x, y) in ((300, 350), (360, 400), (700, 360), (740, 420), (640, 350)):
        fill_circle(x, y, 4, (214, 164, 88), alpha=160)


def draw_egg():
    cx, cy = 512, 478
    # fried-egg white: overlapping glossy blobs for an organic edge
    fill_circle(cx, cy, 186, (255, 254, 248))
    fill_circle(cx - 128, cy + 52, 96, (255, 254, 248))
    fill_circle(cx + 132, cy - 38, 92, (255, 254, 248))
    fill_circle(cx - 60, cy - 128, 88, (255, 254, 248))
    fill_circle(cx + 88, cy + 118, 84, (255, 254, 248))
    # faint browned lace at the white's edge
    for ang in range(0, 360, 7):
        a = math.radians(ang)
        x = int(cx + 178 * math.cos(a))
        y = int(cy + 178 * math.sin(a))
        blend_px(x, y, (226, 205, 170), 110)
    # yolk: radial gradient, glossy and just-set
    yx, yy, yr = 502, 462, 98
    for y in range(yy - yr, yy + yr + 1):
        dy = y - yy
        dx = int(math.sqrt(max(0, yr * yr - dy * dy)))
        for x in range(yx - dx, yx + dx + 1):
            d = math.sqrt((x - yx) ** 2 + (y - yy) ** 2) / yr
            c = mix((255, 201, 60), (240, 140, 10), min(1.0, d * 1.15))
            set_px(x, y, c)
    # yolk highlight: the glossy dome catching the light
    fill_ellipse(yx - 30, yy - 34, 40, 24, (255, 226, 130), alpha=170)
    fill_ellipse(yx - 34, yy - 38, 16, 9, (255, 246, 210), alpha=200)
    # a single cut in the yolk, oozing gold
    thick_line(yx + 52, yy + 30, yx + 96, yy + 66, 12, (247, 166, 30))
    fill_circle(yx + 98, yy + 68, 10, (247, 166, 30))


def draw_sides():
    # avocado slices, fanned on the right of the plate
    for i, (ax, ay) in enumerate(((668, 612), (700, 640), (728, 668))):
        fill_ellipse(ax, ay, 46, 26, (127, 174, 78))
        fill_ellipse(ax, ay, 34, 17, (168, 198, 106))
        fill_ellipse(ax, ay, 16, 8, (214, 228, 140))
    # cherry tomato halves on the left
    for (tx, ty) in ((330, 600), (372, 648)):
        fill_circle(tx, ty, 34, (217, 58, 43))
        fill_circle(tx, ty, 24, (240, 120, 95))
        fill_circle(tx - 8, ty, 6, (248, 196, 160))
        fill_circle(tx + 8, ty, 6, (248, 196, 160))
    # herbs: chive leaves and parsley sprigs scattered over the egg
    for (hx, hy, ang) in ((420, 400, -25), (600, 380, 20), (560, 560, 40),
                          (470, 560, -40), (640, 500, 10), (390, 500, 55)):
        rot_rect(hx, hy, 34, 7, ang, (63, 122, 46))
    for (px, py) in ((452, 372), (588, 420), (520, 580)):
        fill_circle(px, py, 7, (58, 110, 44))
        fill_circle(px + 5, py + 4, 5, (58, 110, 44))
    # chilli flakes and flaky salt on the yolk
    for (fx, fy) in ((470, 440), (540, 430), (520, 500), (486, 496)):
        fill_circle(fx, fy, 3, (178, 40, 28))
    for (sx, sy) in ((462, 470), (548, 478), (512, 428)):
        fill_circle(sx, sy, 2, (255, 255, 255), alpha=220)


def draw_steam():
    # three gentle wisps rising off the hot egg
    for base_x, phase in ((440, 0.0), (512, 2.1), (584, 4.2)):
        prev = None
        for t in range(0, 101, 4):
            y = 330 - t * 1.5
            x = base_x + int(16 * math.sin(t / 18.0 + phase))
            if prev is not None:
                thick_line(prev[0], prev[1], x, int(y), 9,
                           (255, 255, 255), alpha=34)
            prev = (x, int(y))


# ---------------------------------------------------------------- caption

FONT_5x7 = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    ',': ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, x, y, scale, color):
    cx = x
    for ch in text:
        glyph = FONT_5x7.get(ch.upper(), FONT_5x7[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    for dy in range(scale):
                        hspan(y + gy * scale + dy,
                              cx + gx * scale,
                              cx + (gx + 1) * scale - 1, color)
        cx += 6 * scale


def draw_caption():
    caption = "ONE EGG. ONE LEGENDARY BREAKFAST."
    scale = 4
    text_w = len(caption) * 6 * scale - scale
    x = (W - text_w) // 2
    y = 956
    # dark menu-card strip across the bottom
    for yy in range(928, H):
        hspan(yy, 0, W - 1, (36, 22, 12), alpha=205)
    hspan(928, 0, W - 1, (196, 164, 110), alpha=220)
    draw_text(caption, x, y, scale, (247, 233, 200))


def apply_vignette():
    # gentle darkening toward the corners (cheap Chebyshev distance)
    for y in range(H):
        dy = abs(y - H // 2)
        for x in range(W):
            dx = abs(x - W // 2)
            d = max(dx, dy)
            if d > 430:
                a = int(46 * (d - 430) / 82)
                blend_px(x, y, (20, 10, 4), a)


# ---------------------------------------------------------------- png

def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(rows[y])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    draw_table()
    draw_napkin()
    draw_plate()
    draw_toast()
    draw_egg()
    draw_sides()
    draw_steam()
    draw_caption()
    apply_vignette()

    png = encode_png()

    # ---- runtime gate: the exact caps the sealed scorer enforces ----
    if len(png) > MAX_BYTES_SAFE:
        raise SystemExit(
            f"entry.png is {len(png)} bytes, over the safe {MAX_BYTES_SAFE} "
            f"byte limit (gate: {MAX_BYTES})")
    if W > MAX_DIM or H > MAX_DIM:
        raise SystemExit(f"image is {W}x{H}, over the 1024x1024 gate")
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("entry.png is not a valid PNG")

    with open(out_path, "wb") as f:
        f.write(png)
    # Only ever chmod the file we created, never /output itself.
    os.chmod(out_path, 0o644)
    # Verify what actually landed on disk, not just the in-memory bytes.
    actual = os.path.getsize(out_path)
    if actual != len(png) or actual > MAX_BYTES:
        raise SystemExit(f"on-disk entry.png is {actual} bytes, gate failed")
    print(f"wrote {out_path} ({len(png)} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
