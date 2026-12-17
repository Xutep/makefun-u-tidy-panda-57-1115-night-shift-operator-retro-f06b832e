#!/usr/bin/env python3
"""Night Shift Operator: a retro-futuristic mission patch, drawn in code.

Pure standard library. Renders at 2x and box-downsamples for clean edges,
then writes a 1024x1024 PNG to /output/entry.png (or ./entry.png locally).
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # canvas in supersampled pixels

# --- palette: deep space navy, warm cream, signal orange, visor cyan ---
NAVY = (11, 16, 38)
NAVY2 = (18, 27, 61)
INK = (7, 10, 26)
CREAM = (246, 234, 205)
PAPER = (255, 248, 226)
ORANGE = (255, 107, 44)
AMBER = (255, 176, 32)
RED = (232, 59, 59)
TEAL = (18, 168, 160)
CYAN = (94, 234, 255)
STEEL = (58, 74, 116)

buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if y < 0 or y >= H or x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(y * SS, (y + h) * SS):
        span(yy, x * SS, (x + w) * SS - 1, c)


def disc(cx, cy, r, c):
    for yy in range((cy - r) * SS, (cy + r) * SS):
        dy = (yy + 0.5) / SS - cy
        if abs(dy) >= r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS) - 1, c)


def ring(cx, cy, r_out, r_in, c):
    for yy in range((cy - r_out) * SS, (cy + r_out) * SS):
        dy = (yy + 0.5) / SS - cy
        if abs(dy) >= r_out:
            continue
        dxo = math.sqrt(r_out * r_out - dy * dy)
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in * r_in - dy * dy)
            span(yy, int((cx - dxo) * SS), int((cx - dxi) * SS) - 1, c)
            span(yy, int((cx + dxi) * SS), int((cx + dxo) * SS) - 1, c)
        else:
            span(yy, int((cx - dxo) * SS), int((cx + dxo) * SS) - 1, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range((cy - ry) * SS, (cy + ry) * SS):
        dy = (yy + 0.5) / SS - cy
        if abs(dy) >= ry:
            continue
        dx = rx * math.sqrt(1 - (dy / ry) ** 2)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS) - 1, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        disc(cx, cy, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(min(ys) * SS, max(ys) * SS):
        y = (yy + 0.5) / SS
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * SS), int(xs[i + 1] * SS) - 1, c)


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1) * 2
    for i in range(steps + 1):
        t = i / steps
        disc(round(x1 + (x2 - x1) * t), round(y1 + (y2 - y1) * t), w // 2, c)


def clip_disc(cx, cy, r, draw):
    """Run draw(), then restore everything outside the disc from a snapshot."""
    snap = bytes(buf)
    draw()
    for yy in range(H):
        dy = (yy + 0.5) / SS - cy
        if abs(dy) >= r:
            i = yy * W * 3
            buf[i:i + W * 3] = snap[i:i + W * 3]
        else:
            dx = math.sqrt(r * r - dy * dy)
            lo, hi = int((cx - dx) * SS), int((cx + dx) * SS)
            i = yy * W * 3
            buf[i:i + lo * 3] = snap[i:i + lo * 3]
            buf[i + hi * 3:i + W * 3] = snap[i + hi * 3:i + W * 3]


# --- 5x7 block font (only the glyphs this patch needs, plus a few spare) ---
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    " ": ["00000"] * 7,
}


def text_width(s, scale, tracking):
    return len(s) * (5 * scale + tracking) - tracking


def draw_text(s, cx, y, scale, c, tracking=None):
    if tracking is None:
        tracking = scale * 2
    x = cx - text_width(s, scale, tracking) // 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y + row * scale, scale, scale, c)
        x += 5 * scale + tracking


def star(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
          (cx + r // 4, cy + r // 4), (cx, cy + r), (cx - r // 4, cy + r // 4),
          (cx - r, cy), (cx - r // 4, cy - r // 4)], c)


def draw():
    # ground: deep navy with a faint halftone dot field in the corners
    rect(0, 0, 1024, 1024, NAVY)
    for gy in range(28, 1024, 44):
        for gx in range(28, 1024, 44):
            if math.hypot(gx - 512, gy - 512) > 492:
                disc(gx, gy, 4, NAVY2)

    # --- the patch itself: cream merrowed edge, orange ring, navy field ---
    disc(512, 512, 486, CREAM)
    disc(512, 512, 462, ORANGE)
    disc(512, 512, 438, NAVY)
    ring(512, 512, 486, 478, INK)
    # stitch dashes around the cream edge
    for k in range(72):
        a = k * math.tau / 72
        if k % 2 == 0:
            disc(round(512 + 474 * math.cos(a)), round(512 + 474 * math.sin(a)), 5, NAVY)

    def inside():
        # retro striped sun halo behind the operator
        bands = [AMBER, ORANGE, AMBER, ORANGE, RED, ORANGE]
        for i, col in enumerate(bands):
            y0 = 252 + i * 52
            # horizontal slice of a disc centred (512, 470) r=252
            for yy in range(y0, y0 + 40):
                dy = yy - 470
                if abs(dy) < 252:
                    dx = int(math.sqrt(252 * 252 - dy * dy))
                    rect(512 - dx, yy, 2 * dx, 1, col)
        # crescent moon, upper left
        disc(258, 300, 62, CREAM)
        disc(286, 282, 54, NAVY)
        # ringed planet, upper right
        disc(776, 292, 34, TEAL)
        disc(764, 280, 12, CYAN)
        thick_line(716, 322, 836, 262, 10, CREAM)
        # stars
        for sx, sy, sr in [(212, 452, 16), (828, 470, 18), (300, 640, 12),
                           (742, 640, 13), (196, 600, 10), (852, 596, 11),
                           (356, 232, 12), (672, 218, 11)]:
            star(sx, sy, sr, PAPER)
        # orbit swoosh sweeping behind the shoulders
        for k in range(181):
            a = math.radians(195 + k * 0.83)
            x = 512 + 372 * math.cos(a)
            y = 560 + 150 * math.sin(a)
            disc(round(x), round(y), 7, CYAN)
        disc(150, 560, 15, AMBER)   # satellite bead on the orbit

        # --- torso: teal flight jacket with orange chest panel ---
        poly([(392, 648), (632, 648), (688, 884), (336, 884)], TEAL)
        poly([(392, 648), (632, 648), (688, 884), (336, 884)], TEAL)
        rrect(448, 690, 128, 150, 18, NAVY)          # chest console
        ring(512, 738, 34, 24, AMBER)                # gauge
        thick_line(512, 738, 534, 716, 8, RED)       # needle
        disc(512, 738, 7, CREAM)
        for i, col in enumerate((RED, AMBER, CYAN)):  # console buttons
            disc(478 + i * 34, 806, 11, col)
        thick_line(430, 660, 386, 860, 14, ORANGE)   # jacket seams
        thick_line(594, 660, 638, 860, 14, ORANGE)
        # collar
        poly([(452, 636), (572, 636), (512, 692)], ORANGE)

        # --- arms: left waves, right holds the night-shift mug ---
        thick_line(404, 676, 306, 560, 52, TEAL)
        thick_line(306, 560, 282, 446, 46, TEAL)
        disc(282, 430, 34, CREAM)                    # waving glove
        for fx, fy in [(252, 392), (282, 384), (312, 392)]:
            thick_line(282, 424, fx, fy, 18, CREAM)
        thick_line(620, 676, 716, 764, 52, TEAL)
        disc(724, 772, 32, CREAM)                    # mug hand
        rrect(706, 700, 86, 92, 12, ORANGE)          # mug
        ring(806, 746, 26, 14, ORANGE)               # handle
        rect(706, 700, 86, 16, CREAM)                # coffee foam line
        star(749, 752, 18, NAVY)                     # mug emblem
        for sx in (730, 762):                        # steam curls
            for k in range(26):
                disc(sx + round(10 * math.sin(k / 4.2)), 686 - k * 3, 5, CYAN)

        # --- head: cream helmet, dark visor, glowing eyes ---
        rect(486, 600, 52, 52, STEEL)                # neck
        disc(338, 500, 44, ORANGE)                   # ear caps
        disc(686, 500, 44, ORANGE)
        disc(338, 500, 20, NAVY)
        disc(686, 500, 20, NAVY)
        rrect(362, 336, 300, 292, 92, CREAM)         # helmet shell
        rrect(362, 336, 300, 292, 92, CREAM)
        ring(512, 482, 0, 0, CREAM)
        # helmet stripe + rivets
        rect(488, 336, 48, 44, ORANGE)
        for rx in (404, 620):
            disc(rx, 392, 9, STEEL)
        # antenna with beacon
        thick_line(612, 356, 668, 252, 12, STEEL)
        disc(672, 244, 20, RED)
        disc(665, 237, 7, PAPER)
        ring(672, 244, 34, 28, AMBER)
        # visor
        rrect(398, 416, 228, 150, 64, INK)
        rrect(398, 416, 228, 150, 64, INK)
        # eyes: two bright cyan ovals, wide awake
        ellipse(462, 478, 24, 34, CYAN)
        ellipse(562, 478, 24, 34, CYAN)
        disc(470, 464, 8, PAPER)
        disc(570, 464, 8, PAPER)
        # mouth grille
        for i in range(4):
            rrect(472 + i * 22, 534, 12, 22, 6, TEAL)
        # cheek lights
        disc(420, 590, 10, AMBER)
        disc(604, 590, 10, AMBER)

    clip_disc(512, 512, 438, inside)

    # --- lettering: straight, bold, high contrast ---
    draw_text("NIGHT SHIFT", 512, 166, 8, PAPER, tracking=10)
    # small stars flanking the title
    star(196, 194, 15, AMBER)
    star(828, 194, 15, AMBER)
    # bottom ribbon
    poly([(196, 828), (828, 828), (788, 926), (236, 926)], ORANGE)
    poly([(196, 828), (828, 828), (788, 926), (236, 926)], ORANGE)
    draw_text("OPERATOR", 512, 848, 10, NAVY, tracking=16)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            i = ((2 * y) * W + 2 * x) * 3
            j = (y * 1024 + x) * 3
            for ch in range(3):
                out[j + ch] = (buf[i + ch] + buf[i + 3 + ch] +
                               buf[i + W * 3 + ch] + buf[i + W * 3 + 3 + ch]) // 4
    return out


def write_png(path, pixels):
    raw = b"".join(b"\x00" + bytes(pixels[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    pixels = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else ".")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    size = write_png(out, pixels)
    print(f"wrote {out}: 1024x1024, {size} bytes")


if __name__ == "__main__":
    main()
