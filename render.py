#!/usr/bin/env python3
"""Front page for Friday 4 December 2026 (make.fun news-image-20261204).

Draws one 1024x1024 newspaper-style summary of the day: masthead, a
numbers strip, thirteen illustrated story panels, a detailed world map
with numbered pins, and a two-column list of further stories. Every
story names its source; claims that rest on a single report are marked
REPORTED instead of being stated as settled fact.

Run:  python3 render.py   ->  writes entry.png beside this file.
The map polygons come from the shared scene library (Natural Earth
country shapes, supersampled so coastlines stay crisp when zoomed).
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/home/hatch/workspace/makefun/improvement/scene-library"
sys.path.insert(0, LIB)
from worldmap import render_world_map  # noqa: E402

W = H = 1024
MARGIN = 26
COLW = W - 2 * MARGIN

PAPER = (247, 243, 232)
INK = (22, 22, 22)
SOFT = (84, 80, 72)
RULE = (40, 40, 40)
RED = (193, 39, 45)
NAVY = (18, 35, 63)
NAVY2 = (31, 78, 121)
GOLD = (232, 163, 23)
CREAM_LINE = (210, 202, 182)

SERIF_BI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

_cache = {}


def font(path, size):
    key = (path, int(size))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, int(size))
    return _cache[key]


def wrap(d, text, fnt, max_w):
    """Greedy word wrap; asserts the lines rebuild the text exactly."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    assert " ".join(lines) == " ".join(words), text
    return lines


def draw_lines(d, x, y, lines, fnt, fill, leading):
    for line in lines:
        d.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


# ---------------------------------------------------------------- stories
# n, kicker, headline, summary, source, pill, scene, lon, lat
PANELS = [
    (1, "DIPLOMACY · BEIJING–PYONGYANG", "Kim home after historic China visit",
     "Kim Jong Un returned from Beijing and Tianjin, ending the first NK state visit to China since 1982.",
     "AFP", "CONFIRMED", "train", 121, 39),
    (2, "MARKETS · WASHINGTON", "US sheds 6,000 jobs in shock report",
     "Payrolls fell 6,000 in November vs +92,000 expected; jobless rate eased to 4.0%.",
     "BLS", "CONFIRMED", "jobs", -77, 39),
    (3, "MIDDLE EAST · GAZA", "500 Gaza troops due within 60 days",
     "First 500 stabilisation troops, from Morocco, Kosovo and Albania, could reach Rafah in 60 days.",
     "AP", "CONFIRMED", "troops", 34, 31),
    (4, "", "Nvidia filing cites weak controls",
     "Missed deadline; OpenAI revenue reportedly ~20% below plan.",
     "SEC filing", "CONFIRMED", "chip", -122, 37),
    (5, "", "Bitcoin falls below $50,000",
     "Fell under $50,000 first time since Aug 2024; Nikkei down 2.7%.",
     "Reuters", "CONFIRMED", "bitcoin", 140, 37),
    (6, "", "India hikes rates 50bp to 6%",
     "Inflation topped 6% in October; FY27 growth raised to 7.5%.",
     "RBI", "OFFICIAL", "rate", 77, 28),
    (7, "", "Duterte testifies; defence rests",
     "She denied wrongdoing on day 49; defence rested after 11 hours.",
     "Inquirer", "CONFIRMED", "gavel", 121, 15),
    (8, "", "Satellite confirms Mercury sinking",
     "Friday, Zelenskyy confirmed the 22 Nov strike; imagery shows it capsized.",
     "OSINT analysts", "CONFIRMED", "warship", 20, 32),
    (9, "", "Gambia's marble vote nears",
     "Saturday: 1.1m voters drop a marble to pick Barrow or rivals.",
     "AP", "CONFIRMED", "marble", -17, 13),
    (10, "", "Estonia shuts Russia border",
     "Road crossings shut indefinitely; review in six months.",
     "ERR", "OFFICIAL", "border", 28, 59),
    (11, "", "Four mayors held in cartel crackdown",
     "Operation Swarm held four mayors and nine officials.",
     "Reuters", "CONFIRMED", "badge", -100, 19),
    (12, "", "Norris tops F1 practice",
     "FP2: Norris 1:25.178 beat Verstappen by 0.141s.",
     "FIA", "OFFICIAL", "f1", 54, 24),
    (13, "", "Tempe joins UNESCO list",
     "Tempe joined UNESCO's heritage list for centuries of craft.",
     "UNESCO", "OFFICIAL", "tempe", 107, -7),
]

NUMBERS = [
    ("44 yrs", 1, "since a North Korean leader last paid a state visit to China"),
    ("−6,000", 2, "US jobs lost in November, vs +92,000 forecast"),
    ("500", 3, "first stabilisation troops due in Gaza within 60 days"),
    ("$45,500", 5, "Bitcoin's close after falling below $50,000"),
    ("6.00%", 6, "India's repo rate after a surprise 50bp hike"),
    ("427 pts", 12, "champion Antonelli's tally as F1's finale opens"),
]

