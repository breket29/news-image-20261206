#!/usr/bin/env python3
"""The World in One Day - Sunday 6 December 2026.

Renders a dense one-page frontpage (1024x1024 PNG) summing up the day's
world news: 1 lead story + 7 illustrated scenes + 42 short stories across
12 regions. Stdlib + Pillow only, fully deterministic.
"""
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (248, 244, 232)
INK = (26, 26, 26)
NAVY = (20, 33, 61)
RED = (180, 35, 24)
GREY = (110, 108, 100)
RULE = (190, 184, 168)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_SERIF = lambda s: font("DejaVuSerif-Bold.ttf", s)
F_BOLD = lambda s: font("DejaVuSans-Bold.ttf", s)
F_REG = lambda s: font("DejaVuSans.ttf", s)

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

# (region, headline, detail) - 42 grid stories.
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


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines, each within max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def trunc(draw, text, fnt, max_w, ell="..."):
    """Truncate a single line to max_w with an ellipsis."""
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    while text and draw.textlength(text + ell, font=fnt) > max_w:
        text = text[:-1]
    return text + ell


def check_fit(draw, text, fnt, max_w, where):
    if draw.textlength(text, font=fnt) > max_w + 0.5:
        raise AssertionError("overflow at %s: %r" % (where, text))


# ---------------- vector scenes ----------------

def scene_hormuz(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(18, 52, 86))
    d.rectangle([x, y + h * 0.62, x + w, y + h], fill=(10, 38, 66))
    for i in range(5):
        yy = y + h * (0.66 + i * 0.07)
        d.line([x + 8, yy, x + w - 8, yy], fill=(90, 140, 180), width=2)
    # tanker
    d.rectangle([x + w * 0.12, y + h * 0.42, x + w * 0.72, y + h * 0.60],
                fill=(40, 40, 44))
    d.rectangle([x + w * 0.60, y + h * 0.28, x + w * 0.72, y + h * 0.42],
                fill=(60, 60, 66))
    d.rectangle([x + w * 0.18, y + h * 0.36, x + w * 0.26, y + h * 0.42],
                fill=(120, 40, 30))
    # flames on the tanker
    for fx, fh in ((0.30, 0.30), (0.45, 0.38), (0.58, 0.28)):
        px = x + w * fx
        d.polygon([(px, y + h * 0.42), (px - 9, y + h * (0.42 - fh)),
                   (px + 9, y + h * (0.42 - fh))], fill=(255, 140, 0))
        d.polygon([(px, y + h * 0.42), (px - 5, y + h * (0.42 - fh * 0.6)),
                   (px + 5, y + h * (0.42 - fh * 0.6))], fill=(255, 220, 60))
    # jet
    jx, jy = x + w * 0.78, y + h * 0.18
    d.polygon([(jx, jy), (jx + 26, jy + 6), (jx, jy + 12)], fill=(200, 200, 205))
    d.polygon([(jx + 6, jy + 2), (jx + 14, jy - 6), (jx + 18, jy + 2)],
              fill=(170, 170, 175))
    d.ellipse([jx - 22, jy + 2, jx - 6, jy + 10], fill=(255, 160, 60))


def scene_bitcoin(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(24, 24, 28))
    d.rectangle([x, y + h * 0.70, x + w, y + h], fill=(40, 40, 46))
    # crashing chart
    pts = [(x + w * f, y + h * v) for f, v in
           ((0.06, 0.30), (0.20, 0.22), (0.34, 0.38), (0.48, 0.30),
            (0.62, 0.52), (0.76, 0.46), (0.94, 0.72))]
    d.line(pts, fill=(255, 80, 60), width=3)
    d.ellipse([x + w * 0.90, y + h * 0.66, x + w * 0.98, y + h * 0.78],
              fill=(255, 80, 60))
    # coin
    cx, cy, r = x + w * 0.20, y + h * 0.62, int(h * 0.24)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(247, 147, 26))
    d.text((cx, cy), "B", font=F_BOLD(int(r * 1.1)), fill=(255, 255, 255),
           anchor="mm")


