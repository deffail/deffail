from PIL import Image, ImageDraw, ImageColor
from math import *
import random, sys
from pathlib import Path

mode = sys.argv[1]
period = sys.argv[2]
phase = float(sys.argv[3]) % 360
night = period == "night"
cycle = 288 if night else 144

wet = mode in ("rain", "storm", "drizzle")
snow = mode == "snow"
clear = mode == "clear"
profiles = {
    "rain": ("100e30", "202353", "414681", "7861a5", "d17e98", "feb980", "633762"),
    "storm": ("0f0b20", "1b133e", "403065", "604687", "9562a8", "fb839f", "784264"),
    "clouds": ("16142f", "373061", "764784", "c86491", "ff9c75", "ffcd82", "8c426e"),
    "fog": ("201939", "383357", "74658b", "a5839e", "ce9aa4", "f7bd98", "694778"),
    "snow": ("0b1434", "162c5a", "33548b", "5b88af", "a999bc", "fbac9a", "6e5682"),
}
profiles["drizzle"] = profiles["rain"]
R = random.Random(67)
ri = R.randint
W, H = 512, 232
TOP = 28  # Scene coordinates run from -28 to 203.
bg = Image.new("RGB", (W, H))


def target(im):
    global d
    d = ImageDraw.Draw(im)


def b(x, y, w, h, c):
    if w > 0 and h > 0:
        d.rectangle((x, y + TOP, x + w - 1, y + TOP + h - 1), "#" + c)


def ln(x, y, X, Y, c):
    d.line((x, y + TOP, X, Y + TOP), "#" + c)


def dot(x, y, c):
    d.point((x, y + TOP), "#" + c)


def mix(a, c, k):
    u, v = [ImageColor.getrgb("#" + j) for j in (a, c)]
    return "".join("%02x" % round(x + (y - x) * k) for x, y in zip(u, v))


target(bg)
stops = [
    (0, "211748"),
    (26, "553583"),
    (52, "a54799"),
    (74, "ed658d"),
    (98, "ff9965"),
    (125, "ffe9a7"),
    (175, "8c426e"),
]
if not clear:
    stops = list(zip([p[0] for p in stops], profiles[mode]))
# The sun stays low at the edges of the day. The moon's lit limb
# faces right while waxing, left while waning (northern hemisphere).
palettes = {
    "dawn": "211d4d 584576 a96893 f68d95 ffbe90 ffd098 743e6a",
    "day": "0c244e 104570 207497 499caf 8fcaba f5c992 444875",
    "night": "070922 10173f 1d275b 313375 604487 99528c 36275e",
}
if period != "evening":
    colors = palettes[period].split()
    if not clear:
        strength = {
            "clouds": 0.21,
            "fog": 0.47,
            "snow": 0.36,
            "rain": 0.38,
            "storm": 0.51,
            "drizzle": 0.33,
        }[mode]
        colors = [
            mix(base, weather, strength)
            for base, weather in zip(colors, profiles[mode])
        ]
    profiles[mode] = colors
    stops = [(pos, color) for (pos, _), color in zip(stops, colors)]
stops.insert(0, (-TOP, mix("060820", stops[0][1], 0.32)))
for (y, c), (z, e) in zip(stops, stops[1:]):
    for i in range(y, z):
        b(0, i, W, 1, mix(c, e, (i - y) / (z - y)))
for radius, c, div in [
    (71, "fa8088", 0.15),
    (56, "ffbd79", 0.2),
    (43, "ffb077", 0.34),
    (35, "ffca87", 0.47),
    (30, "ffeda4", 1),
]:
    if not clear or period != "evening":
        continue
    for y in range(-radius, radius + 1):
        u = int(sqrt(radius**2 - y**2))
        if radius == 30 and y in [6, 14, 15, 20, 21, 26, 27]:
            continue
        if radius == 30:
            color = mix("fffdd6", "ffcd82", (radius + y) / 60)
        else:
            color = mix("%02x%02x%02x" % bg.getpixel((365, 80 + y + TOP)), c, div)
        b(365 - u, 80 + y, 2 * u + 1, 1, color)
for i in range(125):
    x, y = ri(0, W - 1), ri(-TOP, 51)
    c = R.choice(["ffafab", "c088d5", "f7e6cc", "986ab9"])
    if clear and period in ("night", "evening"):
        dot(x, y, c)