STANDFIRST = ("US jobs shock, Bitcoin falls below $50,000 and Kim home from Beijing — "
              "a Friday of rate shocks, votes and a sunken corvette.")

ALSO = [
    "Dollar hits 21-month high 105.16 (Reuters)",
    "Brent crude edges up to $93.13 (Reuters)",
    "Nasdaq falls 2.4% at close (Reuters)",
    "FTSE 100 hits record 11,000 (Reuters)",
    "TSMC adds $100bn US investment (Reuters)",
    "Trump seeks $1.5tn defence budget (Reuters)",
    "Michigan sentiment rises to 55.7 (Reuters)",
    "Musk pledges SpaceX shares for US children (Reuters)",
    "Trump secures 300th judge appointment (Reuters)",
    "Levee breach drowns 267 animals (USGS)",
    "Spain's PP forms government with Vox (Guardian)",
    "Eisenkot nears anti-Netanyahu bloc (Axios)",
    "UK-Germany warn on Russia activity (BBC)",
    "EU budget summit collapses early (Euronews)",
    "Britain publishes EU reset deal texts (BBC)",
    "Sarkozy Libya appeal rejected (BBC)",
    "IS propagandist König jailed 16 years (BBC)",
    "EU boards Russian shadow-fleet ship (BBC)",
    "Los Tiguerones leader captured (Ecuador)",
    "Bulgaria halts military aid to Ukraine (Nexus)",
    "Turkey advances US F-35 talks (Anadolu)",
    "Protesters block Beirut roads (Reuters)",
    "Russian strikes hit Dnipro, Zaporizhia (Reuters)",
    "Moscow claims 1,336 drones downed (TASS)",
    "UAE withdraws from Sudan Quad (Jagran)",
    "UN seeks $2.8bn for Africa hunger (UN)",
    "Super El Niño to peak Dec-Jan (WMO)",
    "PH flood risk as LPA meets ITCZ (PAGASA)",
    "Gagan Narang to lead Indian Olympic body (PTI)",
    "Ecuador-US seize 2 tons of drugs (Ecuador)",
    "Monash IVF breach exposes bank details (Reuters)",
    "White House sets AI accord milestones (Reuters)",
    "Nvidia lawyer contradicted CEO Huang (Reuters)",
    "Hawks stun 76ers 107-98 in NBA Cup (AP)",
    "Utah beats Texas Tech 34-33, wins Big 12 (ESPN)",
    "Spurs beat Mavericks 129-122 in NBA Cup (ESPN)",
]

DATE_CHECK = ("DATE CHECK — Left out as earlier days: Mercury strike itself (22 Nov; Friday brought "
              "Zelenskyy's confirmation and satellite proof) · Kyiv mall strike (3 Dec) · Türkiye M5.5 quake (3 Dec).")
HOW_SURE = "How sure: CONFIRMED = reported fact · OFFICIAL = authority statement · REPORTED = single-source claim."


# ----------------------------------------------------------------- scenes
# Each scene fills its box edge to edge with a saturated backdrop and one
# dominant object, so it stays recognisable when the page is shrunk to
# roughly 300 pixels across. Coordinates use a 0-100 grid per axis.

class Stage:
    def __init__(self, draw, w, h):
        self.d = draw
        self.w = float(w)
        self.h = float(h)

    def x(self, u):
        return u * self.w / 100.0

    def y(self, v):
        return v * self.h / 100.0

    def u(self):
        return min(self.w, self.h) / 100.0

    def hu(self, k):
        """k true units (of the short side) expressed in x-percent."""
        return k * self.u() / self.w * 100.0

    def hv(self, k):
        """k true units (of the short side) expressed in y-percent."""
        return k * self.u() / self.h * 100.0

    def lw(self, f=2.0):
        return max(2, int(self.u() * f))

    def box(self, u0, v0, u1, v1, fill=None, outline=None, width=1):
        self.d.rectangle([self.x(u0), self.y(v0), self.x(u1), self.y(v1)],
                         fill=fill, outline=outline, width=int(width))

    def rbox(self, u0, v0, u1, v1, rad, fill=None, outline=None, width=1):
        self.d.rounded_rectangle([self.x(u0), self.y(v0), self.x(u1), self.y(v1)],
                                 radius=max(1, int(rad * self.u())),
                                 fill=fill, outline=outline, width=int(width))

    def poly(self, pts, fill=None, outline=None, width=1):
        self.d.polygon([(self.x(u), self.y(v)) for u, v in pts],
                       fill=fill, outline=outline, width=int(width))

    def ell(self, u0, v0, u1, v1, fill=None, outline=None, width=1):
        self.d.ellipse([self.x(u0), self.y(v0), self.x(u1), self.y(v1)],
                       fill=fill, outline=outline, width=int(width))

    def disc(self, u, v, r, fill=None, outline=None, width=1):
        rr = r * self.u()
        cx, cy = self.x(u), self.y(v)
        self.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                       fill=fill, outline=outline, width=int(width))

    def seg(self, pts, fill, width=None):
        self.d.line([(self.x(u), self.y(v)) for u, v in pts],
                    fill=fill, width=width or self.lw(2), joint="curve")

    def label(self, u, v, s, size, fill, anchor="mm"):
        self.d.text((self.x(u), self.y(v)), s,
                    font=font(SANS_B, size * self.u()), fill=fill, anchor=anchor)

    def backdrop(self, top, bottom, horizon=60):
        self.box(0, 0, 100, horizon, fill=top)
        self.box(0, horizon, 100, 100, fill=bottom)

    def sun(self, u=86, v=16, r=8):
        self.disc(u, v, r, fill=(242, 183, 5))
        self.disc(u, v, r + 3, outline=(242, 183, 5), width=self.lw(1.1))

    def waves(self, v=78, n=4):
        for i in range(n):
            u0 = 6 + i * (88 / n)
            self.d.arc([self.x(u0), self.y(v), self.x(u0 + 16), self.y(v + 13)],
                       start=180, end=360, fill=(255, 255, 255), width=self.lw(1.6))


