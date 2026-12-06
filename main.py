#!/usr/bin/env python3
"""The World in One Day - Sunday 6 December 2026.

Renders a dense one-page frontpage (1024x1024 PNG) summing up the day's
world news: 1 lead story + 7 illustrated scenes + 41 short stories across
12 regions. Pure Python standard library only: a pixel-buffer canvas, a
hand-built 5x7 bitmap font and a zlib PNG writer. No third-party packages,
no system font files, fully deterministic.
"""
import hashlib
import io
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024
PAPER = (248, 244, 232)
INK = (26, 26, 26)
NAVY = (20, 33, 61)
RED = (180, 35, 24)
GREY = (110, 108, 100)
RULE = (190, 184, 168)

REGION_COLORS = {
    "MIDDLE EAST": (139, 30, 30),
    "NORTH AMERICA": (29, 78, 137),
    "ASIA": (122, 92, 0),
    "EUROPE": (46, 94, 78),
    "AFRICA": (138, 75, 0),
    "LATIN AMERICA": (107, 45, 91),
    "OCEANIA": (14, 107, 122),
    "MARKETS": (51, 51, 51),
    "TECH": (74, 45, 122),
    "SPORT": (31, 107, 46),
    "SCIENCE": (11, 79, 108),
    "CULTURE": (138, 45, 91),
}

LEAD = {
    "kicker": "STRAIT OF HORMUZ ON EDGE",
    "headline": "F-16 down, tankers ablaze as Gulf crisis boils over",
    "summary": [
        "A US fighter jet crashed near the Strait of Hormuz",
        "on Friday; its pilot was rescued by an uncrewed",
        "drone boat. Five oil tankers caught fire in the",
        "strait, Iran says, as Tehran blames US and Israeli",
        "aggression for the chaos on the busiest oil route.",
    ],
}

# (title, caption) for the 7 small scenes, in order.
SCENES = [
    ("BITCOIN'S ROUT DEEPENS",
     "BTC near $43,600; worst week since 2022"),
    ("TUNNEL FIRE KILLS 26",
     "Truck tyre blaze in Fujian's Jikeng tunnel"),
    ("MINE ATTACK IN PAKISTAN",
     "Eight workers dead at Reko Diq copper-gold site"),
    ("GAMBIA VOTES WITH MARBLES",
     "Barrow seeks a third term; results due today"),
    ("FIRST US MILITARY EXECUTION IN 65 YEARS",
     "Fort Hood gunman dies by firing squad"),
    ("EUROPA CLIPPER SWINGS BY EARTH",
     "NASA probe en route to Jupiter's icy moon"),
    ("BARCA WIDEN LA LIGA LEAD",
     "Raphinha brace in 4-1 win over Celta Vigo"),
]

MARKETS = (
    ("BTC", "$43,600  -26% wk"),
    ("ETH", "$1,315  -15%"),
    ("FEAR & GREED", "8  EXTREME FEAR"),
    ("NASDAQ", "-2.4% Fri"),
)