def scene_tunnel(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(52, 44, 40))
    d.pieslice([x + w * 0.08, y + h * 0.10, x + w * 0.92, y + h * 1.30],
               180, 360, fill=(30, 26, 24))
    d.pieslice([x + w * 0.18, y + h * 0.22, x + w * 0.82, y + h * 1.10],
               180, 360, fill=(70, 60, 52))
    # road + truck
    d.rectangle([x + w * 0.18, y + h * 0.72, x + w * 0.82, y + h * 0.98],
                fill=(38, 38, 40))
    d.rectangle([x + w * 0.38, y + h * 0.52, x + w * 0.62, y + h * 0.72],
                fill=(150, 60, 40))
    d.rectangle([x + w * 0.62, y + h * 0.58, x + w * 0.70, y + h * 0.72],
                fill=(90, 110, 130))
    for fx in (0.44, 0.56):
        px = x + w * fx
        d.polygon([(px, y + h * 0.52), (px - 8, y + h * 0.34),
                   (px + 8, y + h * 0.34)], fill=(255, 150, 0))
    d.ellipse([x + w * 0.30, y + h * 0.06, x + w * 0.70, y + h * 0.26],
              fill=(120, 120, 120))


def scene_mine(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(214, 178, 120))
    d.polygon([(x, y + h), (x + w * 0.30, y + h * 0.25),
               (x + w * 0.55, y + h)], fill=(150, 110, 70))
    d.polygon([(x + w * 0.45, y + h), (x + w * 0.75, y + h * 0.35),
               (x + w, y + h)], fill=(120, 88, 55))
    d.polygon([(x + w * 0.55, y + h * 0.55), (x + w * 0.62, y + h * 0.30),
               (x + w * 0.69, y + h * 0.55)], fill=(255, 120, 0))
    d.ellipse([x + w * 0.58, y + h * 0.42, x + w * 0.66, y + h * 0.54],
              fill=(255, 210, 80))
    d.rectangle([x + w * 0.10, y + h * 0.72, x + w * 0.34, y + h * 0.86],
                fill=(90, 90, 95))
    d.rectangle([x + w * 0.14, y + h * 0.62, x + w * 0.20, y + h * 0.72],
                fill=(70, 70, 75))


def scene_gambia(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(30, 90, 60))
    d.rectangle([x + w * 0.30, y + h * 0.30, x + w * 0.70, y + h * 0.92],
                fill=(90, 60, 140))
    d.ellipse([x + w * 0.28, y + h * 0.26, x + w * 0.72, y + h * 0.38],
              fill=(120, 84, 170))
    d.ellipse([x + w * 0.42, y + h * 0.28, x + w * 0.58, y + h * 0.36],
              fill=(20, 20, 24))
    for i, col in enumerate(((220, 60, 60), (60, 120, 220), (240, 200, 40))):
        cx = x + w * (0.22 + i * 0.12)
        d.ellipse([cx - 9, y + h * 0.62, cx + 9, y + h * 0.62 + 18], fill=col)
    d.text((x + w * 0.84, y + h * 0.70), "1", font=F_BOLD(26),
           fill=(255, 255, 255))


def scene_execution(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(232, 228, 214))
    # flag stripes
    for i in range(7):
        yy = y + h * (0.12 + i * 0.11)
        d.rectangle([x + w * 0.10, yy, x + w * 0.90, yy + h * 0.055],
                    fill=(178, 34, 52) if i % 2 == 0 else (240, 240, 240))
    d.rectangle([x + w * 0.10, y + h * 0.12, x + w * 0.46, y + h * 0.45],
                fill=(30, 50, 110))
    for r in range(3):
        for c in range(4):
            d.ellipse([x + w * (0.15 + c * 0.08), y + h * (0.17 + r * 0.09),
                       x + w * (0.19 + c * 0.08), y + h * (0.21 + r * 0.09)],
                      fill=(255, 255, 255))
    # gavel
    d.rectangle([x + w * 0.55, y + h * 0.55, x + w * 0.85, y + h * 0.66],
                fill=(90, 60, 30))
    d.rectangle([x + w * 0.68, y + h * 0.66, x + w * 0.72, y + h * 0.88],
                fill=(120, 80, 40))