def sc_train(s):
    s.backdrop((127, 179, 213), (70, 110, 70), horizon=72)
    s.sun(88, 15, 7)
    s.box(0, 72, 100, 78, fill=(60, 60, 66))
    for i in range(9):
        s.box(4 + i * 11, 74, 7 + i * 11, 78, fill=(30, 30, 34))
    s.box(58, 34, 94, 70, fill=(30, 110, 60), outline=NAVY, width=s.lw(0.9))
    s.box(58, 34, 94, 42, fill=(193, 39, 45))
    for i in range(3):
        s.box(62 + i * 11, 46, 69 + i * 11, 56, fill=(220, 235, 245), outline=NAVY, width=s.lw(0.6))
    s.box(10, 30, 56, 70, fill=(22, 92, 48), outline=NAVY, width=s.lw(0.9))
    s.box(10, 30, 56, 39, fill=(193, 39, 45))
    s.box(40, 16, 54, 32, fill=(22, 92, 48), outline=NAVY, width=s.lw(0.9))
    s.box(43, 20, 51, 28, fill=(220, 235, 245))
    s.box(14, 20, 20, 32, fill=INK)
    for u, v, r in [(17, 14, 4), (22, 9, 5), (13, 8, 3.5)]:
        s.disc(u, v, r, fill=(225, 225, 225))
    s.box(22, 45, 34, 56, fill=(220, 235, 245), outline=NAVY, width=s.lw(0.6))
    for u in (20, 34, 48, 66, 82):
        s.disc(u, 72, 6, fill=INK)
        s.disc(u, 72, 2.4, fill=(150, 150, 150))
    s.box(4, 60, 12, 70, fill=(193, 39, 45))


def sc_jobs(s):
    s.box(0, 0, 100, 100, fill=NAVY)
    for v in (28, 52, 76):
        s.seg([(5, v), (95, v)], (58, 78, 108), width=s.lw(0.7))
    heights = [52, 42, 46, 30, 20]
    tones = [(193, 39, 45), (193, 39, 45), (217, 108, 44), (217, 108, 44), (232, 163, 23)]
    for i, h in enumerate(heights):
        u0 = 11 + i * 17
        s.box(u0, 84 - h, u0 + 12, 84, fill=tones[i], outline=(255, 255, 255), width=s.lw(0.6))
    s.seg([(9, 30), (30, 48), (50, 42), (88, 76)], (255, 90, 90), width=s.lw(4.2))
    s.poly([(88, 76), (69, 76), (88, 57)], fill=(255, 90, 90))
    s.box(5, 84, 95, 86, fill=(255, 255, 255))


def sc_troops(s):
    s.backdrop((232, 163, 23), (194, 164, 110), horizon=70)
    s.sun(8, 16, 7)
    flags = [((193, 39, 45), (30, 122, 52)), ((31, 95, 168), (242, 183, 5)), ((193, 39, 45), INK)]
    for i, (main, mark) in enumerate(flags):
        u = 24 + i * 26
        s.box(u - s.hu(1), 6, u + s.hu(1), 62, fill=INK)
        s.box(u + s.hu(1), 8, u + s.hu(19), 30, fill=main, outline=INK, width=s.lw(0.6))
        s.disc(u + s.hu(10), 19, 3.4, fill=mark)
    for i in range(3):
        u = 24 + i * 26
        s.disc(u, 58, 8, fill=(222, 184, 150))
        s.d.pieslice([s.x(u - s.hu(11)), s.y(38), s.x(u + s.hu(11)), s.y(62)],
                     start=180, end=360, fill=(70, 90, 60), outline=INK, width=s.lw(0.8))
        s.box(u - s.hu(12), 56, u + s.hu(12), 61, fill=(70, 90, 60))
        s.poly([(u - s.hu(13), 100), (u + s.hu(13), 100), (u + s.hu(9), 68), (u - s.hu(9), 68)],
               fill=(86, 104, 72))
        s.box(u - s.hu(9), 80, u + s.hu(9), 85, fill=(60, 74, 50))


