#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty Christmas dog, drawn with pure stdlib.

Writes /output/entry.png (1024x1024).  No third-party packages: the PNG
encoder below uses only zlib/struct, and every shape is rasterised by hand
into an RGB bytearray so the grading image needs nothing extra.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)

# palette ---------------------------------------------------------------
INK    = (62, 36, 28)      # warm dark-brown outline
CREAM  = (253, 243, 214)
WALL   = (255, 231, 199)
FLOOR  = (176, 106, 62)
FLOOR2 = (150, 86, 48)
GOLD   = (232, 164, 76)    # dog coat
GOLD_D = (196, 122, 48)
MUZZLE = (255, 226, 170)
GREEN  = (36, 122, 72)     # sweater / tree
GREEN_D= (24, 92, 54)
GREEN_L= (62, 160, 96)
RED    = (205, 32, 44)     # cranberry sauce
RED_D  = (158, 18, 34)
PINK   = (244, 140, 150)
YELLOW = (250, 199, 60)
WHITE  = (255, 253, 248)
GREY   = (128, 134, 150)   # cat
GREY_D = (92, 98, 116)
BROWN  = (122, 72, 40)     # turkey
BROWN_D= (94, 52, 28)
SKY    = (178, 216, 240)

def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)

def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row

def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y, c)

def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)

def disc_outline(cx, cy, rx, ry, fill, line=INK, w=8):
    ellipse(cx, cy, rx, ry, line)
    ellipse(cx, cy, rx - w, ry - w, fill)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not 0 <= y < H:
            continue
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], y, xs[i + 1], y, c)

def poly_outline(pts, fill, line=INK, w=8):
    # shrink-toward-centroid trick gives a chunky cartoon outline
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    poly(pts, line)
    inner = []
    for x, y in pts:
        d = math.hypot(x - cx, y - cy) or 1
        inner.append((x - (x - cx) / d * w, y - (y - cy) / d * w))
    poly(inner, fill)

def line(x1, y1, x2, y2, c, w=8):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)

def arc(cx, cy, rx, ry, a0, a1, c, w=8):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], c, w)
        prev = p

# 5x7 bitmap font (only the glyphs the picture needs) -------------------
FONT = {
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'C': ["01110","10001","10000","10000","10000","10001","01110"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'W': ["10001","10001","10001","10101","10101","11011","10001"],
    '.': ["00000","00000","00000","00000","00000","01100","01100"],
    ' ': ["00000"] * 7,
}

def text(s, cx, cy, scale, c=INK):
    width = len(s) * 6 * scale - scale
    x = cx - width // 2
    y = cy - 7 * scale // 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, y + gy * scale,
                         x + gx * scale + scale - 1, y + gy * scale + scale - 1, c)
        x += 6 * scale
    return width

# scene -----------------------------------------------------------------
def room():
    rect(0, 0, W - 1, 760, WALL)
    rect(0, 760, W - 1, H - 1, FLOOR)
    for y in range(790, H, 58):                      # floorboards
        rect(0, y, W - 1, y + 5, FLOOR2)
    rect(0, 748, W - 1, 764, INK)
    # bunting garland across the top
    for i in range(13):
        x = 30 + i * 80
        y = 26 + int(26 * math.sin(i / 12 * math.pi))
        line(x - 40, y - 18, x + 40, y - 18, GREEN_D, 6)
        poly_outline([(x - 24, y - 16), (x + 24, y - 16), (x, y + 34)],
                     [RED, YELLOW, GREEN_L][i % 3], INK, 5)
    # rug under the crime scene
    disc_outline(500, 930, 430, 78, (176, 44, 54), INK, 7)
    ellipse(500, 930, 360, 56, (205, 76, 80))