if (clear or snow) and period in ("night", "evening"):
    night_rng = random.Random(408)
    for i in range(90):
        dot(
            night_rng.randrange(W),
            night_rng.randrange(-TOP, 19),
            night_rng.choice(["745a96", "564677", "c796cb", "eed6e6"]),
        )


def cloud(x, y, length, h, c, edge):
    for i in range(length // 4):
        a = ri(0, length)
        hh = int(h * sin(pi * a / length) * R.uniform(0.25, 1))
        b(x + a, y - hh, ri(4, 17), hh + 1, c)
    b(x - 4, y, length + 17, 1, c)
    for j in range(7):
        b(x + ri(-7, length), y + ri(1, 4), ri(3, 25), 1, edge)


for x, y, l, h, c, e in [
    (-10, 26, 108, 14, "372268", "995899"),
    (73, 32, 55, 4, "643580", "bc6199"),
    (225, 19, 68, 6, "442776", "8050a0"),
    (405, 35, 135, 17, "4c2b76", "ac5797"),
    (284, 55, 52, 5, "b65392", "fa858c"),
    (388, 60, 78, 8, "ac4d90", "ff9c8b"),
    (328, 80, 30, 1, "ff9181", "ffac82"),
    (254, 84, 66, 8, "f17c84", "ffb36b"),
    (414, 83, 98, 11, "c75c88", "ff9882"),
]:
    if clear and period == "evening":
        cloud(x, y, l, h, c, e)
    else:
        base = profiles[mode][0 if y < 35 else 1 if y < 63 else 2]
        cloud(x, y, l, h, base, mix(base, profiles[mode][4], 0.35))
if not clear:
    saved = R.getstate()
    colors = profiles[mode]
    for x, y, l, h, j in [
        (48, 15, 160, 20, 0),
        (190, 38, 128, 10, 1),
        (307, 27, 120, 21, 0),
        (-20, 52, 174, 11, 1),
        (126, 63, 149, 14, 2),
        (321, 49, 135, 13, 1),
        (344, 72, 93, 13, 2),
        (315, 92, 68, 6, 3),
    ]:
        if snow and y in (38, 49, 92):
            continue
        if mode == "fog" and y > 40:
            continue
        cloud(x, y, l, h, colors[j], mix(colors[j], colors[5], 0.3))
    for x, y, l, h in [(-18, -5, 121, 13), (142, -11, 91, 5), (279, -8, 158, 13)]:
        cloud(
            x, y, l, h, mix("060820", colors[0], 0.6), mix(colors[0], colors[2], 0.38)
        )
    R.setstate(saved)
    if period == "evening" and mode in ("clouds", "snow"):
        for y in range(-22, 23):
            k = int(sqrt(22**2 - y**2))
            if y not in range(1, 6) and y not in range(13, 17):
                b(
                    363 - k,
                    71 + y,
                    k * 2 + 1,
                    1,
                    mix("e4ecff" if snow else "ffd698", colors[4], (y + 22) / 50),
                )

if period != "evening" and mode in ("clear", "clouds", "snow"):
    cx, cy, radius = {
        "dawn": (353, 87, 27),
        "day": (358, 28, 21),
        "night": (359, 31, 22),
    }[period]
    haze = {"clear": 1, "clouds": 0.68, "snow": 0.43}[mode]
    for ring, amount in [(16, 0.07), (9, 0.13), (4, 0.21), (0, 1)]:
        r = radius + ring
        for dy in range(-r, r + 1):
            w = int(sqrt(r * r - dy * dy))
            base = "%02x%02x%02x" % bg.getpixel((cx, TOP + cy + dy))
            lit = "fff1c8" if period == "dawn" else ("b8f5ff" if night else "fff4c9")
            if ring:
                power = (1 - cos(radians(phase))) / 2 if night else 1
                b(cx - w, cy + dy, 2 * w + 1, 1, mix(base, lit, amount * haze * power))
            elif night:
                cut = round(w * cos(radians(phase)))
                b(cx - w, cy + dy, 2 * w + 1, 1, mix(base, "1b2352", 0.7))
                b(
                    cx + (cut if phase <= 180 else -w),
                    cy + dy,
                    w - cut,
                    1,
                    mix(base, lit, haze),
                )
            elif period == "day" or dy not in (7, 13, 14, 19, 20):
                b(cx - w, cy + dy, 2 * w + 1, 1, mix(base, lit, haze))
    if not clear:
        saved = R.getstate()
        cloud(cx - 34, cy + 9, 57, 6, profiles[mode][2], profiles[mode][3])
        R.setstate(saved)
ink = "110f27"
deep = "20183c"
lav = "764589"
peach = "ffa375"
pink = "ff6480"


lights = random.Random(44)


def pane(original):
    if period == "evening":
        return original
    if lights.random() < {"dawn": 0.21, "day": 0.045, "night": 0.42}[period]:
        return lights.choice(["ffe2a0", "ff9365", "ff6882", "71d5ed"])
    return {"day": "38628c", "night": "272453", "dawn": "513d70"}[period]


def buildings(level, lo, hi, minw, maxw, c1, c2, c3):
    x = -6
    while x < 515:
        w = ri(minw, maxw)
        y = ri(lo, hi) + int(12 * exp(-(((x - 362) / 41) ** 2)))
        c = R.choice([c1, c1, c2])
        b(x, y, w, 171 - y, c)
        b(x + w - 3, y, 3, 155 - y, c2)
        b(x + 2, y - 3, w // 2, 4, c)
        if ri(0, 1):
            b(x + w // 2, y - ri(4, 13), 1, 14, c)
        for j in range(y + 4, 143, 5):
            for i in range(x + 2, x + w - 2, 4):
                if ri(0, 4) <= 1:
                    b(i, j, ri(1, 3), 2, pane(R.choice([c3, c3, c2, peach])))
        x += w + ri(0, 3)


if period == "evening":
    distant = ["b45a86", "db7385", "fc967b", "6c427d", "88528b", "eb8491"]
else:
    distant = {
        "night": "423874 53447e b166a0 302960 433370 6e618f",
        "day": "446690 5687a3 83b4cb 324371 3c5a85 55a0b6",
        "dawn": "aa6480 d68288 fa9677 573e70 81507a cc7994",
    }[period].split()
buildings(0, 89, 108, 6, 16, *distant[:3])
buildings(1, 98, 121, 11, 25, *distant[3:])
if not clear:
    coat = Image.new("RGB", (W, H), "#" + profiles[mode][2])
    bg = Image.blend(bg, coat, 0.28 if mode != "fog" else 0.45)
    target(bg)


def tower(x, y, w, c, s):
    b(x, y, w, 168 - y, c)
    b(x, y, 3, 160 - y, s)
    b(x + 3, y - 4, w - 8, 4, c)
    b(x + 6, y - 9, w // 3, 6, c)
    b(x + 7, y - 23, 1, 23, c)
    b(x + 12, y - 17, 1, 18, c)
    b(x + 7, y - 23, 1, 2, pink)
    for j in range(y + 3, 145, 5):
        b(x + 3, j, w - 5, 2, deep)
        for i in range(x + 4, x + w - 3, 4):
            if ri(0, 2):
                b(
                    i,
                    j,
                    ri(1, 3),
                    2,
                    pane(R.choice([lav, lav, s, peach, pink, "ffe29c"])),
                )


tower(421, 62, 23, "442968", "8d4885")
tower(437, 82, 28, "392459", "ae4c7e")
tower(473, 51, 26, deep, "763d76")
tower(-9, 42, 29, deep, "633d7f")
tower(15, 77, 22, "45295b", "8c4c84")
tower(276, 82, 21, "41285c", "a65e91")


def aerial(x, y, h):
    for s in [-1, 1]:
        ln(x, y, x + s * 9, y + h, deep)
    for j in range(6):
        v = y + j * h // 6
        u = y + (j + 1) * h // 6
        k = (j + 1) * 9 // 6
        ln(x - k, v, x + k, u, deep)
        ln(x + k, v, x - k, u, deep)
        b(x - k - 1, v, k * 2 + 3, 1, deep)
    b(x - 1, y - 22, 2, 24, deep)
    b(x - 3, y - 9, 6, 3, deep)
    b(x - 1, y - 22, 2, 2, "ff646b")


aerial(309, 56, 66)
if mode == "fog":
    for y in range(44, 144):
        for x in range(W):
            k = min(1, max(0, (y - 46 + 6 * sin(x / 40)) / 60))
            c = "%02x%02x%02x" % bg.getpixel((x, y + TOP))
            dot(x, y, mix(c, "daabc0", round(k * 9) / 11))
if snow:
    for x, y, w in [
        (421, 62, 23),
        (437, 82, 28),
        (473, 51, 26),
        (15, 77, 22),
        (276, 82, 21),
    ]:
        b(x, y - 1, w, 1, "98bddd")
buildings(2, 118, 136, 18, 34, "332054", "261b46", "714d97")
for x in range(0, 550, 74):
    b(x, 108, 2, 27, deep)
    b(x - 5, 109, 13, 1, deep)
    for i in range(74):
        dot(x + i, 110 + int(2.4 * sin(i * pi / 74)), deep)
b(0, 134, 512, 4, ink)
b(0, 138, 512, 1, "664172")
b(0, 139, 512, 5, deep)
for x in range(0, 532, 60):
    b(x, 144, 6, 37, ink)
    b(x - 6, 144, 18, 3, ink)
    for j in range(3):
        b(x + j * 16, 140, 9, 1, lav)


def train(t):
    for j in range(4):
        x = 217 + j * 78 - 6 * t
        if x < -80 or x > 512:
            continue
        b(x, 119, 76, 14, "331f4e")
        b(x + 2, 118, 72, 2, "ffae88")
        b(x + 10, 116, 14, 2, "623666")
        b(x + 53, 116, 13, 2, "623666")
        b(x, 120, 76, 10, "ae5380")
        b(x, 129, 76, 2, "ff7e70")
        for i in range(4, 74, 6):
            b(x + i, 122, 5, 5, "572658")
            b(
                x + i + 1,
                122,
                4,
                4,
                ["ffbf79", "ffdd92", "fba778", "ffcf88"][(i + j) % 4],
            )
            if (i + j) % 3 == 0:
                b(x + i + 2, 124, 2, 3, "673459")
        for i in (15, 56):
            b(x + i, 120, 7, 12, "6a355f")
            b(x + i + 1, 122, 2, 4, "ffcf87")
            b(x + i + 4, 122, 2, 4, "ffc785")
        b(x + 8, 132, 9, 2, ink)
        b(x + 58, 132, 9, 2, ink)
        if j == 0:
            b(x, 121, 7, 6, deep)
            b(x - 1, 128, 4, 2, "fff7bd")
            b(x - 5, 129, 5, 1, "ffbe83")
        if j == 3:
            b(x + 73, 128, 3, 2, pink)


fg = Image.new("RGBA", (W, H))
target(fg)


def roof(x, y, w):
    b(x, y, w, H - TOP - y, ink)
    b(x, y, w, 2, "70406a")
    b(x, y + 3, w, 2, "352049")
    for i in range(0, w, 18):
        b(x + i, y, 13, 1, "e06876")


roof(0, 116, 209)
roof(202, 132, 48)
roof(361, 148, 151)
for x in [9, 40, 71, 102, 133, 164]:
    b(x, 129, 24, 33, deep)
    b(x + 2, 130, 20, 30, "342045")
    for i in range(2):
        for j in range(3):
            c = pane(R.choice(["f99b65", "502b56", "ad4665", "3a248f"]))
            b(x + 3 + i * 10, 131 + j * 10, 8, 8, c)
            if c == "f99b65":
                b(x + 3 + i * 10, 131 + j * 10, 8, 2, "ffce85")
                b(x + 3 + i * 10, 136 + j * 10, 8, 1, "d16360")
    b(x - 1, 161, 26, 2, deep)
for x in (191, 199, 230):
    b(x, 137, 3, 39, "3b2148")
    b(x, 137, 1, 38, lav)
b(0, 169, 250, 7, "100e21")
for x in (40, 113, 184, 254):
    b(x, 92, 3, 26, ink)
    ln(x, 96, x + 21, 116, ink)
    ln(x - 16, 116, x, 98, ink)
b(30, 99, 271, 3, ink)
b(30, 100, 271, 1, "a13e66")
b(30, 106, 271, 1, ink)
glyph = {
    "d": [
        "000011",
        "000011",
        "000011",
        "011111",
        "110011",
        "110011",
        "110011",
        "110011",
        "011111",
    ],
    "e": [
        "000000",
        "000000",
        "000000",
        "011110",
        "110011",
        "111111",
        "110000",
        "110011",
        "011110",
    ],
    "f": [
        "00111",
        "01111",
        "01100",
        "11111",
        "11111",
        "01100",
        "01100",
        "01100",
        "01100",
    ],
    "a": [
        "000000",
        "000000",
        "000000",
        "011110",
        "000011",
        "011111",
        "110011",
        "110011",
        "011111",
    ],
    "i": ["11", "00", "00", "11", "11", "11", "11", "11", "11"],
    "l": ["11", "11", "11", "11", "11", "11", "11", "11", "11"],
}


def title(a, z, c, pad=0):
    for l in "deffail":
        for j, row in enumerate(glyph[l]):
            for i, bit in enumerate(row):
                if bit == "1":
                    b(
                        a + 6 * i - pad,
                        z + 6 * j - pad,
                        6 + pad * 2,
                        (8 if l == "i" and j == 0 else 6) + pad * 2,
                        c,
                    )
        a += (len(row) + 1) * 6


def cursor(x, y, color, pad=0):
    b(x - pad, y - pad, 26 + 2 * pad, 6 + 2 * pad, color)


def raised_sign(shape, x, y):
    """Use one edge, extrusion and face palette across the entire sign."""
    for offset in range(4, -1, -1):
        shape(x + offset, y + offset, ink, 2)
    for offset in range(4, 0, -1):
        shape(x + offset, y + offset, "bb395b")
    shape(x, y + 1, "ff8c56")
    shape(x, y, "fff2b0")


raised_sign(title, 40, 40)
for x, y, w in [
    (64, 40, 12),
    (46, 58, 18),
    (88, 58, 24),
    (136, 40, 18),
    (172, 40, 18),
    (202, 58, 24),
    (238, 40, 12),
    (256, 40, 12),
]:
    b(x, y, w, 1, "fffde1")



def wire(x, y, X, Y, sag, c):
    for i in range(X - x):
        k = i / (X - x)
        j = round(y + (Y - y) * k + 4 * sag * k * (1 - k))
        dot(x + i, j, c)


for y in [12, 16, 24]:
    wire(338, y - 63, 518, y + 9, 13, ink)
wire(-15, 9, 123, -35, 11, ink)
wire(-2, 3, 166, -34, 17, ink)
for x, y in [(490, 21), (26, 60)]:
    b(x, y, 4, 157 - y, ink)
    b(x - 7, y + 6, 19, 2, ink)
    b(x - 5, y + 14, 15, 2, ink)
    for k in (-5, 1, 8):
        b(x + k, y + 3, 2, 4, ink)
wire(26, 66, 49, 116, 14, ink)
wire(26, 74, 38, 123, 8, ink)
wire(407, 146, 491, 34, 32, ink)
wire(391, 146, 491, 27, 42, ink)
for x in (445, 474):
    b(x, 135, 23, 12, deep)
    b(x, 134, 23, 1, "e78680")
    b(x + 2, 137, 15, 9, ink)
    for k in range(4):
        b(x + 3, 138 + k * 2, 12, 1, "372851")
for x in range(367, 510, 19):
    b(x, 157, 12, 2, deep)


# Riverside windows, fabric awning and a suspended coffee sign.
for x in range(5, 184, 30):
    b(x, 180, 25, 24, "412044")
    b(x + 2, 182, 21, 21, "e87857")
    b(x + 2, 182, 21, 12, "ffb65f")
    b(x + 2, 182, 21, 3, "ffda86")
    b(x + 10, 182, 2, 22, deep)
    b(x, 189, 25, 2, deep)
    b(x + 14, 196, 7, 8, "7b3450")
    b(x + 15, 194, 5, 2, "45203b")
for i in range(18):
    c = "9c3754" if i % 2 == 0 else "ff9269"
    for j in range(8):
        b(i * 10 - j // 3, 169 + j, 10, 1, c)
    b(i * 10 - 2, 177, 10, 3, "58203e" if i % 2 == 0 else "ae4953")
    b(i * 10 - 1, 180, 8, 1, "3c193a")
b(0, 168, 180, 1, "db615c")
b(191, 164, 45, 2, "6b3756")
for x in (205, 231):
    b(x, 165, 1, 7, "a55061")
b(201, 170, 35, 28, "57203e")
b(202, 171, 33, 26, "ed6065")
b(203, 172, 31, 24, "351934")
b(210, 184, 14, 5, "ffad65")
b(212, 189, 10, 2, "ffad65")
b(224, 185, 4, 4, "ffad65")
b(224, 186, 3, 2, "351934")
b(209, 192, 18, 1, "ffe5a0")

# Facing roof, small maintenance ladder and recessed lights.
for x in range(367, 510, 24):
    b(x, 169, 18, 30, "211637")
    b(x + 2, 171, 14, 24, "311e48")
    for j in range(4):
        b(x + 2, 172 + 6 * j, 14, 2, "5b3467" if x % 3 else "a55679")
    b(x + 6, 170, 2, 26, ink)
for x in [374, 386]:
    b(x, 153, 2, 52, "704069")
    b(x + 1, 153, 1, 52, "361f46")
for y in range(155, 205, 6):
    b(376, y, 10, 1, "724069")
b(388, 196, 130, 3, ink)
b(388, 196, 130, 1, "422346")
wire(367, 161, 519, 179, 12, ink)
wire(367, 161, 519, 175, 8, ink)
# Keep the quay rail in front of water and reflected train lights.
for x in range(252, 365, 14):
    b(x, 189, 2, 15, ink)
b(250, 189, 111, 2, ink)
b(250, 190, 111, 1, "723a67")
b(250, 197, 111, 1, ink)
b(250, 201, 111, 3, ink)
if snow:
    b(250, 188, 111, 2, "acbee2")
    b(0, 167, 180, 2, "ceddf5")


def river(im, t):
    # Reflect the actual bridge and moving train at the waterline.
    px = im.load()
    for j in range(48):
        k = TOP + 153 + j
        dx = round(
            (1 + j / 11) * sin(j * 3 + t * pi / 12) + 2 * sin(j * 0.8 - t * pi / 18)
        )
        sy = TOP + 152 - j
        for x in range(250, 361):
            r, g, blue = px[x + dx, sy]
            px[x, k] = (r // 2 + 9, g * 2 // 5 + 6, blue // 2 + 26)
    for i in range(44):
        y = 154 + i * 29 % 44
        x = 251 + i * 47 % 106 + round(3 * sin(t * pi / 24 + i))
        b(x, y, 2 + i % 8, 1, ["261d44", "533567", "774467", "291c48"][i % 4])


def cat(t):
    n = "0c0b21"
    h = "553055"
    r = "ff9858"
    x, y = 395, 148
    rows = [
        "r             r ",
        "rn           nr ",
        "rnnn       nnnn ",
        "rnhnnnnnnnnnhnn ",
        "rnnnnnnnnnnnnnn ",
        "rnnnnnnnnnnnnnn ",
        "rnnnnyynnnnyynn ",
        "rnnnnyynnnnyynn ",
        "rnnnnnnnnnnnnnn ",
        " rnnnnnnnnnnnn  ",
        "   rnnnnnnnn    ",
        "   rnnnnnnnnn   ",
        "   rnnnnnnnnnn  ",
        "   rnnnnnnnnnnn ",
        "  rnnnnnnnnnnnn ",
        "  rnnnnnnnnnnnnn",
        "  rnnnnnnnnnnnnn",
        "  rnnnhnnnnnnnnn",
        "  rnnnhnnnnnnnnn",
        " rinnnhnnnnnnnn ",
    ]
    for j, row in enumerate(rows):
        for i, s in enumerate(row):
            if s != " ":
                b(
                    x + i * 2,
                    y - 40 + 2 * j,
                    2,
                    2,
                    {
                        "r": r,
                        "i": n,
                        "n": n,
                        "h": h,
                        "y": n if t in (12, 13, 52, 53, 108, 109) else "ffde72",
                    }[s],
                )
    for i in range(27):
        z = int(4 * sin(i / 8 + 2 * pi * t / 48) * i / 27)
        b(x + 22 + i, y - 4 + int(8 * sin(i / 13)) + z, 3, 4, n)


rng = random.Random(826)
particles = [
    (rng.randrange(512), rng.randrange(H + 24), rng.randrange(4), rng.random() * 6.28)
    for _ in range(235)
]
if snow:
    for x, y, w in [
        (0, 116, 209),
        (202, 132, 48),
        (361, 148, 151),
        (445, 134, 23),
        (474, 134, 23),
        (31, 99, 238),
        (64, 40, 12),
        (46, 58, 18),
        (88, 58, 24),
        (136, 40, 18),
        (172, 40, 18),
        (202, 58, 24),
        (238, 40, 12),
        (256, 40, 12),
    ]:
        b(x, y - 2, w, 2, "a4c4ef")
        b(x, y - 2, w, 1, "edf7ff")
        for i in range(w // 6):
            b(x + rng.randrange(w - 3), y - 3, rng.randrange(2, 5), 1, "e1efff")
if wet:
    for x, y, w in [(0, 116, 209), (202, 132, 48), (361, 148, 151)]:
        for i in range(w // 3):
            b(
                x + rng.randrange(w - 4),
                y,
                4,
                1,
                rng.choice(["728dd1", "7387f3", "fea6b1"]),
            )


def weather(t, near):
    if wet or snow:
        for i, (x, y, z, a) in enumerate(particles):
            if mode == "drizzle":
                if i < 55 and not near:
                    p = (y + t * (2 + z) * (H + 24) / 144) % (H + 24)
                    b(int(x - p * 0.12) % W, int(p) - TOP - 10, 1, 1 + z // 2, "928eae")
                continue
            if (z == 3) != near:
                continue
            if snow:
                p = (y + t * (2 if z >= 2 else 1) * (H + 24) / 144) % (H + 24)
                xx = round(x + 7 * sin(a + 2 * pi * t / 72) + p * 0.12) % W
                yy = int(p) - TOP - 9
                b(
                    xx,
                    yy,
                    1 + (z == 3),
                    1 + (z == 3),
                    ["899acd", "a6bfe4", "cfdffa", "fff7ee"][z],
                )
            else:
                p = (y + t * (5 + z) * (H + 24) / 144) % (H + 24)
                xx = int(x - p * (0.42 if mode == "storm" else 0.28)) % W
                yy = int(p) - TOP - 10
                if near and 388 < xx < 434 and 87 < yy < 148:
                    continue
                ln(
                    xx,
                    yy,
                    xx - 1 - z // 2,
                    yy + 3 + z,
                    ["514a83", "7372a6", "838bc3", "a4b9e8"][z],
                )
    if wet and near and mode != "drizzle":
        for i in range(21):
            k = (i * 17 + t) % 12
            if k < 3:
                x = (i * 59) % 203 if i < 14 else 365 + i * 53 % 139
                y = 115 if i < 14 else 147
                if 392 < x < 433:
                    continue
                dot(x - k, y - (k % 2), "9cacde")
                dot(x + k, y - (k % 2), "b9d1ff")


def draw(t):
    railway = t % cycle
    t = t % 144
    im = bg.copy()
    target(im)
    for i, (x, y) in enumerate(
        [(55, -12), (183, 22), (327, 34), (379, 17), (133, -6), (263, 39), (101, 13)]
    ):
        if not clear or period not in ("night", "evening"):
            continue
        a = (t + i * 13) % 48
        if a < 11:
            q = 2 if a in (4, 5, 6) else 1
            b(x - q, y, 1 + 2 * q, 1, "fff4ca")
            b(x, y - q, 1, 1 + q * 2, "fff4ca")
        else:
            dot(x, y, "ffb8ad")
    if clear and period in ("night", "evening") and t in range(28, 41):
        a = t - 28
        for i in range(min(25, 4 * a, 4 * (13 - a))):
            dot(
                372 - 7 * a + i,
                -16 + 3 * a - int(0.43 * i),
                mix("ffebce", "a65599", i / 25),
            )
    if t % 24 < 5:
        b(308, 34, 2, 2, "ffefba")
    if mode == "storm" and 30 <= t <= 38:
        c = mix("8461a3", "ffe5ff", 1 - abs(t - 33) / 6)
        d.line(
            [
                (u, v + TOP)
                for u, v in [
                    (310, -TOP),
                    (327, -16),
                    (321, -8),
                    (326, 0),
                    (339, 13),
                    (334, 20),
                    (349, 37),
                    (340, 37),
                    (352, 58),
                    (346, 66),
                    (357, 87),
                ]
            ],
            "#" + c,
            width=1,
        )
        d.line(
            [(u, v + TOP) for u, v in [(345, 47), (329, 53), (327, 61), (315, 69)]],
            "#" + c,
        )
    if period in ("day", "dawn") and mode in ("clear", "clouds", "fog"):
        for i in range(5):
            x = (t * 4 + 33 * i + 120) % 576 - 32
            y = 10 + round(6 * sin(2 * pi * t / 72 + i)) + abs(i - 2) * 5
            wing = round(2 * sin((t % 12) * pi / 6 + i))
            for side in (-1, 1):
                ln(x, y, x + side * 3, y - 1 + wing, ink)
        if period == "day":
            for i in range(4):
                x, y = [(424, 63), (278, 83), (15, 77), (476, 52)][i]
                if (t + 36 * i) % 144 < 7:
                    b(x - 2, y, 6, 1, "fffbd5")
                    b(x, y - 2, 1, 6, "fffbd5")
    train(railway)
    train(railway - cycle)
    river(im, t)
    weather(t, False)
    im.paste(fg, mask=fg)
    target(im)
    if t % 24 < 15:
        raised_sign(cursor, 274, 88)
        b(274, 88, 26, 1, "fffde1")
    if wet:
        b(410, 90, 2, 30, "110f27")
        b(411, 92, 1, 21, "cf7693")
        for y in range(12):
            k = int(24 * sqrt(1 - ((11 - y) / 12) ** 2))
            b(411 - k, 85 + y, 2 * k + 1, 1, "f55b69")
            b(411 - k, 85 + y, k // 2, 1, "ff9374")
            b(411 + k // 2, 85 + y, k // 2, 1, "af375f")
        for j in range(4):
            b(388 + j * 12, 97, 10, 2, "b43660")
        b(410, 82, 2, 3, "ffb397")
    # The coffee sign puffs two curls of steam.
    for x in (214, 219):
        for j in range(6):
            offset = round(sin((t + x) % 24 * pi / 12 - j * 0.9))
            dot(x + offset, 181 - j, "ffdb94" if j < 4 else "df7963")
    if night:
        # A curled cat with a breathing back and a tucked tail.
        rise = round(sin((t % 48) * pi / 24))
        for j in range(15 + rise):
            w = int(20 * sqrt(1 - ((j - 14 - rise) / (15 + rise)) ** 2))
            b(414 - w, 133 - rise + j, w * 2 + 1, 1, "0b0a20")
            b(414 - w, 133 - rise + j, 2, 1, "b87371")
        for j in range(6):
            b(391, 126 + j, 1 + j, 1, "f29268")
            b(410 - j, 126 + j, j + 1, 1, ink)
        b(391, 132, 20, 13, ink)
        b(391, 132, 1, 12, "ff965a")
        for x in (395, 404):
            b(x, 139, 4, 1, "ffd67c")
            dot(x + 4, 138, "ffd67c")
        b(393, 145, 38, 3, "36203b")
        b(403, 145, 10, 2, "8e4860")
        for i in range(2):
            q = (t + i * 24) % 48
            x, y = 389 - q // 6, 122 - q // 3
            if q < 39:
                b(x, y, 4, 1, "c9ccff")
                b(x, y + 3, 4, 1, "c9ccff")
                ln(x + 3, y, x, y + 3, "c9ccff")
    else:
        cat(t)
    if snow and not night:
        b(400, 128, 20, 3, "b6214c")
        b(399, 128, 18, 2, "ff674f")
        b(401, 130, 4, 7, "ec3449")
        b(401, 134, 4, 1, "ffa478")
    weather(t, True)
    return im


def scaled(im):
    return im.resize((W * 2, H * 2), Image.Resampling.NEAREST)


assert draw(0).tobytes() == draw(cycle).tobytes()
palette = draw(33).quantize(colors=200)
frames = [
    scaled(draw(t).quantize(palette=palette, dither=Image.Dither.NONE))
    for t in range(cycle)
]
file = Path(sys.argv[4])
frames[0].save(
    file,
    save_all=True,
    append_images=frames[1:],
    loop=0,
    disposal=1,
    duration=80,
    optimize=True,
)
with Image.open(file) as gif:
    print(file.name, file.stat().st_size, gif.n_frames, gif.size)
    for i in [0, 5, 12, 30, 51, 74, 90, 120, 143]:
        gif.seek(i)
        assert gif.convert("RGB").tobytes() == frames[i].convert("RGB").tobytes(), i