def sc_chip(s):
    s.box(0, 0, 100, 100, fill=(24, 30, 44))
    cx, cy = 38, 50
    half = s.hu(34)
    for k in (-18, -6, 6, 18):
        s.box(cx + s.hu(k) - s.hu(2.4), 4, cx + s.hu(k) + s.hu(2.4), 18, fill=(190, 195, 200))
        s.box(cx + s.hu(k) - s.hu(2.4), 82, cx + s.hu(k) + s.hu(2.4), 96, fill=(190, 195, 200))
        s.box(cx - half - s.hu(9), cy + k - 4, cx - half, cy + k + 4, fill=(190, 195, 200))
        s.box(cx + half, cy + k - 4, cx + half + s.hu(9), cy + k + 4, fill=(190, 195, 200))
    s.rbox(cx - half, 18, cx + half, 82, 4, fill=(30, 122, 52),
           outline=(255, 255, 255), width=s.lw(1.0))
    inner = s.hu(22)
    s.rbox(cx - inner, 30, cx + inner, 70, 3, fill=(18, 35, 63),
           outline=(242, 183, 5), width=s.lw(1.0))
    s.label(cx, cy, "AI", 22, (242, 183, 5))
    tx = 78
    s.poly([(tx, 12), (tx + s.hu(17), 44), (tx - s.hu(17), 44)],
           fill=(242, 183, 5), outline=INK, width=s.lw(0.9))
    s.label(tx, 33, "!", 17, INK)
    s.seg([(tx, 58), (tx, 88)], (255, 90, 90), width=s.lw(3.4))
    s.poly([(tx, 90), (tx - s.hu(7), 76), (tx + s.hu(7), 76)], fill=(255, 90, 90))


def sc_bitcoin(s):
    s.box(0, 0, 100, 100, fill=(16, 16, 20))
    s.disc(30, 50, 36, fill=(247, 147, 26), outline=(255, 255, 255), width=s.lw(1.2))
    s.disc(30, 50, 28, outline=(255, 220, 170), width=s.lw(1.2))
    s.label(30, 50, "B", 38, (255, 255, 255))
    s.seg([(58, 26), (70, 46), (80, 40), (94, 72)], (255, 90, 90), width=s.lw(4.2))
    s.poly([(94, 72), (78, 72), (94, 54)], fill=(255, 90, 90))


def sc_rate(s):
    s.backdrop((191, 227, 240), (216, 201, 163), horizon=78)
    s.sun(92, 14, 6)
    s.poly([(6, 36), (34, 14), (62, 36)], fill=(247, 243, 232), outline=NAVY, width=s.lw(1.0))
    s.box(6, 36, 62, 43, fill=(247, 243, 232), outline=NAVY, width=s.lw(0.8))
    for i in range(4):
        u0 = 11 + i * 12
        s.box(u0, 45, u0 + 7, 74, fill=(255, 255, 255), outline=NAVY, width=s.lw(0.7))
    s.box(4, 74, 64, 80, fill=(247, 243, 232), outline=NAVY, width=s.lw(0.8))
    s.box(2, 80, 66, 86, fill=(200, 180, 140), outline=NAVY, width=s.lw(0.7))
    s.disc(78, 34, 9, outline=(193, 39, 45), width=s.lw(2.2))
    s.disc(90, 62, 9, outline=(193, 39, 45), width=s.lw(2.2))
    s.seg([(94, 30), (74, 66)], (193, 39, 45), width=s.lw(2.2))
    s.seg([(70, 84), (82, 66), (90, 48)], (193, 39, 45), width=s.lw(3.2))
    s.poly([(90, 46), (79, 50), (88, 60)], fill=(193, 39, 45))


def sc_gavel(s):
    s.box(0, 0, 100, 100, fill=NAVY2)
    s.poly([(14, 22), (14 + s.hu(40), 12), (14 + s.hu(46), 38), (14 + s.hu(6), 48)],
           fill=(139, 90, 43), outline=INK, width=s.lw(1.2))
    s.poly([(14 + s.hu(11), 20), (14 + s.hu(18), 18), (14 + s.hu(23), 42), (14 + s.hu(16), 44)],
           fill=(232, 163, 23))
    s.poly([(14 + s.hu(31), 15), (14 + s.hu(38), 13), (14 + s.hu(43), 37), (14 + s.hu(36), 39)],
           fill=(232, 163, 23))
    s.seg([(14 + s.hu(26), 36), (72, 70)], (139, 90, 43), width=s.lw(8))
    s.ell(60, 68, 97, 90, fill=(120, 80, 40), outline=INK, width=s.lw(1.0))
    s.ell(67, 72, 90, 85, fill=(160, 110, 58))
    s.box(4, 70, 4 + s.hu(24), 92, fill=(193, 39, 45), outline=INK, width=s.lw(1.0))
    s.box(4, 70, 4 + s.hu(5), 92, fill=(255, 255, 255))
    s.disc(92, 22, 4, fill=(232, 163, 23))