# (region, headline, detail) - 41 grid stories, in order.
STORIES = [
    ("MIDDLE EAST", "UN inquiry finds likely Israeli war crimes in Lebanon",
     "Non-binding finding, but 'important', investigators say"),
    ("MIDDLE EAST", "Hezbollah vows protests 'indefinitely'",
     "Tensions with the Lebanese government escalate"),
    ("MIDDLE EAST", "Doha Forum: a new Syria on show",
     "Al-Sharaa outlines vision; Turkey urges regional security"),
    ("MIDDLE EAST", "Floods swamp tent camps in Gaza",
     "Winter rain floods shelters across the Strip"),
    ("MIDDLE EAST", "Greece tax site knocked offline",
     "Cyber-attack takes the revenue portal down"),
    ("NORTH AMERICA", "US payrolls fell 6,000 in November",
     "Soft jobs report fails to steady markets"),
    ("NORTH AMERICA", "Trump renames forest after John Wayne",
     "San Bernardino forest and peak get the Duke's name"),
    ("NORTH AMERICA", "Waltz named press secretary",
     "Trump picks Mike Waltz for the White House podium"),
    ("NORTH AMERICA", "Roscoe's pauses operations",
     "Famed LA soul-food chain halts its business"),
    ("NORTH AMERICA", "New Yorkers honour slain chef",
     "March for the Chinese chef killed in a subway attack"),
    ("ASIA", "India passes delimitation, women's quota Bill",
     "Parliament clears the Bill; now it goes to the states"),
    ("ASIA", "Tiger on the loose in India",
     "Drones, commandos - and goats - join the search"),
    ("ASIA", "Mehndi joins UNESCO heritage list",
     "India's henna tradition is recognised by UNESCO"),
    ("ASIA", "US audits H-1B and PERM programmes",
     "Washington moves to weed out visa fraud"),
    ("ASIA", "Kim's China visit 'historic'",
     "Rodong Sinmun hails stronger ties with Beijing"),
    ("ASIA", "Papua unrest toll reaches 62",
     "Liberation movement condemns 'democratic suppression'"),
    ("ASIA", "SK hynix unit drops $45bn plant",
     "Solidigm scraps its New York NAND project"),
    ("EUROPE", "CIA chief: no Ukraine deal before spring",
     "Putin unlikely to negotiate, Ratcliffe says"),
    ("EUROPE", "Partisans cut power to Crimea base",
     "Atesh claims sabotage near Simferopol"),
    ("EUROPE", "MI6 chief wants AI hotlines with China",
     "Crisis lines proposed to avert miscalculation"),
    ("EUROPE", "France to halve Russian tourist visas",
     "Cut comes into force in 2027"),
    ("EUROPE", "Albania probes ex-defence minister",
     "Prosecutors open a corruption investigation"),
    ("EUROPE", "Azores floods injure five",
     "Flash floods displace dozens in Portugal"),
    ("EUROPE", "Milan heats homes with rice waste",
     "Pensioners' green renovation runs on sun"),
    ("AFRICA", "DRC rebels close in on Uvira",
     "Fears grow of another rebel takeover"),
    ("AFRICA", "Ethiopia rewrites constitution",
     "Abiy moves to presidency in first change since 1995"),
    ("AFRICA", "Egypt recovers looted artefacts",
     "Ancient coffin lid among two pieces back from Britain"),
    ("AFRICA", "Morocco, Uganda tipped for Gaza force",
     "Troops expected in stabilisation pilot, Doha hears"),
    ("LATIN AMERICA", "Bolsonaro leaves hospital",
     "Ex-president to recover at home"),
    ("LATIN AMERICA", "Falklands row tests US-UK ties",
     "Dispute a barometer of Anglo-American relations"),
    ("OCEANIA", "Albanese vows to fight 2028 poll",
     "Victorian wipeout stirs Labor unease"),
    ("OCEANIA", "Surfer dies in shark attack",
     "Fatal attack in eastern Australia"),
    ("MARKETS", "Nasdaq fell 2.4% on Friday",
     "Chip stocks sank over 6%, led by Nvidia"),
    ("MARKETS", "Starknet surges 44% in rout",
     "Quantum-resistant token defies the crypto sell-off"),
    ("TECH", "AI labs prompted US encryption warning",
     "OpenAI, Anthropic disclosed flaws to the NSA"),
    ("TECH", "SpaceX launches spy satellites",
     "Classified NRO payloads lift off from California"),
    ("SPORT", "Canada win third CONCACAF crown",
     "Jamaica beaten 3-1 in the final"),
    ("SPORT", "Indiana take Big Ten title",
     "31-21 over UCLA earns a playoff berth"),
    ("SPORT", "Drake's Fortnite show sets record",
     "19 million players in the game's biggest live event"),
    ("SCIENCE", "Parker hears the solar wind",
     "NASA shares sounds from the Sun's corona"),
    ("CULTURE", "Cardi B confirms third album",
     "New album and tour coming; no acting plans"),
]