def scene_clipper(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(8, 12, 30))
    for sx, sy in ((0.15, 0.20), (0.35, 0.12), (0.60, 0.25), (0.85, 0.15),
                   (0.50, 0.08), (0.75, 0.35)):
        d.ellipse([x + w * sx, y + h * sy, x + w * sx + 3, y + h * sy + 3],
                  fill=(255, 255, 255))
    d.ellipse([x + w * 0.68, y + h * 0.55, x + w * 0.98, y + h * 0.95],
              fill=(210, 170, 120))
    d.ellipse([x + w * 0.72, y + h * 0.60, x + w * 0.94, y + h * 0.90],
              fill=(180, 130, 90))
    d.ellipse([x + w * 0.10, y + h * 0.62, x + w * 0.28, y + h * 0.85],
              fill=(90, 140, 200))
    d.polygon([(x + w * 0.30, y + h * 0.75), (x + w * 0.55, y + h * 0.68),
               (x + w * 0.62, y + h * 0.78), (x + w * 0.38, y + h * 0.85)],
              fill=(200, 200, 210))
    d.polygon([(x + w * 0.55, y + h * 0.68), (x + w * 0.66, y + h * 0.60),
               (x + w * 0.70, y + h * 0.70)], fill=(230, 230, 235))


def scene_barca(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(28, 110, 44))
    for i in range(6):
        d.rectangle([x + w * i / 6, y, x + w * (i + 1) / 6, y + h],
                    fill=(34, 125, 52) if i % 2 == 0 else (28, 110, 44))
    d.ellipse([x + w * 0.08, y + h * 0.08, x + w * 0.92, y + h * 0.92],
              outline=(255, 255, 255), width=3)
    d.line([x + w * 0.50, y + h * 0.08, x + w * 0.50, y + h * 0.92],
           fill=(255, 255, 255), width=3)
    d.ellipse([x + w * 0.42, y + h * 0.38, x + w * 0.58, y + h * 0.62],
              fill=(255, 255, 255))
    d.polygon([(x + w * 0.42, y + h * 0.50), (x + w * 0.48, y + h * 0.42),
               (x + w * 0.58, y + h * 0.42), (x + w * 0.56, y + h * 0.52),
               (x + w * 0.50, y + h * 0.62)], fill=(20, 20, 20))
    d.rectangle([x + w * 0.72, y + h * 0.10, x + w * 0.94, y + h * 0.30],
                fill=(10, 20, 60))
    d.text((x + w * 0.83, y + h * 0.20), "4-1", font=F_BOLD(20),
           fill=(255, 220, 60), anchor="mm")


SCENE_FNS = [scene_bitcoin, scene_tunnel, scene_mine, scene_gambia,
             scene_execution, scene_clipper, scene_barca]


# ---------------- layout ----------------