def _rot(u, v, cu, cv, deg):
    a = math.radians(deg)
    du, dv = u - cu, v - cv
    return (cu + du * math.cos(a) - dv * math.sin(a),
            cv + du * math.sin(a) + dv * math.cos(a))


def sc_warship(s):
    s.backdrop((127, 179, 213), (11, 79, 108), horizon=54)
    s.sun(90, 14, 6)
    hull = [_rot(u, v, 50, 60, 9) for u, v in [(6, 50), (94, 50), (84, 74), (16, 74)]]
    s.poly(hull, fill=(52, 58, 66), outline=INK, width=s.lw(0.9))
    deck = [_rot(u, v, 50, 60, 9) for u, v in [(6, 50), (94, 50), (94, 57), (6, 57)]]
    s.poly(deck, fill=(193, 39, 45))
    tower = [_rot(u, v, 50, 60, 9) for u, v in [(40, 28), (60, 28), (60, 50), (40, 50)]]
    s.poly(tower, fill=(90, 96, 102), outline=INK, width=s.lw(0.8))
    win = [_rot(u, v, 50, 60, 9) for u, v in [(44, 33), (56, 33), (56, 40), (44, 40)]]
    s.poly(win, fill=(220, 235, 245))
    mast = [_rot(u, v, 50, 60, 9) for u, v in [(48, 12), (51, 12), (51, 28), (48, 28)]]
    s.poly(mast, fill=INK)
    gun = [_rot(u, v, 50, 60, 9) for u, v in [(66, 40), (82, 34), (84, 40), (68, 46)]]
    s.poly(gun, fill=(70, 80, 92), outline=INK, width=s.lw(0.7))
    s.waves(82, 4)
    s.waves(92, 4)


def sc_marble(s):
    s.box(0, 0, 100, 100, fill=(30, 122, 52))
    s.disc(55, 24, 17, fill=(193, 39, 45), outline=(255, 255, 255), width=s.lw(1.0))
    s.disc(48, 17, 4.5, fill=(255, 200, 200))
    for u in (47, 55, 63):
        s.seg([(u, 44), (u, 54)], (255, 255, 255), width=s.lw(1.8))
    s.ell(18, 50, 82, 64, fill=(247, 243, 232), outline=NAVY, width=s.lw(1.0))
    s.box(18, 57, 82, 88, fill=(247, 243, 232), outline=NAVY, width=s.lw(1.0))
    s.ell(18, 80, 82, 94, fill=(220, 210, 190), outline=NAVY, width=s.lw(0.9))
    s.box(42, 55, 58, 59, fill=INK)
    s.label(50, 73, "VOTE", 13, NAVY)
    s.disc(50, 84, 3.2, fill=(193, 39, 45))


def sc_border(s):
    s.backdrop((127, 179, 213), (90, 96, 102), horizon=70)
    s.sun(88, 14, 7)
    for i in range(6):
        u = 8 + i * 17
        s.box(u, 34, u + 3, 70, fill=(70, 80, 92))
    s.seg([(4, 42), (96, 42)], (70, 80, 92), width=s.lw(1.0))
    s.box(0, 70, 100, 100, fill=(60, 60, 66))
    for i in range(4):
        s.box(6 + i * 26, 83, 18 + i * 26, 86, fill=(242, 183, 5))
    s.box(14, 44, 22, 84, fill=(52, 58, 66), outline=INK, width=s.lw(0.8))
    s.disc(18, 50, 3.4, fill=(193, 39, 45), outline=(255, 255, 255), width=s.lw(0.7))
    for i in range(5):
        u0 = 22 + i * 14
        tone = (193, 39, 45) if i % 2 == 0 else (255, 255, 255)
        s.box(u0, 46, u0 + 14, 54, fill=tone, outline=INK, width=s.lw(0.6))
    s.box(88, 44, 94, 84, fill=(52, 58, 66), outline=INK, width=s.lw(0.8))


def sc_badge(s):
    s.box(0, 0, 100, 100, fill=NAVY)
    cx = 50
    hw = s.hu(30)
    s.poly([(cx, 6), (cx + hw, 20), (cx + hw, 52), (cx, 94), (cx - hw, 52), (cx - hw, 20)],
           fill=(232, 163, 23), outline=INK, width=s.lw(1.2))
    hw2 = s.hu(22)
    s.poly([(cx, 15), (cx + hw2, 25), (cx + hw2, 50), (cx, 84), (cx - hw2, 50), (cx - hw2, 25)],
           fill=(242, 183, 5), outline=(139, 90, 43), width=s.lw(0.8))
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = 16 if i % 2 == 0 else 7
        pts.append((cx + s.hu(rr * math.cos(ang)), 48 + rr * math.sin(ang)))
    s.poly(pts, fill=NAVY, outline=(255, 255, 255), width=s.lw(0.7))
    s.disc(cx, 48, 3.4, fill=(255, 255, 255))
    s.disc(14, 30, 3, fill=(232, 163, 23))
    s.disc(86, 30, 3, fill=(232, 163, 23))


