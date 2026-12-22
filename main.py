#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Draws one square, storybook-style picture with PIL: a prim orange tabby
sitting bolt upright beside a freshly tipped coffee mug, eyes wide and
pointedly looking the other way, while a trail of coffee paw prints leads
straight from the spill to its own stained paw.  Rendered at 2x and
downscaled to a clean 1024x1024 PNG.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2                      # supersample factor
W = 1024 * SS               # working canvas edge


def s(v):
    return int(round(v * SS))


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(seq):
    return [(s(x), s(y)) for x, y in seq]


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
CREAM = (250, 238, 214)
WALL_TOP = (246, 226, 190)
WALL_BOT = (238, 205, 164)
SAGE = (150, 176, 148)
WOOD = (166, 110, 66)
WOOD_D = (128, 80, 45)
WOOD_L = (196, 140, 88)
FUR = (238, 150, 62)        # orange tabby
FUR_D = (205, 108, 38)
FUR_DD = (170, 82, 28)
FUR_L = (252, 196, 124)
BELLY = (253, 236, 205)
PINK = (244, 150, 150)
INK = (58, 38, 28)
TEAL = (38, 128, 140)
TEAL_D = (26, 96, 108)
TEAL_L = (92, 178, 188)
COFFEE = (96, 54, 28)
COFFEE_D = (66, 34, 16)
COFFEE_L = (150, 92, 50)