# ---------------- bitmap font ----------------
# 5x7 glyphs, each row a 5-bit mask (bit 4 = leftmost pixel).
# Designed from scratch for this page; covers the text used on it.
GLYPHS = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "a": (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    "b": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    "c": (0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E),
    "d": (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    "e": (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    "f": (0x06, 0x09, 0x08, 0x1E, 0x08, 0x08, 0x08),
    "g": (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    "h": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "i": (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    "j": (0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    "k": (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    "l": (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "m": (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    "n": (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "o": (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    "p": (0x00, 0x00, 0x1E, 0x11, 0x1E, 0x10, 0x10),
    "q": (0x00, 0x00, 0x0F, 0x11, 0x0F, 0x01, 0x01),
    "r": (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    "s": (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    "t": (0x08, 0x08, 0x1C, 0x08, 0x08, 0x09, 0x06),
    "u": (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    "v": (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "w": (0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "x": (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    "y": (0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    "z": (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "@": (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "—": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    "·": (0x00, 0x00, 0x00, 0x0C, 0x0C, 0x00, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00),
}


# ---------------- pixel canvas ----------------

class Canvas:
    """RGB pixel buffer with rect/line/polygon/ellipse/text primitives."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))
        self.clip = (0, 0, w, h)

    def set_clip(self, x0, y0, x1, y1):
        self.clip = (max(0, int(x0)), max(0, int(y0)),
                     min(self.w, int(x1)), min(self.h, int(y1)))

    def clear_clip(self):
        self.clip = (0, 0, self.w, self.h)

    def put(self, x, y, c):
        x = int(x)
        y = int(y)
        x0, y0, x1, y1 = self.clip
        if x0 <= x < x1 and y0 <= y < y1:
            o = (y * self.w + x) * 3
            self.px[o] = c[0]
            self.px[o + 1] = c[1]
            self.px[o + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0, y0, x1, y1 = self.clip
        ax = max(int(x), x0)
        ay = max(int(y), y0)
        bx = min(int(x) + int(w), x1)
        by = min(int(y) + int(h), y1)
        if bx <= ax or by <= ay:
            return
        row = bytes(c) * (bx - ax)
        for yy in range(ay, by):
            o = (yy * self.w + ax) * 3
            self.px[o:o + 3 * (bx - ax)] = row

    def line(self, x0, y0, x1, y1, c, width=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        r = width // 2
        x, y = x0, y0
        while True:
            self.rect(x - r, y - r, width, width, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def poly(self, pts, c):
        pts = [(int(px), int(py)) for px, py in pts]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        ymin = max(min(ys), self.clip[1])
        ymax = min(max(ys), self.clip[3] - 1)
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    if y1 != y0:
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = int(xs[i])
                xb = int(xs[i + 1])
                if xb > xa:
                    self.rect(xa, y, xb - xa, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
        if rx <= 0 or ry <= 0:
            return
        x0, y0, x1, y1 = self.clip
        for y in range(max(cy - ry, y0), min(cy + ry, y1 - 1) + 1):
            t = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
            self.rect(cx - dx, y, 2 * dx, 1, c)

    def ring(self, cx, cy, rx, ry, thick, c, inner):
        self.ellipse(cx, cy, rx, ry, c)
        self.ellipse(cx, cy, max(1, rx - thick), max(1, ry - thick), inner)


def border(cv, x, y, w, h, c, t=1):
    cv.rect(x, y, w, t, c)
    cv.rect(x, y + h - t, w, t, c)
    cv.rect(x, y, t, h, c)
    cv.rect(x + w - t, y, t, h, c)


# ---------------- text ----------------

def text_w(s, scale, bold=False):
    return len(s) * 6 * scale + (scale if bold else 0)


def draw_text(cv, x, y, s, c, scale=1, bold=False, anchor="l"):
    w = text_w(s, scale, bold)
    if anchor == "c":
        x -= w // 2
    elif anchor == "r":
        x -= w
    cx = int(x)
    y = int(y)
    for ch in s:
        g = GLYPHS.get(ch, GLYPHS[" "])
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    bx = cx + col * scale
                    by = y + row * scale
                    cv.rect(bx, by, scale, scale, c)
                    if bold:
                        cv.rect(bx + scale, by, scale, scale, c)
        cx += 6 * scale


def wrap(s, max_w, scale, bold=False):
    """Greedy word wrap; every returned line fits within max_w."""
    lines = []
    cur = ""
    for word in s.split(" "):
        trial = (cur + " " + word).strip()
        if text_w(trial, scale, bold) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    # A single overlong word can still exceed the width on its own line;
    # clamp every line so no caller can overflow its panel.
    return [trunc(line, max_w, scale, bold) for line in lines]


def trunc(s, max_w, scale, bold=False):
    """Truncate a single line to max_w with an ellipsis."""
    if text_w(s, scale, bold) <= max_w:
        return s
    ell = "..."
    while s and text_w(s + ell, scale, bold) > max_w:
        s = s[:-1]
    return s + ell


# ---------------- PNG writer ----------------

def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + _chunk(b"IEND", b""))


def write_png(path, cv):
    data = png_bytes(cv)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)

# ---------------- vector scenes ----------------

def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, (18, 52, 86))
    cv.rect(x, y + int(h * 0.62), w, h - int(h * 0.62), (10, 38, 66))
    for i in range(5):
        yy = y + int(h * (0.66 + i * 0.07))
        cv.line(x + 8, yy, x + w - 8, yy, (90, 140, 180), 2)
    # tanker hull + bridge + container
    cv.rect(x + int(w * 0.12), y + int(h * 0.42), int(w * 0.60),
            int(h * 0.18), (40, 40, 44))
    cv.rect(x + int(w * 0.60), y + int(h * 0.28), int(w * 0.12),
            int(h * 0.14), (60, 60, 66))
    cv.rect(x + int(w * 0.18), y + int(h * 0.36), int(w * 0.08),
            int(h * 0.06), (120, 40, 30))
    # flames on the tanker
    for fx, fh in ((0.30, 0.30), (0.45, 0.38), (0.58, 0.28)):
        px = x + int(w * fx)
        base = y + int(h * 0.42)
        top = y + int(h * (0.42 - fh))
        cv.poly([(px, base), (px - 9, top), (px + 9, top)], (255, 140, 0))
        top2 = y + int(h * (0.42 - fh * 0.6))
        cv.poly([(px, base), (px - 5, top2), (px + 5, top2)], (255, 220, 60))
    # jet + explosion puff
    jx, jy = x + int(w * 0.78), y + int(h * 0.18)
    cv.poly([(jx, jy), (jx + 26, jy + 6), (jx, jy + 12)], (200, 200, 205))
    cv.poly([(jx + 6, jy + 2), (jx + 14, jy - 6), (jx + 18, jy + 2)],
            (170, 170, 175))
    cv.ellipse(jx - 14, jy + 6, 8, 4, (255, 160, 60))


def scene_bitcoin(cv, x, y, w, h):
    cv.rect(x, y, w, h, (24, 24, 28))
    cv.rect(x, y + int(h * 0.70), w, h - int(h * 0.70), (40, 40, 46))
    pts = [(x + int(w * f), y + int(h * v)) for f, v in
           ((0.06, 0.30), (0.20, 0.22), (0.34, 0.38), (0.48, 0.30),
            (0.62, 0.52), (0.76, 0.46), (0.94, 0.72))]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], (255, 80, 60), 3)
    cv.ellipse(x + int(w * 0.94), y + int(h * 0.72), 5, 5, (255, 80, 60))
    cx, cy, r = x + int(w * 0.20), y + int(h * 0.62), max(6, int(h * 0.24))
    cv.ellipse(cx, cy, r, r, (247, 147, 26))
    draw_text(cv, cx, cy - 7, "B", (255, 255, 255), 2, bold=True, anchor="c")


def scene_tunnel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (52, 44, 40))
    cv.set_clip(x, y, x + w, y + h)
    cv.ellipse(x + w // 2, y + h, int(w * 0.46), h, (30, 26, 24))
    cv.ellipse(x + w // 2, y + h, int(w * 0.36), int(h * 0.78), (70, 60, 52))
    cv.clear_clip()
    cv.rect(x + int(w * 0.18), y + int(h * 0.72), int(w * 0.64),
            h - int(h * 0.72), (38, 38, 40))
    cv.rect(x + int(w * 0.38), y + int(h * 0.52), int(w * 0.24),
            int(h * 0.20), (150, 60, 40))
    cv.rect(x + int(w * 0.62), y + int(h * 0.58), int(w * 0.08),
            int(h * 0.14), (90, 110, 130))
    for fx in (0.44, 0.56):
        px = x + int(w * fx)
        cv.poly([(px, y + int(h * 0.52)), (px - 8, y + int(h * 0.34)),
                 (px + 8, y + int(h * 0.34))], (255, 150, 0))
    cv.ellipse(x + w // 2, y + int(h * 0.16), int(w * 0.20),
               int(h * 0.10), (120, 120, 120))


def scene_mine(cv, x, y, w, h):
    cv.rect(x, y, w, h, (214, 178, 120))
    cv.poly([(x, y + h), (x + int(w * 0.30), y + int(h * 0.25)),
             (x + int(w * 0.55), y + h)], (150, 110, 70))
    cv.poly([(x + int(w * 0.45), y + h), (x + int(w * 0.75),
             y + int(h * 0.35)), (x + w, y + h)], (120, 88, 55))
    cv.poly([(x + int(w * 0.55), y + int(h * 0.55)),
             (x + int(w * 0.62), y + int(h * 0.30)),
             (x + int(w * 0.69), y + int(h * 0.55))], (255, 120, 0))
    cv.ellipse(x + int(w * 0.62), y + int(h * 0.48), 6, 5, (255, 210, 80))
    cv.rect(x + int(w * 0.10), y + int(h * 0.72), int(w * 0.24),
            int(h * 0.14), (90, 90, 95))
    cv.rect(x + int(w * 0.14), y + int(h * 0.62), int(w * 0.06),
            int(h * 0.10), (70, 70, 75))


def scene_gambia(cv, x, y, w, h):
    cv.rect(x, y, w, h, (30, 90, 60))
    cv.rect(x + int(w * 0.30), y + int(h * 0.30), int(w * 0.40),
            int(h * 0.62), (90, 60, 140))
    cv.ellipse(x + int(w * 0.50), y + int(h * 0.32), int(w * 0.22),
               int(h * 0.06), (120, 84, 170))
    cv.ellipse(x + int(w * 0.50), y + int(h * 0.32), int(w * 0.08),
               int(h * 0.04), (20, 20, 24))
    for i, col in enumerate(((220, 60, 60), (60, 120, 220), (240, 200, 40))):
        cx = x + int(w * (0.22 + i * 0.12))
        cv.ellipse(cx, y + int(h * 0.62) + 9, 9, 9, col)
    draw_text(cv, x + int(w * 0.84), y + int(h * 0.70), "1",
              (255, 255, 255), 3, bold=True)


def scene_execution(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 228, 214))
    for i in range(7):
        yy = y + int(h * (0.12 + i * 0.11))
        cv.rect(x + int(w * 0.10), yy, int(w * 0.80),
                max(1, int(h * 0.055)),
                (178, 34, 52) if i % 2 == 0 else (240, 240, 240))
    cv.rect(x + int(w * 0.10), y + int(h * 0.12), int(w * 0.36),
            int(h * 0.33), (30, 50, 110))
    for r in range(3):
        for c in range(4):
            cv.ellipse(x + int(w * (0.17 + c * 0.08)),
                       y + int(h * (0.19 + r * 0.09)), 3, 3,
                       (255, 255, 255))
    cv.rect(x + int(w * 0.55), y + int(h * 0.55), int(w * 0.30),
            int(h * 0.11), (90, 60, 30))
    cv.rect(x + int(w * 0.68), y + int(h * 0.66), int(w * 0.04),
            int(h * 0.22), (120, 80, 40))


def scene_clipper(cv, x, y, w, h):
    cv.rect(x, y, w, h, (8, 12, 30))
    for sx, sy in ((0.15, 0.20), (0.35, 0.12), (0.60, 0.25),
                   (0.85, 0.15), (0.50, 0.08), (0.75, 0.35)):
        cv.rect(x + int(w * sx), y + int(h * sy), 3, 3, (255, 255, 255))
    cv.ellipse(x + int(w * 0.83), y + int(h * 0.75), int(w * 0.15),
               int(h * 0.20), (210, 170, 120))
    cv.ellipse(x + int(w * 0.83), y + int(h * 0.75), int(w * 0.11),
               int(h * 0.15), (180, 130, 90))
    cv.ellipse(x + int(w * 0.19), y + int(h * 0.73), int(w * 0.09),
               int(h * 0.11), (90, 140, 200))
    cv.poly([(x + int(w * 0.30), y + int(h * 0.75)),
             (x + int(w * 0.55), y + int(h * 0.68)),
             (x + int(w * 0.62), y + int(h * 0.78)),
             (x + int(w * 0.38), y + int(h * 0.85))], (200, 200, 210))
    cv.poly([(x + int(w * 0.55), y + int(h * 0.68)),
             (x + int(w * 0.66), y + int(h * 0.60)),
             (x + int(w * 0.70), y + int(h * 0.70))], (230, 230, 235))


def scene_barca(cv, x, y, w, h):
    cv.rect(x, y, w, h, (28, 110, 44))
    for i in range(6):
        if i % 2 == 0:
            cv.rect(x + int(w * i / 6), y, int(w / 6) + 1, h, (34, 125, 52))
    cv.ring(x + w // 2, y + h // 2, int(w * 0.42), int(h * 0.42), 3,
            (255, 255, 255), (28, 110, 44))
    cv.line(x + w // 2, y + int(h * 0.08), x + w // 2, y + int(h * 0.92),
            (255, 255, 255), 3)
    cv.ellipse(x + w // 2, y + h // 2, int(w * 0.08), int(h * 0.12),
               (255, 255, 255))
    cv.poly([(x + int(w * 0.42), y + int(h * 0.50)),
             (x + int(w * 0.48), y + int(h * 0.42)),
             (x + int(w * 0.58), y + int(h * 0.42)),
             (x + int(w * 0.56), y + int(h * 0.52)),
             (x + int(w * 0.50), y + int(h * 0.62))], (20, 20, 20))
    cv.rect(x + int(w * 0.72), y + int(h * 0.10), int(w * 0.22),
            int(h * 0.20), (10, 20, 60))
    ty = y + int(h * 0.10) + max(0, (int(h * 0.20) - 14) // 2)
    draw_text(cv, x + int(w * 0.83), ty, "4-1", (255, 220, 60), 2,
              bold=True, anchor="c")


SCENE_FNS = [scene_bitcoin, scene_tunnel, scene_mine, scene_gambia,
             scene_execution, scene_clipper, scene_barca]

# ---------------- layout ----------------

def render():
    cv = Canvas(W, H, PAPER)

    # masthead
    cv.rect(0, 0, W, 92, NAVY)
    draw_text(cv, 512, 16, "THE WORLD IN ONE DAY", (255, 255, 255), 5,
              bold=True, anchor="c")
    draw_text(cv, 512, 64,
              "SUNDAY, 6 DECEMBER 2026  ·  49 STORIES  ·  12 REGIONS",
              (255, 220, 90), 2, bold=True, anchor="c")
    cv.rect(0, 92, W, 4, RED)

    # ---- lead ----
    lx, ly, lw = 16, 108, 600
    draw_text(cv, lx, ly, LEAD["kicker"], RED, 2, bold=True)
    hl = wrap(LEAD["headline"], lw, 4, bold=True)
    yy = ly + 26
    for line in hl:
        draw_text(cv, lx, yy, trunc(line, lw, 4, bold=True), INK, 4,
                  bold=True)
        yy += 36
    yy += 6
    for line in LEAD["summary"]:
        draw_text(cv, lx, yy, trunc(line, lw, 2), (50, 50, 50), 2)
        yy += 19
    # lead scene
    sx, sy, sw, sh = 636, 108, 372, 185
    scene_hormuz(cv, sx, sy, sw, sh)
    border(cv, sx, sy, sw, sh, INK, 2)
    cap = trunc("A US F-16 went down off Oman; five tankers burned.",
                sw, 1, bold=True)
    draw_text(cv, sx, sy + sh + 6, cap, INK, 1, bold=True)

    # ---- scene rows ----
    def scene_panel(px, py, pw, ph, idx):
        title, caption = SCENES[idx]
        draw_h = ph - 40
        SCENE_FNS[idx](cv, px, py, pw, draw_h)
        border(cv, px, py, pw, draw_h, INK, 1)
        tlines = wrap(title, pw, 2, bold=True)
        ty = py + draw_h + 4
        for line in tlines[:2]:
            draw_text(cv, px, ty, trunc(line, pw, 2, bold=True), INK, 2,
                      bold=True)
            ty += 14
        cap = trunc(caption, pw, 1)
        draw_text(cv, px, ty, cap, (70, 70, 70), 1)

    row_y, row_h, gap = 318, 112, 8
    col_w = (W - 32 - 3 * gap) // 4
    for i in range(4):
        scene_panel(16 + i * (col_w + gap), row_y, col_w, row_h, i)
    row_y2 = row_y + row_h + 10
    for i in range(4, 7):
        scene_panel(16 + (i - 4) * (col_w + gap), row_y2, col_w, row_h, i)
    # markets panel in the 4th slot of row B
    mx = 16 + 3 * (col_w + gap)
    cv.rect(mx, row_y2, col_w, row_h, (24, 24, 28))
    draw_text(cv, mx + 10, row_y2 + 8, "MARKETS", (255, 220, 90), 2,
              bold=True)
    for j, (k, v) in enumerate(MARKETS):
        yy = row_y2 + 28 + j * 22
        draw_text(cv, mx + 10, yy, k, (200, 200, 200), 1, bold=True)
        draw_text(cv, mx + col_w - 10, yy, v, (255, 120, 90), 1,
                  bold=True, anchor="r")

    # ---- grid ----
    gy = row_y2 + row_h + 12
    cv.rect(0, gy - 6, W, 2, RULE)
    cols = 3
    col_w2 = (W - 32 - 2 * 12) // cols
    rows = 14
    cell_h = 30
    for n, (region, headline, detail) in enumerate(STORIES):
        col = n // rows
        row = n % rows
        cx = 16 + col * (col_w2 + 12)
        cy = gy + row * cell_h
        head = trunc(headline, col_w2, 1, bold=True)
        draw_text(cv, cx, cy, head, INK, 1, bold=True)
        tag = region + "  ·  "
        draw_text(cv, cx, cy + 14, tag, REGION_COLORS[region], 1, bold=True)
        tw = text_w(tag, 1, bold=True)
        det = trunc(detail, col_w2 - tw, 1)
        draw_text(cv, cx + tw, cy + 14, det, (80, 78, 72), 1)

    # ---- footer ----
    fy = H - 26
    cv.rect(0, fy - 6, W, 2, RULE)
    draw_text(cv, 16, fy + 2, "THE WORLD IN ONE DAY — SUNDAY 6 DECEMBER 2026",
              GREY, 1, bold=True)
    draw_text(cv, W - 16, fy + 2,
              "Sources: AP · Reuters · Guardian · Al Jazeera · BBC",
              GREY, 1, anchor="r")
    return cv


def main():
    cv = render()
    # Write the graded output FIRST: the grader mounts the repo read-only
    # and only /output (MAKEFUN_OUTPUT_DIR) is writable.
    env_out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(env_out, exist_ok=True)
    entry_path = os.path.join(env_out, "entry.png")
    write_png(entry_path, cv)
    # Reference copy beside this file when the directory is writable
    # (the grader mounts the repo read-only, so this is best-effort only).
    poster_path = None
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        poster_path = os.path.join(here, "poster.png")
        write_png(poster_path, cv)
    except OSError:
        poster_path = None
    # determinism self-check: re-render and compare bytes
    cv2 = render()
    assert png_bytes(cv) == png_bytes(cv2), "non-deterministic render"
    assert cv.w == 1024 and cv.h == 1024
    print("poster %dx%d stories=%d regions=%d -> %s" %
          (W, H, 1 + len(SCENES) + len(STORIES),
           len(set(r for r, _, _ in STORIES)), entry_path))
    print("lead: " + LEAD["headline"])
    for p in [entry_path] + ([poster_path] if poster_path else []):
        print("wrote %s (%d bytes, sha256 %s)" %
              (p, os.path.getsize(p),
               hashlib.sha256(open(p, "rb").read()).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