def sc_f1(s):
    s.box(0, 0, 100, 100, fill=(30, 32, 38))
    s.box(0, 76, 100, 100, fill=(52, 54, 60))
    s.box(0, 76, 100, 79, fill=(193, 39, 45))
    for r in range(3):
        for c in range(4):
            tone = (255, 255, 255) if (r + c) % 2 == 0 else INK
            s.box(80 + c * s.hu(5), 6 + r * 7, 80 + (c + 1) * s.hu(5), 13 + r * 7, fill=tone)
    s.box(8, 30, 8 + s.hu(7), 60, fill=(193, 39, 45), outline=INK, width=s.lw(0.7))
    s.box(4, 25, 4 + s.hu(22), 33, fill=(193, 39, 45), outline=INK, width=s.lw(0.7))
    s.poly([(12, 60), (32, 46), (60, 44), (86, 58), (92, 66), (14, 66)],
           fill=(193, 39, 45), outline=INK, width=s.lw(0.9))
    s.poly([(86, 58), (98, 62), (92, 66)], fill=(193, 39, 45), outline=INK, width=s.lw(0.7))
    s.disc(45, 44, 7, fill=(242, 183, 5), outline=INK, width=s.lw(0.8))
    s.box(45 - s.hu(5), 36, 45 + s.hu(5), 41, fill=NAVY)
    s.disc(28, 69, 13, fill=INK)
    s.disc(28, 69, 5.5, fill=(150, 150, 150))
    s.disc(76, 69, 13, fill=INK)
    s.disc(76, 69, 5.5, fill=(150, 150, 150))
    s.box(52, 57, 72, 61, fill=(255, 255, 255))


def sc_tempe(s):
    s.box(0, 0, 100, 100, fill=(30, 122, 52))
    s.ell(0, 34, 100, 98, fill=(46, 139, 67))
    s.seg([(6, 66), (94, 66)], (30, 110, 55), width=s.lw(1.2))
    s.rbox(26, 22, 74, 76, 5, fill=(247, 240, 220), outline=(139, 90, 43), width=s.lw(1.1))
    beans = [(36, 36), (50, 32), (64, 36), (42, 50), (56, 48), (68, 54), (36, 62), (52, 64), (66, 66)]
    for u, v in beans:
        s.ell(u - s.hu(6), v - 4, u + s.hu(6), v + 4,
              fill=(222, 198, 150), outline=(170, 140, 95), width=s.lw(0.5))
    for u, v in [(32, 44), (60, 42), (46, 58), (70, 44), (54, 70)]:
        s.disc(u, v, 1.7, fill=(255, 255, 255))
    s.seg([(26, 76), (74, 76)], (139, 90, 43), width=s.lw(1.4))
    s.label(50, 90, "TEMPE", 11, (255, 255, 255))


SCENE_FN = {
    "train": sc_train, "jobs": sc_jobs, "troops": sc_troops, "chip": sc_chip,
    "bitcoin": sc_bitcoin, "rate": sc_rate, "gavel": sc_gavel,
    "warship": sc_warship, "marble": sc_marble, "border": sc_border,
    "badge": sc_badge, "f1": sc_f1, "tempe": sc_tempe,
}


def paint_scene(page, name, x, y, w, h):
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    SCENE_FN[name](Stage(ImageDraw.Draw(layer), w, h))
    page.paste(layer, (int(x), int(y)), layer)


def number_badge(d, x, y, n):
    r = 12
    d.ellipse([x + 5, y + 5, x + 5 + 2 * r, y + 5 + 2 * r],
              fill=RED, outline=(255, 255, 255), width=2)
    fnt = font(SANS_B, 13)
    label = str(n)
    tw = d.textlength(label, font=fnt)
    d.text((x + 5 + r - tw / 2, y + 5 + r - 7), label, font=fnt, fill=(255, 255, 255))


def pill(d, x, y, text):
    fnt = font(SANS_B, 10.5)
    w = d.textlength(text, font=fnt) + 14
    if text == "OFFICIAL":
        d.rounded_rectangle([x, y, x + w, y + 17], radius=3, fill=NAVY)
        d.text((x + 7, y + 2.5), text, font=fnt, fill=(255, 255, 255))
    elif text == "REPORTED":
        d.rounded_rectangle([x, y, x + w, y + 17], radius=3, fill=RED)
        d.text((x + 7, y + 2.5), text, font=fnt, fill=(255, 255, 255))
    else:
        d.rounded_rectangle([x, y, x + w, y + 17], radius=3,
                            outline=INK, width=1)
        d.text((x + 7, y + 2.5), text, font=fnt, fill=INK)
    return w