def tree_and_cat():
    # Christmas tree, right side
    rect(872, 700, 922, 800, BROWN_D)
    for (cy, rx, ry) in [(640, 165, 150), (500, 140, 140), (370, 112, 130), (255, 82, 110)]:
        disc_outline(897, cy, rx, ry, GREEN, INK, 8)
        ellipse(897 - rx // 3, cy - ry // 3, rx // 3, ry // 4, GREEN_L)
    for (x, y, c) in [(830, 300, RED), (955, 350, YELLOW), (845, 470, YELLOW),
                      (965, 540, RED), (820, 620, (90, 170, 255)), (975, 680, YELLOW),
                      (900, 205, RED), (790, 540, RED)]:
        disc_outline(x, y, 17, 17, c, INK, 5)
        circle(x - 5, y - 5, 5, WHITE)
    # star
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 46 if i % 2 == 0 else 19
        star.append((897 + r * math.cos(a), 118 + r * math.sin(a)))
    poly_outline(star, YELLOW, INK, 6)

def cat():
    # unimpressed cat perched on a branch, pointing at the dog
    line(800, 452, 730, 452, BROWN_D, 16)            # branch
    disc_outline(800, 398, 58, 62, GREY, INK, 7)     # body
    ellipse(806, 420, 34, 36, (196, 202, 216))       # pale belly
    for dy in (-18, 0, 18):
        line(768, 386 + dy, 792, 390 + dy, GREY_D, 7)  # tabby stripes
    disc_outline(800, 318, 52, 48, GREY, INK, 7)     # head
    poly_outline([(762, 292), (752, 238), (792, 272)], GREY, INK, 6)
    poly_outline([(838, 292), (850, 238), (808, 272)], GREY, INK, 6)
    poly([(766, 284), (761, 256), (784, 274)], PINK)
    poly([(834, 284), (840, 256), (816, 274)], PINK)
    # half-lidded eyes, flat mouth: deeply unimpressed
    disc_outline(780, 322, 15, 13, WHITE, INK, 4)
    disc_outline(822, 322, 15, 13, WHITE, INK, 4)
    rect(763, 306, 797, 320, GREY)
    rect(805, 306, 839, 320, GREY)
    circle(776, 326, 6, INK)
    circle(818, 326, 6, INK)
    poly([(793, 340), (807, 340), (800, 350)], PINK)
    line(786, 362, 814, 362, INK, 6)
    for dy in (-8, 0, 8):                            # whiskers
        line(748, 344 + dy, 712, 340 + dy * 2, INK, 4)
        line(852, 344 + dy, 886, 340 + dy * 2, INK, 4)
    # pointing paw aimed down at the dog (not poking its eye)
    line(758, 408, 690, 444, GREY_D, 36)
    line(758, 408, 690, 444, GREY, 26)
    disc_outline(682, 448, 27, 23, GREY, INK, 6)
    line(658, 454, 630, 464, GREY_D, 18)             # accusing toe
    line(658, 454, 630, 464, GREY, 12)
    circle(628, 465, 9, GREY)
    arc(856, 440, 46, 60, -60, 130, GREY_D, 20)     # tail curling round
    arc(856, 440, 46, 60, -60, 130, GREY, 12)

def ruined_table():
    # tilted dinner table, far left, cloth sliding off
    poly_outline([(8, 560), (268, 500), (292, 548), (30, 618)], WHITE, INK, 8)
    poly([(30, 606), (150, 578), (140, 700), (52, 726)], (240, 232, 214))  # sliding cloth
    line(52, 726, 140, 700, INK, 7)
    line(70, 612, 52, 800, BROWN_D, 20)              # legs, one kicked out
    line(238, 560, 300, 790, BROWN_D, 20)
    line(238, 560, 300, 790, BROWN, 10)
    # gravy boat mid-slide, pouring, clear of the raised paw
    disc_outline(104, 500, 52, 26, (90, 150, 220), INK, 6)
    ellipse(104, 492, 38, 14, BROWN)
    line(148, 508, 196, 576, BROWN, 13)
    ellipse(202, 594, 32, 15, BROWN)
    # plates + a tipped candle
    disc_outline(96, 548, 46, 16, WHITE, INK, 6)
    ellipse(96, 546, 30, 9, (220, 226, 235))
    line(150, 528, 196, 540, RED, 16)
    ellipse(206, 542, 16, 10, YELLOW)

def floor_mess():
    # upside-down turkey, legs in the air, clear of the dog
    disc_outline(168, 898, 112, 68, BROWN, INK, 8)
    ellipse(138, 872, 54, 28, (160, 98, 54))
    for (x, tilt) in [(116, -36), (218, 30)]:        # drumsticks up
        line(x, 848, x + tilt, 762, BROWN_D, 34)
        line(x, 848, x + tilt, 762, BROWN, 22)
        disc_outline(x + tilt, 750, 20, 26, CREAM, INK, 6)
    ellipse(168, 936, 66, 18, RED_D)                 # sauce pool under it
    ellipse(272, 950, 42, 13, RED)
    # Christmas pudding, splatted, right of the dog
    disc_outline(806, 934, 70, 42, (84, 48, 34), INK, 7)
    ellipse(806, 908, 50, 22, WHITE)                 # icing
    circle(784, 900, 12, RED)
    circle(822, 896, 12, RED)
    line(806, 892, 830, 860, GREEN_D, 8)             # holly sprig
    ellipse(838, 856, 20, 10, GREEN)
    # scattered peas, plate shards, sprouts
    peas = [(120, 968), (392, 962), (452, 906), (560, 966), (640, 878),
            (806, 962), (880, 906), (946, 968), (420, 848), (612, 936)]
    for x, y in peas:
        disc_outline(x, y, 13, 13, (86, 176, 74), INK, 4)
    for pts in [[(420, 976), (478, 952), (486, 986)],
                [(820, 862), (878, 844), (884, 880)],
                [(96, 872), (140, 852), (148, 884)]]:
        poly_outline(pts, WHITE, INK, 5)
    # red paw-print trail from the turkey to the dog
    for (x, y, s) in [(300, 972, 1.0), (716, 978, 0.95), (368, 916, 1.0), (428, 884, 0.92)]:
        ellipse(x, y, 20 * s, 16 * s, RED)
        for dx in (-20, -7, 7, 20):
            circle(x + dx * s, y - 24 * s, 7 * s, RED)

def dog():
    cx = 500
    # tail wagging guiltily behind, left, kept small and low
    arc(300, 880, 70, 84, 130, 290, GOLD_D, 38)
    arc(300, 880, 70, 84, 130, 290, GOLD, 25)
    # hidden drumstick behind its back, right -- plainly visible
    disc_outline(756, 636, 62, 84, BROWN, INK, 8)    # big meat end
    ellipse(736, 604, 34, 40, (170, 106, 58))
    line(782, 580, 822, 528, CREAM, 26)              # bone sticking out
    disc_outline(828, 520, 22, 26, CREAM, INK, 6)
    disc_outline(802, 506, 18, 22, CREAM, INK, 6)
    # body in a green Christmas sweater
    disc_outline(cx, 742, 212, 218, GREEN, INK, 9)
    ellipse(cx, 800, 140, 130, GREEN_L)
    for y in (640, 700, 760, 820):                   # sweater stripes
        arc(cx, y - 60, 196, 120, 25, 155, RED, 13)
    # Christmas tree motif on the sweater
    poly_outline([(cx, 668), (cx - 52, 756), (cx + 52, 756)], (18, 84, 48), INK, 5)
    poly_outline([(cx, 712), (cx - 64, 812), (cx + 64, 812)], (18, 84, 48), INK, 5)
    circle(cx, 660, 13, YELLOW)
    for x, y in [(cx - 26, 742), (cx + 28, 776), (cx - 12, 792)]:
        circle(x, y, 9, RED)
    arc(cx, 742, 200, 206, 38, 142, RED_D, 26)       # sweater hem follows body
    # feet poking out, one in a puddle of sauce
    disc_outline(392, 962, 66, 30, GOLD, INK, 8)
    disc_outline(618, 962, 66, 30, GOLD, INK, 8)
    for fx in (392, 618):
        for dx in (-26, 0, 26):
            line(fx + dx, 940, fx + dx, 962, INK, 6)
    ellipse(618, 972, 78, 18, RED)
    # raised shrug paw (viewer left), dripping cranberry sauce
    line(330, 690, 216, 560, GOLD_D, 78)
    line(330, 690, 216, 560, GOLD, 60)
    line(330, 690, 262, 612, GREEN_D, 84)            # sleeve
    line(330, 690, 262, 612, GREEN, 66)
    disc_outline(198, 532, 62, 58, GOLD, INK, 8)     # paw
    for dx in (-38, -13, 13, 38):                    # toe beans, sauce-red
        disc_outline(198 + dx, 492, 17, 21, RED, INK, 5)
    disc_outline(198, 544, 30, 24, RED, INK, 5)      # main pad, red
    line(176, 584, 176, 640, RED, 11)                # drips
    circle(176, 652, 10, RED)
    line(224, 580, 224, 622, RED, 9)
    circle(224, 632, 8, RED)
    # other arm tucked behind its back (holding the drumstick)
    line(672, 716, 726, 664, GOLD_D, 62)
    line(672, 716, 726, 664, GOLD, 46)
    disc_outline(730, 660, 34, 30, GOLD, INK, 7)

def dog_head():
    cx, cy = 500, 392
    # ears flattened flat against the head, guilty style
    disc_outline(318, 452, 66, 150, GOLD_D, INK, 8)
    disc_outline(682, 452, 66, 150, GOLD_D, INK, 8)
    ellipse(330, 470, 34, 104, (172, 102, 40))
    ellipse(670, 470, 34, 104, (172, 102, 40))
    # huge head
    disc_outline(cx, cy, 196, 182, GOLD, INK, 9)
    ellipse(cx - 70, cy - 92, 86, 52, (244, 190, 104))
    # paper cracker crown, askew
    crown = [(cx - 118, 238), (cx - 118, 158), (cx - 72, 208), (cx - 38, 138),
             (cx, 196), (cx + 42, 128), (cx + 78, 200), (cx + 122, 150),
             (cx + 122, 230)]
    poly_outline(crown, YELLOW, INK, 7)
    for x, y in [(cx - 70, 208), (cx, 216), (cx + 72, 206)]:
        circle(x, y, 10, RED)
    # brows raised high in the middle: pure fake innocence
    arc(428, 330, 52, 34, 195, 345, INK, 13)
    arc(572, 330, 52, 34, 195, 345, INK, 13)
    # big eyes, pupils rolled sideways toward the cat
    disc_outline(428, 386, 48, 54, WHITE, INK, 7)
    disc_outline(572, 386, 48, 54, WHITE, INK, 7)
    circle(458, 372, 21, INK)
    circle(602, 372, 21, INK)
    circle(466, 364, 7, WHITE)
    circle(610, 364, 7, WHITE)
    # muzzle with cranberry sauce all over it
    disc_outline(cx, 500, 112, 78, MUZZLE, INK, 8)
    ellipse(cx - 62, 522, 40, 26, RED)
    ellipse(cx + 58, 536, 46, 28, RED)
    ellipse(cx + 6, 556, 52, 20, RED_D)
    line(cx - 88, 536, cx - 88, 586, RED, 12)
    circle(cx - 88, 598, 10, RED)
    # nose
    disc_outline(cx, 462, 44, 32, INK, INK, 4)
    ellipse(cx - 14, 452, 15, 9, (120, 110, 110))
    # wobbly innocent grin, one tooth showing
    arc(cx, 486, 66, 52, 18, 162, INK, 10)
    poly_outline([(cx + 18, 530), (cx + 48, 524), (cx + 40, 556), (cx + 24, 554)],
                 WHITE, INK, 5)
    # sauce splatter on the cheek + a pea stuck to the forehead
    for x, y, r in [(352, 472, 13), (330, 508, 9), (650, 452, 11), (636, 496, 8)]:
        circle(x, y, r, RED)
    disc_outline(612, 286, 16, 16, (86, 176, 74), INK, 5)
    # blush of shame
    ellipse(360, 516, 30, 16, PINK)
    ellipse(642, 516, 30, 16, PINK)

def speech():
    # bubble top-left, small tail toward the dog (head drawn over its tip)
    poly_outline([(300, 238), (408, 352), (356, 224)], WHITE, INK, 7)
    disc_outline(214, 162, 204, 98, WHITE, INK, 8)
    text("IT WAS", 214, 128, 7)
    text("THE CAT.", 214, 190, 7)

def save_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)

def main():
    room()
    tree_and_cat()
    ruined_table()
    floor_mess()
    speech()
    dog()
    dog_head()
    cat()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    size = save_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")

if __name__ == "__main__":
    main()