def gradient(img, top, bottom, y0=0, y1=1024):
    d = ImageDraw.Draw(img)
    for y in range(y0, y1):
        d.line([(0, s(y)), (W, s(y + 1))], fill=lerp(top, bottom, (y - y0) / max(1, y1 - y0)), width=SS + 1)


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def thick_line(d, seq, fill, width):
    """Polyline with round joints and caps, in design coordinates."""
    p = pts(seq)
    d.line(p, fill=fill, width=s(width), joint="curve")
    r = s(width) / 2
    for x, y in (p[0], p[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def blob(cx, cy, rx, ry, wobble, phase=0.0, n=90):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + wobble * math.sin(3 * a + phase) + 0.6 * wobble * math.sin(5 * a + phase * 2)
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return out


def soft_shadow(img, cx, cy, rx, ry, alpha=90):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=(60, 32, 14, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(s(14))))


# ---------------------------------------------------------------- backdrop
def backdrop(img):
    gradient(img, WALL_TOP, WALL_BOT, 0, 648)
    d = ImageDraw.Draw(img, "RGBA")

    # faint wallpaper dots
    for gy in range(36, 640, 72):
        for gx in range(36 + (gy // 72 % 2) * 36, 1024, 72):
            d.ellipse(box(gx - 4, gy - 4, gx + 4, gy + 4), fill=(255, 250, 235, 70))

    # window, upper right, with morning light
    d.rounded_rectangle(box(700, 64, 956, 372), radius=s(18), fill=(255, 252, 244), outline=(196, 158, 110), width=s(8))
    d.rounded_rectangle(box(722, 86, 934, 350), radius=s(12), fill=(186, 222, 232))
    d.ellipse(box(820, 104, 912, 196), fill=(255, 224, 130))          # sun
    d.ellipse(box(740, 250, 850, 306), fill=(244, 250, 252))          # clouds
    d.ellipse(box(806, 228, 930, 292), fill=(244, 250, 252))
    d.polygon(pts([(722, 350), (800, 292), (872, 350)]), fill=(150, 188, 150))
    d.polygon(pts([(826, 350), (902, 300), (934, 350)]), fill=(128, 172, 134))
    d.line(pts([(828, 86), (828, 350)]), fill=(255, 252, 244), width=s(12))
    d.line(pts([(722, 218), (934, 218)]), fill=(255, 252, 244), width=s(12))
    d.rounded_rectangle(box(688, 362, 968, 388), radius=s(8), fill=(214, 176, 128))
    # little plant on the sill
    d.polygon(pts([(726, 362), (734, 322), (772, 322), (780, 362)]), fill=(196, 102, 66))
    for dx, dy in [(-16, -34), (0, -46), (16, -34), (-26, -18), (26, -18)]:
        d.ellipse(box(753 + dx - 15, 322 + dy - 12, 753 + dx + 15, 322 + dy + 12), fill=SAGE)

    # crooked picture frame (something in this kitchen has been disturbed)
    frame = Image.new("RGBA", (s(300), s(240)), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([s(6), s(6), s(294), s(234)], radius=s(10), fill=(146, 96, 54))
    fd.rectangle([s(26), s(26), s(274), s(214)], fill=(214, 234, 238))
    # a fish, blissfully unaware
    fd.ellipse([s(80), s(92), s(205), s(158)], fill=(240, 140, 70))
    fd.polygon([(s(198), s(125)), (s(248), s(94)), (s(248), s(156))], fill=(224, 112, 48))
    fd.ellipse([s(102), s(112), s(120), s(130)], fill=INK)
    for bx, by in [(70, 70), (52, 96), (238, 66)]:
        fd.ellipse([s(bx - 9), s(by - 9), s(bx + 9), s(by + 9)], outline=(120, 180, 200), width=s(3))
    frame = frame.resize((s(255), s(204)), Image.LANCZOS)
    img.alpha_composite(frame.rotate(7, resample=Image.BICUBIC, expand=True), (s(462), s(22)))

    # hanging pans / utensils, far left edge
    for x, r in [(64, 34), (140, 26)]:
        d.line(pts([(x, 0), (x, 120)]), fill=(120, 92, 64), width=s(5))
        d.ellipse(box(x - r, 120, x + r, 120 + 2 * r), fill=(176, 182, 188), outline=(128, 134, 142), width=s(5))
        d.ellipse(box(x - r + 12, 132, x + r - 12, 120 + 2 * r - 12), fill=(198, 204, 210))

    # tabletop
    gradient(img, WOOD_L, WOOD_D, 648, 1024)
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(box(0, 648, 1024, 668), fill=(222, 170, 112))
    for i, y in enumerate([724, 812, 908]):
        d.line(pts([(0, y), (1024, y - 14)]), fill=(110, 68, 36, 160), width=s(4))
    for x, y, ln in [(120, 780, 180), (560, 760, 220), (240, 880, 260), (700, 950, 200), (60, 970, 170)]:
        d.line(pts([(x, y), (x + ln, y - 6)]), fill=(140, 92, 52, 120), width=s(3))
    # pool of window light on the table
    light = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(light)
    ld.polygon(pts([(560, 648), (1024, 648), (1024, 1024), (760, 1024)]), fill=(255, 236, 190, 52))
    img.alpha_composite(light.filter(ImageFilter.GaussianBlur(s(30))))


# ---------------------------------------------------------------- the spill
def paw_print(img, cx, cy, size, angle, alpha=200):
    layer = Image.new("RGBA", (s(120), s(120)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = COFFEE + (alpha,)
    d.ellipse([s(38), s(58), s(82), s(96)], fill=col)                 # pad
    for x, y in [(30, 44), (50, 30), (72, 30), (90, 46)]:            # toes
        d.ellipse([s(x - 11), s(y - 14), s(x + 11), s(y + 14)], fill=col)
    layer = layer.resize((s(size), s(size)), Image.LANCZOS)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(layer, (s(cx) - layer.width // 2, s(cy) - layer.height // 2))


def spill(img):
    d = ImageDraw.Draw(img, "RGBA")
    # main puddle, spreading toward the viewer
    d.polygon(pts(blob(748, 918, 252, 74, 0.10, 1.2)), fill=COFFEE_D + (255,))
    d.polygon(pts(blob(742, 910, 232, 62, 0.10, 1.2)), fill=COFFEE + (255,))
    d.polygon(pts(blob(716, 898, 168, 40, 0.12, 2.4)), fill=COFFEE_L + (160,))
    # glossy streaks
    for seq, wd in [([(596, 896), (700, 884), (812, 892)], 9),
                    ([(650, 934), (760, 926), (880, 934)], 7)]:
        thick_line(d, seq, (255, 226, 188, 110), wd)
    # runnels and droplets flung outward
    for cx, cy, r in [(512, 902, 15), (478, 928, 10), (968, 872, 12), (930, 952, 9),
                      (566, 958, 11), (1002, 922, 8), (660, 838, 8), (884, 830, 7)]:
        d.ellipse(box(cx - r, cy - r * 0.62, cx + r, cy + r * 0.62), fill=COFFEE)
    for seq in [[(560, 888), (516, 896)], [(918, 884), (962, 874)], [(700, 856), (688, 832)]]:
        thick_line(d, seq, COFFEE, 7)
    # (the paw-print evidence trail is stamped last, in main, over the tail)


def steam(img, cx, cy, scale=1.0):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))   # composite so alpha blends
    d = ImageDraw.Draw(layer)
    for off, ph in [(-26, 0.0), (8, 1.6), (40, 3.1)]:
        seq = []
        for i in range(31):
            t = i / 30
            seq.append((cx + off * scale + 16 * scale * math.sin(ph + t * 4.2),
                        cy - t * 118 * scale))
        thick_line(d, seq, (255, 252, 246, 110), 8 * scale)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(s(3))))


# ---------------------------------------------------------------- the mug
def mug(img):
    """Teal mug drawn upright on its own layer, then tipped onto its side."""
    layer = Image.new("RGBA", (s(460), s(460)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    # handle (behind body, on the right): a full loop so it stays attached
    d.ellipse([s(286), s(146), s(442), s(334)], outline=TEAL_D, width=s(36))
    d.ellipse([s(286), s(146), s(442), s(334)], outline=TEAL, width=s(24))
    # body
    d.polygon(pts([(92, 108), (330, 108), (312, 384), (110, 384)]), fill=TEAL)
    d.polygon(pts([(92, 108), (150, 108), (142, 384), (110, 384)]), fill=TEAL_L)   # lit side
    d.polygon(pts([(282, 108), (330, 108), (312, 384), (272, 384)]), fill=TEAL_D)  # shade
    d.rounded_rectangle(box(104, 356, 318, 392), radius=s(14), fill=TEAL_D)         # foot
    # cream band with a paw emblem
    d.polygon(pts([(99, 196), (323, 196), (318, 300), (104, 300)]), fill=CREAM)
    d.ellipse(box(182, 244, 240, 284), fill=TEAL)
    for x, y in [(178, 228), (202, 216), (228, 216), (248, 230)]:
        d.ellipse(box(x - 11, y - 14, x + 11, y + 14), fill=TEAL)
    # rim and the coffee still sloshing inside
    d.ellipse(box(84, 78, 338, 140), fill=(252, 246, 232))
    d.ellipse(box(102, 88, 320, 132), fill=COFFEE)
    d.ellipse(box(128, 94, 238, 118), fill=COFFEE_L)
    d.arc(box(84, 78, 338, 140), start=8, end=172, fill=TEAL_D, width=s(7))
    # tip it over: mouth swings down-left, handle ends up in the air
    tipped = layer.rotate(104, resample=Image.BICUBIC, expand=True)
    tipped = tipped.resize((int(tipped.width * 0.80), int(tipped.height * 0.80)), Image.LANCZOS)
    img.alpha_composite(tipped, (s(578), s(528)))
    # last drips escaping the mouth
    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy, r in [(656, 838, 9), (634, 868, 7), (682, 862, 6)]:
        d.ellipse(box(cx - r, cy - r * 1.35, cx + r, cy + r * 1.35), fill=COFFEE)


# ---------------------------------------------------------------- the cat
def cat(img):
    d = ImageDraw.Draw(img, "RGBA")
    cx = 386  # cat centre line

    # tail, curled primly around the front, striped, tip lifted in disdain
    tail = (bezier((548, 826), (640, 872), (612, 936), (512, 946)) +
            bezier((512, 946), (428, 954), (356, 946), (318, 922)))
    thick_line(d, tail, FUR_D, 54)
    thick_line(d, tail, FUR, 42)
    for i in range(2, len(tail) - 4, 7):                              # tail rings
        x, y = tail[i]
        d.line(pts([(x - 4, y - 20), (x + 4, y + 20)]), fill=FUR_DD, width=s(11))
    thick_line(d, tail[-6:], BELLY, 40)                              # cream tip

    # haunches and pear-shaped body
    d.ellipse(box(196, 668, 356, 912), fill=FUR)
    d.ellipse(box(424, 668, 584, 912), fill=FUR)
    body = (bezier((cx, 452), (528, 470), (574, 640), (566, 800)) +
            bezier((566, 800), (560, 902), (482, 934), (cx, 934)) +
            bezier((cx, 934), (290, 934), (212, 902), (206, 800)) +
            bezier((206, 800), (198, 640), (244, 470), (cx, 452)))
    d.polygon(pts(body), fill=FUR)
    # side shading + tabby flank stripes
    d.polygon(pts(bezier((500, 520), (566, 640), (566, 800), (520, 900)) +
                  bezier((520, 900), (548, 760), (530, 600), (500, 520))), fill=FUR_D + (120,))
    for y in (612, 668, 724):
        thick_line(d, [(232, y), (282, y + 14)], FUR_D, 13)
        thick_line(d, [(540, y), (490, y + 14)], FUR_D, 13)
    # cream chest bib
    bib = (bezier((cx, 512), (452, 560), (466, 716), (448, 836)) +
           bezier((448, 836), (436, 902), (416, 922), (cx, 922)) +
           bezier((cx, 922), (356, 922), (336, 902), (324, 836)) +
           bezier((324, 836), (306, 716), (320, 560), (cx, 512)))
    d.polygon(pts(bib), fill=BELLY)

    # front legs held together like a statue of innocence
    for x0 in (326, 398):
        d.rounded_rectangle(box(x0, 668, x0 + 52, 904), radius=s(24), fill=FUR_L)
        d.rounded_rectangle(box(x0, 668, x0 + 18, 904), radius=s(9), fill=FUR)
        d.ellipse(box(x0 - 8, 884, x0 + 60, 932), fill=BELLY)        # paw
        for tx in (x0 + 12, x0 + 28, x0 + 44):                        # toes
            d.line(pts([(tx, 902), (tx, 920)]), fill=(214, 170, 140), width=s(4))
    # ...except this paw is wet with coffee
    for x, y, r in [(424, 902, 13), (446, 916, 9), (408, 918, 8)]:
        d.ellipse(box(x - r, y - r * 0.7, x + r, y + r * 0.7), fill=COFFEE + (225,))

    # ears
    for sx, ex in [(-1, 252), (1, 520)]:
        d.polygon(pts([(ex, 300), (ex + sx * 26, 150), (ex - sx * 108, 232)]), fill=FUR)
        d.polygon(pts([(ex - sx * 8, 282), (ex + sx * 14, 182), (ex - sx * 72, 236)]), fill=PINK)
        thick_line(d, [(ex + sx * 26, 150), (ex + sx * 44, 118)], FUR_D, 7)  # ear tuft

    # big round head with cheek fluff
    d.ellipse(box(cx - 182, 196, cx + 182, 548), fill=FUR)
    for sx in (-1, 1):
        d.polygon(pts([(cx + sx * 150, 392), (cx + sx * 214, 452), (cx + sx * 142, 478)]), fill=FUR)
        d.polygon(pts([(cx + sx * 138, 452), (cx + sx * 196, 512), (cx + sx * 118, 520)]), fill=FUR)
    d.ellipse(box(cx - 182, 196, cx + 182, 548), outline=FUR_D, width=s(5))
    # muzzle
    d.ellipse(box(cx - 104, 408, cx + 104, 536), fill=BELLY)
    # forehead tabby stripes
    for dx, ln in [(-64, 52), (-22, 66), (22, 66), (64, 52)]:
        thick_line(d, [(cx + dx, 216), (cx + dx * 0.92, 216 + ln)], FUR_D, 15)
    for sx in (-1, 1):                                                # cheek stripes
        thick_line(d, [(cx + sx * 168, 386), (cx + sx * 118, 400)], FUR_D, 12)
        thick_line(d, [(cx + sx * 162, 432), (cx + sx * 116, 440)], FUR_D, 12)

    # THE FACE: huge wide eyes, pupils slid pointedly away from the mug
    for ex in (cx - 72, cx + 72):
        d.ellipse(box(ex - 46, 322, ex + 46, 424), fill=(255, 255, 252))
        d.ellipse(box(ex - 46, 322, ex + 46, 424), outline=INK, width=s(6))
        px, py = ex - 20, 352                                         # gaze: up and away
        d.ellipse(box(px - 27, py - 32, px + 27, py + 32), fill=(86, 150, 92))
        d.ellipse(box(px - 15, py - 24, px + 15, py + 24), fill=(24, 20, 18))
        d.ellipse(box(px - 12, py - 22, px + 4, py - 6), fill=(255, 255, 255))
        d.ellipse(box(px + 6, py + 8, px + 15, py + 17), fill=(255, 255, 255))
    # raised, wounded-innocence brows
    thick_line(d, bezier((cx - 122, 306), (cx - 92, 282), (cx - 48, 282), (cx - 26, 300)), FUR_DD, 10)
    thick_line(d, bezier((cx + 26, 300), (cx + 48, 282), (cx + 92, 282), (cx + 122, 306)), FUR_DD, 10)
    # nose and a tiny, flat, butter-wouldn't-melt mouth
    d.polygon(pts([(cx - 20, 440), (cx + 20, 440), (cx, 464)]), fill=(226, 110, 120))
    thick_line(d, [(cx, 464), (cx, 476)], (190, 120, 110), 5)
    d.ellipse(box(cx - 11, 478, cx + 11, 502), outline=INK, width=s(6))  # tiny "o" of surprise
    # whiskers, splayed in outrage at the very suggestion
    for sx in (-1, 1):
        for dy, tilt in [(-16, -26), (2, -4), (20, 20)]:
            thick_line(d, [(cx + sx * 66, 458 + dy), (cx + sx * 196, 452 + dy + tilt)],
                       (255, 252, 244, 235), 5)
    # blush
    for sx in (-1, 1):
        d.ellipse(box(cx + sx * 128 - 30, 446, cx + sx * 128 + 30, 482), fill=PINK + (90,))


def speech(img):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle(box(56, 52, 352, 158), radius=s(34), fill=(255, 255, 255, 248),
                        outline=INK, width=s(6))
    d.polygon(pts([(268, 150), (322, 214), (214, 152)]), fill=(255, 255, 255, 248))
    d.line(pts([(268, 150), (322, 214)]), fill=INK, width=s(6))
    d.line(pts([(322, 214), (214, 152)]), fill=INK, width=s(6))
    try:
        font = ImageFont.load_default(size=s(52))
    except TypeError:
        font = ImageFont.load_default()
    d.text((s(204), s(106)), "wasn't me.", font=font, fill=INK, anchor="mm")


def main():
    img = Image.new("RGBA", (W, W), CREAM + (255,))
    backdrop(img)
    soft_shadow(img, 392, 926, 252, 44, 96)
    soft_shadow(img, 770, 918, 238, 40, 84)
    mug(img)
    spill(img)          # puddle and paw prints sit in front of the mug's base
    cat(img)
    steam(img, 612, 892, 0.72)
    # the evidence: wet paw prints marching from the puddle to the cat's paw
    paw_print(img, 648, 946, 76, -84, 235)
    paw_print(img, 588, 976, 70, -100, 225)
    paw_print(img, 538, 944, 64, -74, 215)
    speech(img)

    # gentle vignette to stage the joke
    vig = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -260, 1284, 1284), outline=(70, 36, 16, 120), width=s(220))
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(s(90))))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    final = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    final.save(os.path.join(out_dir, "entry.png"), optimize=True)


if __name__ == "__main__":
    main()