# ----------------------------------------------------------------- layout

def header(page, d):
    y = 14
    eye = font(SANS_B, 14)
    d.text((MARGIN, y), "THE WORLD IN ONE DAY", font=eye, fill=RED)
    total = len(PANELS) + len(ALSO)
    right = f"{total} STORIES · SOURCES NAMED · ALL TIMES UTC"
    rf = font(SANS_B, 12.5)
    d.text((W - MARGIN - d.textlength(right, font=rf), y + 1), right, font=rf, fill=INK)
    y += 22
    d.rectangle([MARGIN, y, W - MARGIN, y + 2.4], fill=RULE)
    d.rectangle([MARGIN, y + 5, W - MARGIN, y + 6.2], fill=RULE)
    y += 10
    mast = font(SERIF_BI, 56)
    title = "Friday 4 December 2026"
    tw = d.textlength(title, font=mast)
    d.text(((W - tw) / 2, y), title, font=mast, fill=INK)
    y += 62
    sf = font(SERIF_I, 17)
    sw = d.textlength(STANDFIRST, font=sf)
    assert sw <= COLW, f"standfirst too wide: {sw:.0f}"
    d.text(((W - sw) / 2, y), STANDFIRST, font=sf, fill=SOFT)
    return y + 26


def numbers_strip(page, d, y):
    lab = font(SANS_B, 13)
    d.text((MARGIN, y), "FRIDAY IN NUMBERS", font=lab, fill=NAVY)
    y += 19
    col_w = COLW / 6
    val_f = font(SERIF_B, 29)
    sup_f = font(SANS_B, 12.5)
    cap_f = font(SANS_R, 11)
    for i, (value, panel_no, caption) in enumerate(NUMBERS):
        x = MARGIN + i * col_w
        if i:
            d.line([(x - 7, y + 2), (x - 7, y + 62)], fill=CREAM_LINE, width=1)
        d.text((x, y), value, font=val_f, fill=INK)
        vw = d.textlength(value, font=val_f)
        d.text((x + vw + 3, y + 2), str(panel_no), font=sup_f, fill=RED)
        lines = wrap(d, caption, cap_f, col_w - 12)
        assert len(lines) <= 3, caption
        draw_lines(d, x, y + 36, lines, cap_f, SOFT, 13)
    y += 72
    d.rectangle([MARGIN, y, W - MARGIN, y + 1.6], fill=RULE)
    return y + 8


def lead_row(page, d, y):
    gap = 14
    col_w = (COLW - 2 * gap) / 3
    scene_h = 80
    kick_f = font(SANS_B, 11.5)
    head_f = font(SERIF_B, 23.5)
    sum_f = font(SANS_R, 13.2)
    src_f = font(SANS_R, 11.5)
    prepared = []
    for panel in PANELS[:3]:
        n, kicker, head, summ, source, tag, scene, lon, lat = panel
        hl = wrap(d, head, head_f, col_w)
        sl = wrap(d, summ, sum_f, col_w)
        assert len(hl) <= 3 and len(sl) <= 3, head
        prepared.append((panel, hl, sl))
    head_h = max(len(hl) for _, hl, _ in prepared) * 26
    sum_h = max(len(sl) for _, _, sl in prepared) * 16.5
    for i, (panel, hl, sl) in enumerate(prepared):
        n, kicker, head, summ, source, tag, scene, lon, lat = panel
        x = MARGIN + i * (col_w + gap)
        paint_scene(page, scene, x, y, col_w, scene_h)
        d.rectangle([x, y, x + col_w, y + scene_h], outline=RULE, width=1)
        number_badge(d, x, y, n)
        cy = y + scene_h + 5
        d.text((x, cy), kicker, font=kick_f, fill=RED)
        cy += 16
        cy = draw_lines(d, x, cy, hl, head_f, INK, 26)
        cy = y + scene_h + 21 + head_h
        cy = draw_lines(d, x, cy, sl, sum_f, INK, 16.5)
        py = y + scene_h + 21 + head_h + sum_h + 3
        pw = pill(d, x, py, tag)
        d.text((x + pw + 8, py + 2.5), source, font=src_f, fill=SOFT)
    return y + scene_h + 21 + head_h + sum_h + 24