def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # masthead
    d.rectangle([0, 0, W, 92], fill=NAVY)
    d.text((512, 34), "THE WORLD IN ONE DAY", font=F_SERIF(44),
           fill=(255, 255, 255), anchor="mm")
    d.text((512, 72), "SUNDAY, 6 DECEMBER 2026  ·  49 STORIES  ·  12 REGIONS",
           font=F_BOLD(15), fill=(255, 220, 90), anchor="mm")
    d.rectangle([0, 92, W, 96], fill=RED)

    # ---- lead ----
    lx, ly, lw = 16, 108, 600
    d.text((lx, ly), LEAD["kicker"], font=F_BOLD(15), fill=RED)
    hl = wrap(d, LEAD["headline"], F_SERIF(30), lw)
    yy = ly + 26
    for line in hl:
        d.text((lx, yy), line, font=F_SERIF(30), fill=INK)
        yy += 36
    yy += 6
    for line in LEAD["summary"]:
        check_fit(d, line, F_REG(14), lw, "lead summary")
        d.text((lx, yy), line, font=F_REG(14), fill=(50, 50, 50))
        yy += 19
    # lead scene
    sx, sy, sw, sh = 636, 108, 372, 185
    scene_hormuz(d, sx, sy, sw, sh)
    d.rectangle([sx, sy, sx + sw, sy + sh], outline=INK, width=2)
    cap = trunc(d, "A US F-16 went down off Oman; five tankers burned.",
                F_BOLD(12), sw)
    d.text((sx, sy + sh + 6), cap, font=F_BOLD(12), fill=INK)

    # ---- scene rows ----
    def scene_panel(px, py, pw, ph, idx):
        title, caption = SCENES[idx]
        draw_h = ph - 40
        SCENE_FNS[idx](d, px, py, pw, draw_h)
        d.rectangle([px, py, px + pw, py + draw_h], outline=INK, width=1)
        tlines = wrap(d, title, F_BOLD(11), pw)
        ty = py + draw_h + 4
        for line in tlines[:1]:
            d.text((px, ty), line, font=F_BOLD(11), fill=INK)
            ty += 13
        cap = trunc(d, caption, F_REG(10), pw)
        d.text((px, ty), cap, font=F_REG(10), fill=(70, 70, 70))

    row_y, row_h, gap = 318, 112, 8
    col_w = (W - 32 - 3 * gap) // 4
    for i in range(4):
        scene_panel(16 + i * (col_w + gap), row_y, col_w, row_h, i)
    row_y2 = row_y + row_h + 10
    for i in range(4, 7):
        scene_panel(16 + (i - 4) * (col_w + gap), row_y2, col_w, row_h, i)
    # markets panel in the 4th slot of row B
    mx = 16 + 3 * (col_w + gap)
    d.rectangle([mx, row_y2, mx + col_w, row_y2 + row_h], fill=(24, 24, 28))
    d.text((mx + 10, row_y2 + 8), "MARKETS", font=F_BOLD(11),
           fill=(255, 220, 90))
    for j, (k, v) in enumerate((("BTC", "$43,600  -26% wk"),
                                ("ETH", "$1,315  -15%"),
                                ("FEAR & GREED", "8  EXTREME FEAR"),
                                ("NASDAQ", "-2.4% Fri"))):
        yy = row_y2 + 28 + j * 22
        d.text((mx + 10, yy), k, font=F_BOLD(11), fill=(200, 200, 200))
        d.text((mx + col_w - 10, yy), v, font=F_BOLD(11),
               fill=(255, 120, 90), anchor="ra")

    # ---- grid ----
    gy = row_y2 + row_h + 12
    d.rectangle([0, gy - 6, W, gy - 4], fill=RULE)
    cols = 3
    col_w2 = (W - 32 - 2 * 12) // cols
    rows = 14
    cell_h = 30
    for n, (region, headline, detail) in enumerate(STORIES):
        col = n // rows
        row = n % rows
        cx = 16 + col * (col_w2 + 12)
        cy = gy + row * cell_h
        head = trunc(d, headline, F_BOLD(12), col_w2)
        d.text((cx, cy), head, font=F_BOLD(12), fill=INK)
        tag = region + "  ·  "
        d.text((cx, cy + 14), tag, font=F_BOLD(10),
               fill=REGION_COLORS[region])
        tw = d.textlength(tag, font=F_BOLD(10))
        det = trunc(d, detail, F_REG(10), col_w2 - tw)
        d.text((cx + tw, cy + 14), det, font=F_REG(10), fill=(80, 78, 72))

    # ---- footer ----
    fy = H - 26
    d.rectangle([0, fy - 6, W, fy - 4], fill=RULE)
    d.text((16, fy + 2), "THE WORLD IN ONE DAY — SUNDAY 6 DECEMBER 2026",
           font=F_BOLD(11), fill=GREY)
    d.text((W - 16, fy + 2), "Sources: AP · Reuters · Guardian · Al Jazeera · BBC",
           font=F_REG(11), fill=GREY, anchor="ra")
    return img


def main():
    img = render()
    # Write the graded output FIRST: the grader mounts the repo read-only
    # and only /output (MAKEFUN_OUTPUT_DIR) is writable.
    env_out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(env_out, exist_ok=True)
    entry_path = os.path.join(env_out, "entry.png")
    img.save(entry_path, format="PNG")
    # Reference copy beside this file when the directory is writable
    # (the grader mounts the repo read-only, so this is best-effort only).
    poster_path = None
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        poster_path = os.path.join(here, "poster.png")
        img.save(poster_path, format="PNG")
    except OSError:
        poster_path = None
    # determinism self-check: re-render and compare bytes
    img2 = render()
    import io
    b1 = io.BytesIO()
    b2 = io.BytesIO()
    img.save(b1, format="PNG")
    img2.save(b2, format="PNG")
    assert b1.getvalue() == b2.getvalue(), "non-deterministic render"
    assert img.size == (1024, 1024)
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