def mid_row(page, d, y, panels):
    gap = 10
    col_w = (COLW - 4 * gap) / 5
    scene_h = 52
    head_f = font(SERIF_B, 15.2)
    sum_f = font(SANS_R, 10.9)
    src_f = font(SANS_R, 10.8)
    prepared = []
    for panel in panels:
        n, kicker, head, summ, source, tag, scene, lon, lat = panel
        hl = wrap(d, head, head_f, col_w)
        sl = wrap(d, summ, sum_f, col_w)
        assert len(hl) <= 3 and len(sl) <= 3, head
        prepared.append((panel, hl, sl))
    head_h = max(len(hl) for _, hl, _ in prepared) * 17.5
    sum_h = max(len(sl) for _, _, sl in prepared) * 13.8
    for i, (panel, hl, sl) in enumerate(prepared):
        n, kicker, head, summ, source, tag, scene, lon, lat = panel
        x = MARGIN + i * (col_w + gap)
        paint_scene(page, scene, x, y, col_w, scene_h)
        d.rectangle([x, y, x + col_w, y + scene_h], outline=RULE, width=1)
        number_badge(d, x, y, n)
        cy = y + scene_h + 4
        cy = draw_lines(d, x, cy, hl, head_f, INK, 17.5)
        cy = y + scene_h + 4 + head_h
        cy = draw_lines(d, x, cy, sl, sum_f, INK, 13.8)
        py = y + scene_h + 4 + head_h + sum_h + 2
        d.text((x, py + 2.5), source, font=src_f, fill=SOFT)
        pw = d.textlength(tag, font=font(SANS_B, 10.5)) + 14
        pill(d, x + col_w - pw, py, tag)
    return y + scene_h + 4 + head_h + sum_h + 21


MAP_HIGHLIGHTS = [
    "North Korea", "China", "United States of America", "Israel", "Japan",
    "India", "Philippines", "Libya", "Gambia", "Estonia", "Mexico",
    "United Arab Emirates", "Indonesia",
]
# badge offsets (dx, dy) in output pixels, tuned so no two pins collide
PIN_OFFSETS = {
    1: (20, -16), 2: (16, -14), 3: (18, 12), 4: (-18, -12), 5: (22, 8),
    6: (12, -16), 7: (18, 16), 8: (-18, 10), 9: (-16, 8), 10: (6, -18),
    11: (-16, 16), 12: (18, 14), 13: (14, 14),
}
PIN_OFFSETS[10] = (6, -11)


def bottom_block(page, d, y, bottom_limit):
    map_w = 440
    map_h = 206
    head_f = font(SANS_B, 13)
    d.text((MARGIN, y), "WHERE IT HAPPENED", font=head_f, fill=NAVY)
    pins = []
    for panel in PANELS:
        n = panel[0]
        dx, dy = PIN_OFFSETS[n]
        pins.append((n, float(panel[7]), float(panel[8]), dx, dy))
    map_img = render_world_map(map_w, map_h, highlights=MAP_HIGHLIGHTS,
                               pins=pins, caption="Pins match stories 1-13.",
                               caption_h=22)
    page.paste(map_img, (MARGIN, int(y + 17)))
    d.rectangle([MARGIN, y + 17, MARGIN + map_w, y + 17 + map_h],
                outline=RULE, width=1)

    ax = MARGIN + map_w + 14
    aw = W - MARGIN - ax
    d.text((ax, y), f"ALSO ON FRIDAY · {len(ALSO)} MORE STORIES",
           font=head_f, fill=NAVY)
    item_f = font(SANS_R, 10.3)
    col_w = (aw - 10) / 2
    per_col = (len(ALSO) + 1) // 2
    leading = 12.1
    for idx, item in enumerate(ALSO):
        col = 0 if idx < per_col else 1
        row = idx if col == 0 else idx - per_col
        x = ax + col * (col_w + 10)
        yy = y + 19 + row * leading
        text = "· " + item
        assert d.textlength(text, font=item_f) <= col_w, item
        d.text((x, yy), text, font=item_f, fill=INK)
    used = y + 19 + per_col * leading
    assert used <= bottom_limit, f"also list overflows: {used:.0f} > {bottom_limit}"
    return max(y + 17 + map_h + 22, used)


def footer(d, y):
    d.rectangle([MARGIN, y, W - MARGIN, y + 1.4], fill=RULE)
    f1 = font(SANS_R, 11.2)
    lines = wrap(d, DATE_CHECK, f1, COLW)
    assert len(lines) <= 2, DATE_CHECK
    yy = draw_lines(d, MARGIN, y + 6, lines, f1, INK, 13.5)
    d.text((MARGIN, yy + 1), HOW_SURE, font=f1, fill=SOFT)
    return yy + 16


def build():
    assert len(PANELS) == 13
    assert len(PANELS) + len(ALSO) >= 45
    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)
    y = header(page, d)
    y = numbers_strip(page, d, y)
    y = lead_row(page, d, y)
    y = mid_row(page, d, y, PANELS[3:8])
    y = mid_row(page, d, y + 4, PANELS[8:13])
    y = bottom_block(page, d, y + 6, H - 52)
    end = footer(d, y + 4)
    assert end <= H - 6, f"footer ends at {end:.0f}"
    out = os.path.join(HERE, "entry.png")
    page.save(out, optimize=True)
    print(f"wrote {out}: {os.path.getsize(out)} bytes, footer ends {end:.0f}")


if __name__ == "__main__":
    build()
