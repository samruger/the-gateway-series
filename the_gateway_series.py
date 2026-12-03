#!/usr/bin/env python3
"""
THE GATEWAY SERIES

42 wallpapers (1920x1080) built from the head-in-planes drawing (Exhibit 2) in the 1983 Army report
"Analysis and Assessment of Gateway Process". Every page of the report has at least one piece, and
each piece carries a quote from its page with the page number.

A piece's number IS its page: 06 quotes page 6, M1 and M2 the two cover-memo pages. Where one page has
more than one piece they are lettered (06A, 06B, 06C). Sorted by number, the series reads in page order.

usage:
    ./make_figures.sh                                  once: cuts ./figures out of the report PDF
    python3 the_gateway_series.py OUTDIR               render all 42
    python3 the_gateway_series.py OUTDIR 06b M1        render only pieces 06B and M1

    figures/head.png   the Exhibit 2 head-in-planes drawing on a 1000x1500 canvas (the coordinates
                       below are measured in it); every piece uses it
    figures/ex*.png    the report's other exhibits; needed by pieces
                       01, 02, 03, 06B, 08B, 10, 13, 14C, 15, 16, 17 and 25

How the pictures are made
-------------------------
Everything is drawn with Pillow on 1920x1080 canvases, using two kinds of image:

  * "L" images (one grey channel, 0-255) used as MASKS: white means "draw here", black "don't",
    grey "a bit". Rings, waves, the head's line drawing... are all built as masks first.
  * "RGB" images: the picture itself.

A piece builds its masks, turns each into colour (colorize / lay / glow) and ADDS the layers onto a
dark background, the way light adds up on a screen. It finishes with film grain and no_white(),
which keeps highlights from going pure white (the series stays in teal / lavender).

Two styles:

  RISO  imitates a risograph print: dark paper, three inks (blue, pink, teal) printed as halftone
        dots on grids rotated to different angles, each ink slightly off register.
        Helpers: riso_paper, halftone, lay, riso_head, riso_fig, reg_marks, riso_footer.
  NEON  a dark sky with glowing line work, the head's left half magenta and right half cyan.
        Helpers: neon_bg, glow, neon_head, neon_fig, neon_line, neon_label, neon_finish.

Layout of this file
-------------------
  settings and small image helpers
  Place: puts the source drawing anywhere on screen at any size
  The pieces are defined in the order they were made, not in page order (each one's header gives
  its number). SERIES at the bottom lists them in page order.
  the first nine pieces, with the halftone and shared riso / neon helpers defined along the way
  figure helpers + the pieces that trace the report's exhibits
  more shared helpers + the Exhibit 1 pieces and others, 08C (the mosaic), then the cover memo and
  the remaining pages 2-28
  SERIES: the list of all pieces, and the loop that renders, labels and saves them
"""
import sys, os, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageOps, ImageFont

# command line: the output folder, and optionally which piece numbers to render
OUT = sys.argv[1]
WHICH = [w.upper() for w in sys.argv[2:]]
FIGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")   # made by make_figures.sh
SRC = os.path.join(FIGS, "head.png")          # the head-in-planes drawing
W, H = 1920, 1080                             # screen size of every wallpaper

# --- where things are in the head drawing (pixel coordinates in figures/head.png) ---
CX0, CY0, CX1, CY1 = 30, 60, 985, 792         # the box that holds the drawing; everything else is cropped off
# the three planes, each as its four corners:
FRONT = [(165, 178), (785, 127), (790, 590), (165, 682)]    # the upright plane facing us
SIDE = [(262, 82), (668, 222), (668, 778), (262, 500)]      # the upright plane running back through the head
FLAT = [(48, 295), (612, 243), (963, 455), (300, 580)]      # the horizontal plane through the head
HEAD = (288, 212, 612, 592)                   # box around the head itself (x0, y0, x1, y1)
MID_X = 465                                   # front/side plane intersection (the head's midline)

# palette: the colours of the original synthwave wallpaper (koi, palms and grid)
TEAL, CYAN, LAV = (51, 147, 163), (70, 185, 212), (150, 105, 200)
PINK, BLUE, NAVY = (196, 44, 168), (44, 70, 196), (6, 8, 30)
FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"   # every label uses this font

# shorthands used everywhere
add = ImageChops.add                                     # add two images, like two lights on one spot
L0 = lambda: Image.new("L", (W, H), 0)                   # a blank (all black) full-screen mask
RGB = lambda c=(0, 0, 0): Image.new("RGB", (W, H), c)    # a full-screen image of one colour

# =============================================================================
# small image helpers
# =============================================================================

def colorize(mask, rgb):
    """Paint `rgb` wherever `mask` is white (grey = partly); black everywhere else."""
    return Image.composite(RGB(rgb), RGB(), mask)

def glow(layer, radii):
    """Bloom: blur `layer` at several sizes and add the blurs up.
    `radii` is ((blur radius, strength), ...), e.g. ((2, 0.8), (9, 0.5)) = a tight bright glow plus a wide soft one.
    """
    acc = RGB()
    for r, g in radii:
        acc = add(acc, layer.filter(ImageFilter.GaussianBlur(r)).point(lambda v, g=g: int(v * g)))
    return acc

def grain(img, amt=22, scale=2, seed=1):
    """Film grain: add and subtract smoothed random noise. A bigger `scale` makes coarser grain."""
    random.seed(seed)
    n = Image.effect_noise((W // scale, H // scale), amt).resize((W, H), Image.BILINEAR)
    pos = Image.merge("RGB", [n.point(lambda v: max(0, v - 128) // 3)] * 3)
    neg = Image.merge("RGB", [n.point(lambda v: max(0, 128 - v) // 3)] * 3)
    return ImageChops.subtract(add(img, pos), neg)

def fringe(img, d=3):
    """Colour fringing: shift red left and blue right by `d` px, like a cheap lens or a worn tape."""
    r, g, b = img.split()
    return Image.merge("RGB", (ImageChops.offset(r, -d, 0), g, ImageChops.offset(b, d, 0)))

def vignette(img, strength=150):
    """Darken the edges and corners; `strength` (0-255) is how dark they get."""
    v = L0()
    ImageDraw.Draw(v).ellipse((-W * 0.15, -H * 0.25, W * 1.15, H * 1.25), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(220)).point(lambda x: 255 - strength + x * strength // 255)
    return ImageChops.multiply(img, Image.merge("RGB", [v] * 3))

def no_white(img, knee=110, tint=(120, 185, 205)):
    """Keep highlights from going pure white: wherever all three channels are above `knee`
    (close to white), tint the pixel with `tint` instead. Every piece ends with this.
    """
    r, g, b = img.split()
    mn = ImageChops.darker(r, ImageChops.darker(g, b))
    m = mn.point(lambda v: 0 if v < knee else min(255, int((v - knee) * 2.5)))
    return Image.composite(ImageChops.multiply(img, RGB(tint)), img, m)

def fbm(seed, scales=((160, 0.5), (60, 0.3), (18, 0.2)), contrast=2):
    """Cloudy noise: random noise at several scales blended together (fractal Brownian motion).
    Used for haze, paper texture and uneven ink. `scales` is ((cell size, blend weight), ...).
    """
    random.seed(seed)
    acc = None
    for f, w in scales:
        n = Image.effect_noise((max(2, W // f), max(2, H // f)), 80).resize((W, H), Image.BICUBIC)
        acc = n if acc is None else Image.blend(acc, n, w)
    return ImageOps.autocontrast(acc, cutoff=contrast)

def lerp(c0, c1, t):
    """Blend two colours: t=0 gives c0, t=1 gives c1, 0.5 halfway between."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c0, c1))

def vgradient(top, bottom):
    """A full-screen vertical gradient from the `top` colour to the `bottom` colour."""
    g = RGB()
    d = ImageDraw.Draw(g)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / (H - 1)))
    return g

# the source drawing, loaded once: cropped to the art and inverted so the lines are white (a mask)
INK_SRC = Image.open(SRC).convert("L")
INK_SRC = ImageOps.invert(INK_SRC.crop((CX0, CY0, CX1, CY1)))          # white ink on black

class Place:
    """Where to put the source drawing on screen.

    Place(cx, cy, h) puts the centre of the drawing at screen point (cx, cy), scaled to h px tall.
    Its methods return full-screen masks (or screen points) for that placement, so the same
    head-in-planes can be drawn at any size, anywhere, as many times as a piece needs.
    """
    def __init__(self, cx, cy, h):
        self.s = h / (CY1 - CY0)
        self.w, self.h = int((CX1 - CX0) * self.s), int(h)
        self.ox, self.oy = int(cx - self.w / 2), int(cy - self.h / 2)
    def pt(self, x, y):
        # a point in source-scan pixels -> the same point on screen
        return (self.ox + (x - CX0) * self.s, self.oy + (y - CY0) * self.s)
    def pts(self, ps):
        # a list of points, converted the same way
        return [self.pt(*p) for p in ps]
    def ink(self, thr=105, gain=2.2, blur=0.45):
        # the line drawing as a mask. thr: how much faint grey to drop (higher = thinner lines);
        # gain: how quickly lines reach full white; blur: softens them after scaling
        i = INK_SRC.point(lambda v: 0 if v < 70 else min(255, int((v - 70) * 1.6)))
        i = i.resize((self.w, self.h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
        i = i.point(lambda v: 0 if v < thr else min(255, int((v - thr) * gain)))
        c = L0(); c.paste(i, (self.ox, self.oy))
        return c
    def head(self, blur=10, grow=1.0):
        # a soft oval over the head; grow > 1 makes it bigger. Used for dark patches and pink masses
        x0, y0 = self.pt(*HEAD[:2]); x1, y1 = self.pt(*HEAD[2:])
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * grow, (y1 - y0) / 2 * grow
        m = L0(); ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m
    def poly(self, poly, fill=255):
        # one plane (FRONT, SIDE or FLAT) filled in, at strength `fill`
        m = L0(); ImageDraw.Draw(m).polygon(self.pts(poly), fill=fill)
        return m
    def outline(self, poly, width=3):
        # just the edge of one plane
        m = L0(); p = self.pts(poly)
        ImageDraw.Draw(m).line(p + [p[0]], fill=255, width=width, joint="curve")
        return m

def save(img, name):
    """Write `img` as OUT/<name>.jpg."""
    path = os.path.join(OUT, name + ".jpg")
    img.save(path, quality=95)
    print("wrote", path)

# =============================================================================
# 23A. HEMISPHERIC SYNC - two tones, one from each side, beating where they meet
# =============================================================================
def hemisync():
    """23A HEMISPHERIC SYNC (neon, quote page 23).
    A tone comes in from each side (magenta from the left, cyan from the right) at slightly different
    wavelengths; inside the head they become one beating wave. The head's left half glows magenta, its
    right half cyan, with Exhibit 2's own labels along the bottom.
    """
    P = Place(960, 545, 800)
    img = vgradient((8, 6, 34), (4, 4, 20))
    neb = fbm(3)
    img = add(img, colorize(neb.point(lambda v: v * 28 // 255), (60, 30, 120)))
    hx, hy = P.pt(MID_X, 400)
    # resonance rings
    rings = L0(); rd = ImageDraw.Draw(rings)
    for i in range(1, 26):
        r = 60 * i ** 1.12
        rd.ellipse((hx - r, hy - r * 0.92, hx + r, hy + r * 0.92), outline=int(70 * (1 - i / 28)), width=2)
    img = add(img, colorize(rings.filter(ImageFilter.GaussianBlur(1.2)), (120, 90, 210)))
    # waves: left tone (magenta) and right tone (cyan), slightly different frequencies
    waves_l, waves_r, beat = L0(), L0(), L0()
    dl, dr_, db = ImageDraw.Draw(waves_l), ImageDraw.Draw(waves_r), ImageDraw.Draw(beat)
    f1, f2 = 2 * math.pi / 118, 2 * math.pi / 112          # two slightly different wavelengths (px)
    for k in range(7):
        yb = hy + (k - 3) * 46
        amp = 22 - abs(k - 3) * 4
        L, R = [], []
        for x in range(0, W + 4, 4):
            dist = abs(x - hx) / (W / 2)
            a = amp * (0.25 + 0.75 * dist)
            if x <= hx:
                L.append((x, yb + a * math.sin(f1 * x + k * 0.6)))
            if x >= hx:
                R.append((x, yb + a * math.sin(f2 * x + k * 0.6)))
        fade = int(200 - abs(k - 3) * 40)
        dl.line(L, fill=fade, width=3); dr_.line(R, fill=fade, width=3)
    # the beat: sum of both tones, drawn through the head
    B = []
    for x in range(int(hx - 520), int(hx + 520), 2):
        env = math.cos((f1 - f2) / 2 * (x - hx) * 6)
        B.append((x, hy + 30 * env * math.sin((f1 + f2) / 2 * x * 3)))
    db.line(B, fill=220, width=2)
    beat = ImageChops.multiply(beat, P.head(30, 1.25))
    # left half of the screen fades the left tone in, right half the right tone
    img = add(img, glow(colorize(waves_l, PINK), ((2, 1.0), (10, 0.6))))
    img = add(img, glow(colorize(waves_r, CYAN), ((2, 1.0), (10, 0.6))))
    # head: dark core so the waves pass behind it
    hm = P.head(18, 1.02)
    img = Image.composite(RGB((7, 6, 30)), img, hm.point(lambda v: v * 92 // 100))
    img = add(img, glow(colorize(beat, LAV), ((1.5, 0.9), (8, 0.6))))
    # planes, faint
    for poly, c in ((SIDE, PINK), (FRONT, CYAN), (FLAT, BLUE)):
        img = add(img, colorize(P.poly(poly, 22), c))
        img = add(img, glow(colorize(P.outline(poly, 2), lerp(c, (150, 170, 210), 0.3)), ((1, 0.7), (6, 0.4))))
    # the drawing: left hemisphere magenta, right hemisphere cyan
    ink = P.ink()
    split = L0(); ImageDraw.Draw(split).rectangle((0, 0, P.pt(MID_X, 0)[0], H), fill=255)
    split = split.filter(ImageFilter.GaussianBlur(6))
    tint = Image.composite(RGB((215, 80, 185)), RGB((80, 200, 225)), split)
    inkc = ImageChops.multiply(Image.merge("RGB", [ink] * 3), tint)
    img = add(img, glow(inkc, ((2, 0.8), (9, 0.5), (30, 0.25))))
    img = Image.composite(inkc, img, ink.point(lambda v: v * 85 // 100))
    # midline
    ml = L0()
    x_mid = P.pt(MID_X, 0)[0]
    ImageDraw.Draw(ml).line([(x_mid, P.pt(0, 120)[1]), (x_mid, P.pt(0, 700)[1])], fill=120, width=2)
    img = add(img, glow(colorize(ml, LAV), ((1, 0.8), (12, 0.5))))
    # labels
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 19)
    small = mono(14)
    d.text((90, H - 150), "LEFT HEMISPHERE CONSCIOUSNESS GRID", font=f, fill=(190, 70, 165))
    for i, ln in enumerate(("acts like the mind's computer software to reduce", "input from right hemisphere to verbal symbols and concepts.")):
        d.text((90, H - 120 + i * 20), ln, font=small, fill=(140, 60, 130))
    rx = W - 90 - d.textlength("RIGHT HEMISPHERE CONSCIOUSNESS GRID", font=f)
    d.text((rx, H - 150), "RIGHT HEMISPHERE CONSCIOUSNESS GRID", font=f, fill=(70, 175, 205))
    for i, ln in enumerate(("reduces three dimensional holographic image", "to two dimensional go/no go …")):
        d.text((rx, H - 120 + i * 20), ln, font=small, fill=(55, 135, 160))
    cw = d.textlength("CONSCIOUSNESS ENERGY GRID", font=f)
    d.text((W // 2 - cw / 2, H - 92), "CONSCIOUSNESS ENERGY GRID", font=f, fill=(140, 110, 195))
    page_quote(img, 120, 110, 23, "\u201csynchronization of the two brain hemisphere wave patterns\u201d", 'neon', 36)
    img = vignette(grain(fringe(img, 2), 20, 2, 5), 120)
    return no_white(img)

# =============================================================================
# 20A. RISO - three misregistered inks, halftone, echoes of the head
# =============================================================================
def halftone(intensity, cell, angle, maxr=None, seed=0):
    """Turn a grey mask into halftone dots, the way a printer does.
    The screen is covered by a grid of `cell` px, rotated by `angle` (radians: each ink uses its own angle,
    as in real printing). Each grid point gets one dot whose area follows the brightness under it;
    `maxr` is the radius of a full-strength dot. Returns a mask of the dots.
    """
    maxr = maxr or cell * 0.62
    out = L0(); d = ImageDraw.Draw(out)
    small = intensity.resize((W // 2, H // 2), Image.BILINEAR)
    px = small.load()
    ca, sa = math.cos(angle), math.sin(angle)
    R = int(math.hypot(W, H) / cell) + 2
    for i in range(-R, R):
        for j in range(-R, R):
            u, v = i * cell, j * cell
            x, y = W / 2 + u * ca - v * sa, H / 2 + u * sa + v * ca
            if 0 <= x < W and 0 <= y < H:
                t = px[int(x) // 2, int(y) // 2] / 255
                if t > 0.03:
                    r = maxr * math.sqrt(t)
                    d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return out

def riso():
    """20A RISO (quote page 20).
    The first riso piece: the head-in-planes printed in three inks, with fading halftone echoes of the head
    to its left. Its own INKS and lay() are the originals the shared riso helpers below were copied from.
    """
    paper = RGB((22, 18, 36))
    paper = add(paper, colorize(fbm(11, ((40, 0.5), (6, 0.5))).point(lambda v: v * 14 // 255), (40, 35, 60)))
    INKS = {"blue": (46, 92, 210), "pink": (232, 62, 150), "teal": (48, 170, 170)}
    def lay(img, mask, ink, dx, dy, op=230):
        """Print one ink onto the paper.
        The mask is shifted by (dx, dy) to imitate misregistration, scaled by op/255 (ink strength),
        coloured and added. On dark paper the inks add up like light.
        """
        m = ImageChops.offset(mask, dx, dy).point(lambda v: v * op // 255)
        return add(img, colorize(m, ink))                    # inks add like light on dark paper
    img = paper
    P = Place(1180, 540, 860)
    # echoes of the head, marching left, fading
    for n, (cx, a) in enumerate(((560, 0.22), (330, 0.12), (130, 0.06))):
        E = Place(cx, 540, 860 - n * 90)
        e = ImageChops.multiply(E.head(14, 1.0), E.ink(90, 2, 1.2).filter(ImageFilter.MaxFilter(3)))
        e = add(e, E.head(30, 1.0).point(lambda v: v * 60 // 255))
        img = lay(img, halftone(e.point(lambda v: int(v * a * 3.2)), 10, math.radians(75), seed=n), INKS["pink"], 0, 0, 150)
    # blue: the planes, as tonal halftone
    blue = L0()
    for poly, t in ((FLAT, 150), (FRONT, 105), (SIDE, 70)):
        blue = ImageChops.lighter(blue, ImageChops.multiply(P.poly(poly, t), fbm(30 + t).point(lambda v: 140 + v * 115 // 255)))
    img = lay(img, halftone(blue.filter(ImageFilter.GaussianBlur(3)), 9, math.radians(15)), INKS["blue"], -5, 3)
    # pink: head mass with a soft falloff
    hm = P.head(40, 1.05)
    img = lay(img, halftone(hm.point(lambda v: v * 150 // 255), 8, math.radians(45)), INKS["pink"], 4, -2, 200)
    # teal: the line drawing, solid, misregistered
    ink = P.ink(95, 2.4, 0.6)
    img = lay(img, ink, INKS["teal"], 0, 0, 240)
    img = lay(img, ink, INKS["pink"], 6, 4, 70)               # ghost pass
    # plane edges in blue ink, a little off register
    edge = L0()
    for poly in (FRONT, SIDE, FLAT):
        edge = ImageChops.lighter(edge, P.outline(poly, 4))
    img = lay(img, edge, INKS["blue"], -3, 5, 230)
    # print marks: registration crosses + colour strip
    d = ImageDraw.Draw(img)
    for (x, y) in ((70, 70), (W - 70, 70), (70, H - 70), (W - 70, H - 70)):
        for c, o in ((INKS["teal"], 0), (INKS["pink"], 3), (INKS["blue"], -3)):
            d.ellipse((x - 14 + o, y - 14, x + 14 + o, y + 14), outline=c, width=2)
            d.line([(x - 22 + o, y), (x + 22 + o, y)], fill=c, width=2)
            d.line([(x + o, y - 22), (x + o, y + 22)], fill=c, width=2)
    page_quote(img, 120, 110, 20, "\u201csince consciousness is the source of all reality, our thoughts have the power to influence the development of reality in time-space\u201d", "riso", 36, plate=True)
    riso_footer(img, "3 · INK · RISO")
    img = grain(img, 26, 1, 7)
    return no_white(img, 120)

# =============================================================================
# shared bits for the series
# =============================================================================
INKS = {"blue": (46, 92, 210), "pink": (232, 62, 150), "teal": (48, 170, 170)}

def riso_paper(seed=11):
    """Riso 'paper': a near-black violet with a faint cloudy texture."""
    return add(RGB((22, 18, 36)), colorize(fbm(seed, ((40, 0.5), (6, 0.5))).point(lambda v: v * 14 // 255), (40, 35, 60)))

def lay(img, mask, ink, dx=0, dy=0, op=230):
    m = ImageChops.offset(mask, dx, dy).point(lambda v: v * op // 255)
    return add(img, colorize(m, ink))

def reg_marks(img):
    """The registration crosses in the four corners, one per ink, slightly apart."""
    d = ImageDraw.Draw(img)
    for (x, y) in ((70, 70), (W - 70, 70), (70, H - 70), (W - 70, H - 70)):
        for c, o in ((INKS["teal"], 0), (INKS["pink"], 3), (INKS["blue"], -3)):
            d.ellipse((x - 14 + o, y - 14, x + 14 + o, y + 14), outline=c, width=2)
            d.line([(x - 22 + o, y), (x + 22 + o, y)], fill=c, width=2)
            d.line([(x + o, y - 22), (x + o, y + 22)], fill=c, width=2)

def riso_footer(img, text):
    """Bottom left of a riso piece: three ink swatches and the footer text on a dark plate."""
    d = ImageDraw.Draw(img)
    for i, c in enumerate(INKS.values()):
        d.rectangle((120 + i * 46, H - 82, 156 + i * 46, H - 64), fill=c)
    x0, y0, x1, y1 = d.textbbox((270, H - 86), text, font=ImageFont.truetype(FONT, 18))
    d.rounded_rectangle((x0 - 8, y0 - 6, x1 + 8, y1 + 6), radius=4, fill=(14, 12, 28))
    d.text((270, H - 86), text, font=ImageFont.truetype(FONT, 18), fill=(120, 110, 150))

def riso_head(img, P, ghost=True, planes=True):
    """The head-in-planes as riso layers (the treatment from 20A):
    blue halftone planes, a pink halftone mass behind the head, the line drawing in teal with a faint
    pink ghost (`ghost`), and the plane edges in blue. Each ink sits a little off register.
    """
    if planes:
        blue = L0()
        for poly, t in ((FLAT, 150), (FRONT, 105), (SIDE, 70)):
            blue = ImageChops.lighter(blue, ImageChops.multiply(P.poly(poly, t), fbm(30 + t).point(lambda v: 140 + v * 115 // 255)))
        img = lay(img, halftone(blue.filter(ImageFilter.GaussianBlur(3)), 9, math.radians(15)), INKS["blue"], -5, 3)
    hm = P.head(40, 1.05)
    img = lay(img, halftone(hm.point(lambda v: v * 150 // 255), 8, math.radians(45)), INKS["pink"], 4, -2, 200)
    ink = P.ink(95, 2.4, 0.6)
    img = lay(img, ink, INKS["teal"], 0, 0, 240)
    if ghost:
        img = lay(img, ink, INKS["pink"], 6, 4, 70)
    if planes:
        edge = L0()
        for poly in (FRONT, SIDE, FLAT):
            edge = ImageChops.lighter(edge, P.outline(poly, 4))
        img = lay(img, edge, INKS["blue"], -3, 5, 230)
    return img

def neon_bg(seed=3):
    """Neon background: a dark indigo gradient with a faint violet haze."""
    img = vgradient((8, 6, 34), (4, 4, 20))
    return add(img, colorize(fbm(seed).point(lambda v: v * 28 // 255), (60, 30, 120)))

def neon_head(img, P, tint_l=(80, 200, 225), tint_r=None, plane_cols=((SIDE, PINK), (FRONT, CYAN), (FLAT, BLUE)), core=0.92):
    """The head-in-planes in neon (the treatment from 23A).
    Darkens a patch behind the head (`core` = how dark), adds faint coloured planes with glowing edges,
    then the line drawing with a glow: tinted `tint_l`, or `tint_l` on the left half and `tint_r` on the
    right half when `tint_r` is given.
    """
    hm = P.head(18, 1.02)
    img = Image.composite(RGB((7, 6, 30)), img, hm.point(lambda v: int(v * core)))
    for poly, c in plane_cols:
        img = add(img, colorize(P.poly(poly, 22), c))
        img = add(img, glow(colorize(P.outline(poly, 2), lerp(c, (150, 170, 210), 0.3)), ((1, 0.7), (6, 0.4))))
    ink = P.ink()
    if tint_r:
        split = L0(); ImageDraw.Draw(split).rectangle((0, 0, P.pt(MID_X, 0)[0], H), fill=255)
        tint = Image.composite(RGB(tint_l), RGB(tint_r), split.filter(ImageFilter.GaussianBlur(6)))
    else:
        tint = RGB(tint_l)
    inkc = ImageChops.multiply(Image.merge("RGB", [ink] * 3), tint)
    img = add(img, glow(inkc, ((2, 0.8), (9, 0.5), (30, 0.25))))
    return Image.composite(inkc, img, ink.point(lambda v: v * 85 // 100))

def neon_finish(img, seed):
    """Last pass for every neon piece: colour fringe, grain, vignette, no pure white."""
    return no_white(vignette(grain(fringe(img, 2), 20, 2, seed), 120))

def mono(size):
    """The JetBrains Mono font at `size` px."""
    return ImageFont.truetype(FONT, size)

def bez3(p0, p1, p2, p3, n=80):
    """Points along a cubic Bezier curve from p0 to p3 (p1 and p2 pull the curve towards them)."""
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

# =============================================================================
# 22A. FOCUS LEVELS - riso rings, one per level
# =============================================================================
def focus():
    """22A FOCUS LEVELS (riso, quote page 22).
    Concentric halftone rings around the head, one per Focus level (10, 12, 15, 21). A leader line runs
    from each ring out to its number and the report's description of that level.
    """
    img = riso_paper(12)
    P = Place(720, 560, 700)
    hx, hy = P.pt(MID_X, 400)
    levels = [(10, 300, "profound quiet in the body", "blue", -4),
              (12, 405, "expanded awareness", "pink", 4),
              (15, 525, "travel into the past", "teal", -3),
              (21, 665, "the future", "blue", 5)]
    d = ImageDraw.Draw(img)
    for lvl, r, txt, ink, off in levels:
        band = L0()
        ImageDraw.Draw(band).ellipse((hx - r, hy - r, hx + r, hy + r), outline=255, width=30)
        band = band.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 115 // 255)
        img = lay(img, halftone(band, 9, math.radians(15 + lvl * 4)), INKS[ink], off, -off // 2, 210)
        ring = L0()
        ImageDraw.Draw(ring).ellipse((hx - r, hy - r, hx + r, hy + r), outline=255, width=2)
        img = lay(img, ring, INKS[ink], -off // 2, off // 3, 220)
    img = riso_head(img, P)
    d = ImageDraw.Draw(img)
    lead = {k: L0() for k in INKS}
    spots = []
    for (lvl, r, txt, ink, off), ang in zip(levels, (-5, -16, -27, -38)):
        a = math.radians(ang)
        x, y = hx + r * math.cos(a), hy + r * math.sin(a)
        ld = ImageDraw.Draw(lead[ink])
        ld.ellipse((x - 5, y - 5, x + 5, y + 5), fill=255)
        ld.line([(x, y), (1470, y)], fill=255, width=2)
        spots.append((lvl, txt, ink, y))
    for k, m in lead.items():
        img = lay(img, m, INKS[k], 2, -1, 220)
    d = ImageDraw.Draw(img)
    for lvl, txt, ink, y in spots:
        d.text((1490, y - 40), f"{lvl}", font=mono(46), fill=INKS[ink])
        d.text((1494, y + 12), txt, font=mono(16), fill=lerp(INKS[ink], (22, 18, 36), 0.3))
    reg_marks(img)
    page_quote(img, 1490, 640, 22, "\u201cmovement outside of the boundaries of time-space as in Focus 15 but with attention to discovering the future rather than the past\u201d", "riso", 30)
    riso_footer(img, "FOCUS  10 · 12 · 15 · 21")
    return no_white(grain(img, 26, 1, 17), 120)

# =============================================================================
# 08A. HOLOGRAM - two coherent sources, the head appears in their interference
# =============================================================================
def hologram():
    """08A HOLOGRAM (neon, quote page 8).
    Two point sources, 'reference' at the left and 'object' at the right, send out rings of waves. Where the
    rings cross they make an interference pattern, which is strongest inside the planes, as if the head
    were being reconstructed out of it.
    """
    img = neon_bg(31)
    sL, sR = (120, 560), (W - 120, 560)
    wl, wr = L0(), L0()
    dl, dr_ = ImageDraw.Draw(wl), ImageDraw.Draw(wr)
    for r in range(18, 2100, 22):
        v = int(130 * max(0.08, 1 - r / 2000))
        dl.ellipse((sL[0] - r, sL[1] - r, sL[0] + r, sL[1] + r), outline=v, width=2)
        dr_.ellipse((sR[0] - r, sR[1] - r, sR[0] + r, sR[1] + r), outline=v, width=2)
    wl, wr = wl.filter(ImageFilter.GaussianBlur(0.8)), wr.filter(ImageFilter.GaussianBlur(0.8))
    img = add(img, colorize(wl.point(lambda v: v * 55 // 100), CYAN))
    img = add(img, colorize(wr.point(lambda v: v * 55 // 100), PINK))
    both = ImageChops.multiply(wl, wr).point(lambda v: min(255, v * 4))
    img = add(img, glow(colorize(both, LAV), ((1.5, 0.9), (6, 0.5))))
    P = Place(960, 560, 760)
    # inside the planes the fringes come up strongly: the "reconstruction"
    planes = L0()
    for poly in (FRONT, SIDE, FLAT):
        planes = ImageChops.lighter(planes, P.poly(poly))
    img = add(img, colorize(ImageChops.multiply(both, planes.filter(ImageFilter.GaussianBlur(20))).point(lambda v: v * 6 // 10), (110, 150, 230)))
    img = neon_head(img, P, tint_l=(150, 120, 225), tint_r=(80, 195, 225),
                    plane_cols=((SIDE, LAV), (FRONT, CYAN), (FLAT, BLUE)))
    for (x, y), c in ((sL, CYAN), (sR, PINK)):
        dot = L0(); ImageDraw.Draw(dot).ellipse((x - 6, y - 6, x + 6, y + 6), fill=255)
        img = add(img, glow(colorize(dot, c), ((2, 1.0), (12, 0.8), (40, 0.4))))
    d = ImageDraw.Draw(img)
    d.text((sL[0] - 30, sL[1] + 40), "REFERENCE", font=mono(17), fill=(70, 165, 195))
    d.text((sR[0] - 50, sR[1] + 40), "OBJECT", font=mono(17), fill=(190, 70, 160))
    d.text((W // 2 - 96, H - 92), "INTERFERENCE  ·  RECONSTRUCTION", font=mono(17), fill=(140, 110, 195))
    page_quote(img, 120, 110, 8, "\u201cwhen two laser beams touch, they produce an interference pattern of light and dark ripples that can be recorded on a photographic plate\u201d", 'neon', 34)
    return neon_finish(img, 33)

# =============================================================================
# 19A. ENERGY BALLOON - the energy balloon around the head
# =============================================================================
def rebal():
    """19A ENERGY BALLOON (neon, quote page 19). (Named rebal after the piece's first title.)
    Egg-shaped shells around the head, and streams of energy coming out of the crown and falling down
    around them in all directions to the feet, as the report describes.
    """
    img = neon_bg(51)
    P = Place(960, 560, 600)
    cx, cy = P.pt(MID_X, 410)
    shells = RGB(); sd = ImageDraw.Draw(shells)
    N = 26
    for k in range(N):
        t = k / (N - 1)
        rx, ry = 225 + k * 8, 262 + k * 8.6
        pts = []
        for i in range(361):
            th = math.radians(i)
            wob = 1 + 0.011 * math.sin(5 * th + k * 0.45) + 0.007 * math.sin(9 * th - k * 0.8)
            x = cx + rx * math.cos(th) * (1 + 0.10 * math.sin(th)) * wob      # egg: wider low down
            y = cy + 10 + ry * math.sin(th) * wob
            pts.append((x, y))
        col = lerp(CYAN, LAV, t * 2) if t < 0.5 else lerp(LAV, PINK, (t - 0.5) * 2)
        col = tuple(int(c * (1 - 0.7 * t)) for c in col)
        sd.line(pts, fill=col, width=2)
    img = add(img, add(shells, glow(shells, ((3, 0.6), (14, 0.35)))))
    # energy fountain: out of the crown, over and down around the balloon
    flow = RGB(); fd = ImageDraw.Draw(flow)
    top = (cx, P.pt(450, 205)[1])
    for j in range(-8, 9):
        if abs(j) < 3:
            continue
        s = j / 8
        p0 = top
        p1 = (cx + s * 110, top[1] - 330)
        p2 = (cx + s * 900, cy + 40)
        p3 = (cx + s * 210, min(H - 20, cy + 500))
        col = lerp(LAV, CYAN, abs(s))
        fd.line(bez3(p0, p1, p2, p3, 120), fill=tuple(int(c * 0.8) for c in col), width=2)
    img = add(img, glow(flow, ((1, 0.7), (8, 0.45))))
    crown = L0(); ImageDraw.Draw(crown).ellipse((top[0] - 7, top[1] - 7, top[0] + 7, top[1] + 7), fill=255)
    img = add(img, glow(colorize(crown, LAV), ((3, 1.0), (16, 0.7), (60, 0.35))))
    img = neon_head(img, P, tint_l=(80, 195, 225))
    d = ImageDraw.Draw(img)
    d.text((120, H - 100), "ENERGY BALLOON", font=mono(19), fill=(140, 110, 195))
    d.text((120, H - 72), "from the top of the head · down in all directions to the feet", font=mono(15), fill=(90, 120, 170))
    page_quote(img, 120, 110, 19, "\u201cThe energy balloon, which sets up a pattern very reminiscent of the cosmic egg discussed earlier\u201d", 'neon', 34)
    return neon_finish(img, 53)

# =============================================================================
# 19B. RESONATE TUNING - a Chladni plate humming under the head
# =============================================================================
def chladni(size, n, m, width=0.07):
    """A Chladni figure: where sand gathers on a square plate vibrating in mode (n, m).
    Returns a size x size mask, bright along the still (nodal) lines; `width` sets how thick they are.
    """
    g = Image.new("L", (size, size), 0)
    px = g.load()
    for j in range(size):
        y = j / (size - 1)
        cy_n, cy_m = math.cos(n * math.pi * y), math.cos(m * math.pi * y)
        for i in range(size):
            x = i / (size - 1)
            z = math.cos(n * math.pi * x) * cy_m - math.cos(m * math.pi * x) * cy_n
            a = abs(z)
            px[i, j] = int(255 * max(0.0, 1 - a / width)) if a < width else 0
    return g

def tuning():
    """19B RESONATE TUNING (riso, quote page 19).
    The hum: a wave runs in from the left into a vibrating square plate. The plate's sand pattern (two
    Chladni modes, pink under teal) lies under the head, which floats over its centre.
    """
    img = riso_paper(63)
    side, cx, cy = 900, 1180, 540
    x0, y0 = cx - side // 2, cy - side // 2
    plate = L0(); ImageDraw.Draw(plate).rectangle((x0, y0, x0 + side, y0 + side), fill=255)
    img = lay(img, halftone(plate.point(lambda v: v * 70 // 255), 9, math.radians(15)), INKS["blue"], -4, 2, 230)
    frame = L0(); ImageDraw.Draw(frame).rectangle((x0, y0, x0 + side, y0 + side), outline=255, width=4)
    img = lay(img, frame, INKS["blue"], -2, 3, 235)
    # sand: nodal lines of two modes, pink under teal, slightly off register
    for (n, m), ink, w, off, op in (((3, 7), "pink", 0.07, (5, -3), 130), ((5, 9), "teal", 0.05, (0, 0), 200)):
        g = chladni(300, n, m, w).resize((side, side), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))
        lay_m = L0(); lay_m.paste(g, (x0, y0))
        img = lay(img, halftone(lay_m.point(lambda v: min(255, v * 13 // 10)), 5, math.radians(45), 3.2), INKS[ink], off[0], off[1], op)
    # the head floating over the plate's centre, with the plate knocked out under it
    P = Place(cx - 40, cy - 10, 560)
    ko = L0()
    for poly in (FRONT, SIDE, FLAT):
        ko = ImageChops.lighter(ko, P.poly(poly))
    ko = ko.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10))
    img = Image.composite(riso_paper(63), img, ko)
    img = riso_head(img, P)
    # the hum: a waveform running out from the left edge into the plate
    hum = L0(); hd = ImageDraw.Draw(hum)
    pts = [(x, cy + 34 * math.sin(x / 26) * min(1, (x - 120) / 300) * (1 - 0.35 * (x - 120) / (x0 - 120)))
           for x in range(120, x0 + 2, 2)]
    hd.line(pts, fill=255, width=3)
    img = lay(img, hum, INKS["pink"], 0, 0, 230)
    img = lay(img, hum, INKS["teal"], 4, 3, 120)
    d = ImageDraw.Draw(img)
    d.text((120, cy - 110), "hmmmmmmmm", font=mono(30), fill=INKS["pink"])
    d.text((x0, y0 + side + 14), "mode 5 · 9", font=mono(15), fill=lerp(INKS["teal"], (22, 18, 36), 0.3))
    reg_marks(img)
    page_quote(img, 120, 110, 19, "\u201ca monotonous, protracted humming sound that sets up a feeling of vibration particularly in the head\u201d", "riso", 36)
    riso_footer(img, "RESONATE TUNING")
    return no_white(grain(img, 26, 1, 69), 120)

# =============================================================================
# 14A. CLICK-OUT - the head comes apart into dots and drifts off
# =============================================================================
def clickout():
    """14A CLICK-OUT (riso, quote page 14).
    The head printed normally on the left and coming apart into its halftone dots on the right: the
    further right a part is, the further its dots have drifted away.
    """
    img = riso_paper(71)
    P = Place(700, 545, 760)
    hx, hy = P.pt(MID_X, 400)
    rnd = random.Random(77)
    def drift(intensity, cell, angle, maxr):
        out = L0(); d = ImageDraw.Draw(out)
        small = intensity.resize((W // 2, H // 2), Image.BILINEAR); px = small.load()
        ca, sa = math.cos(angle), math.sin(angle)
        R = int(math.hypot(W, H) / cell) + 2
        for i in range(-R, R):
            for j in range(-R, R):
                u, v = i * cell, j * cell
                x, y = W / 2 + u * ca - v * sa, H / 2 + u * sa + v * ca
                if not (0 <= x < W and 0 <= y < H):
                    continue
                t = px[int(x) // 2, int(y) // 2] / 255
                if t < 0.04:
                    continue
                k = max(0.0, (x - (hx - 40)) / 520)           # how far gone this part is
                k = min(1.6, k) ** 1.8
                dist = k * rnd.uniform(60, 980)
                a = rnd.gauss(0, 0.28) - 0.06
                nx, ny = x + dist * math.cos(a), y + dist * math.sin(a) * 0.9
                r = maxr * math.sqrt(t) * max(0.25, 1 - 0.55 * min(1, k))
                if 0 <= nx < W and 0 <= ny < H:
                    d.ellipse((nx - r, ny - r, nx + r, ny + r), fill=255)
        return out
    blue = L0()
    for poly, tone in ((FLAT, 150), (FRONT, 105), (SIDE, 70)):
        blue = ImageChops.lighter(blue, ImageChops.multiply(P.poly(poly, tone), fbm(30 + tone).point(lambda v: 140 + v * 115 // 255)))
    img = lay(img, drift(blue.filter(ImageFilter.GaussianBlur(3)), 9, math.radians(15), 5.6), INKS["blue"], -5, 3)
    img = lay(img, drift(P.head(40, 1.05).point(lambda v: v * 150 // 255), 8, math.radians(45), 5.0), INKS["pink"], 4, -2, 200)
    ink = P.ink(95, 2.4, 0.6)
    img = lay(img, drift(ink.filter(ImageFilter.GaussianBlur(1)).point(lambda v: min(255, v * 2)), 4, math.radians(0), 2.4), INKS["teal"], 0, 0, 240)
    img = lay(img, drift(ink.filter(ImageFilter.GaussianBlur(1)).point(lambda v: min(255, v * 2)), 4, math.radians(0), 2.4), INKS["pink"], 6, 4, 60)
    reg_marks(img)
    page_quote(img, 1390, 740, 14, "\u201che gains the advantage of clicking out part of his enhanced consciousness while starting from a base located much closer to the dimensions with which he wishes to communicate\u201d", "riso", 36, plate=True)
    riso_footer(img, "CLICK-OUT")
    return no_white(grain(img, 26, 1, 79), 120)

# =============================================================================
# 06A. EARTH RESONANCE - a standing wave between the ground and the ionosphere
# =============================================================================
def earth():
    """06A EARTH RESONANCE (neon, quote page 6).
    The curve of the planet at the bottom, the dashed ionosphere above it, and a standing wave in the cavity
    between them with its nodes marked. The head floats above it all.
    """
    img = neon_bg(81)
    rnd = random.Random(82)
    stars = RGB(); sd = ImageDraw.Draw(stars)
    for _ in range(700):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H * 0.8)
        r = rnd.choice((0.6, 0.6, 1.0, 1.4))
        c = rnd.choice((CYAN, LAV, (120, 140, 210)))
        b = rnd.uniform(0.25, 0.8)
        sd.ellipse((x - r, y - r, x + r, y + r), fill=tuple(int(v * b) for v in c))
    img = add(img, stars)
    ex, ey, er = W / 2, H + 2380, 2560                 # planet: top of the limb at y = H - 180
    planet = L0(); ImageDraw.Draw(planet).ellipse((ex - er, ey - er, ex + er, ey + er), fill=255)
    surf = Image.composite(add(RGB((8, 14, 52)), colorize(fbm(83, ((90, 0.5), (25, 0.5))).point(lambda v: v * 40 // 255), (30, 70, 160))), RGB(), planet)
    img = Image.composite(surf, img, planet)
    limb = L0(); ImageDraw.Draw(limb).ellipse((ex - er, ey - er, ex + er, ey + er), outline=255, width=4)
    img = add(img, glow(colorize(limb, CYAN), ((2, 1.0), (14, 0.7), (60, 0.45))))
    # ionosphere, dashed
    ir = er + 230
    iono = L0(); idr = ImageDraw.Draw(iono)
    for k in range(0, 360 * 4, 3):
        a0 = math.radians(-90 + (k - 720) / 4 * 0.5)
        a1 = math.radians(-90 + (k + 1.6 - 720) / 4 * 0.5)
        idr.line([(ex + ir * math.cos(a0), ey + ir * math.sin(a0)), (ex + ir * math.cos(a1), ey + ir * math.sin(a1))], fill=190, width=2)
    img = add(img, glow(colorize(iono, LAV), ((1, 0.9), (10, 0.5))))
    # the standing wave in the cavity: envelope + a few phases + nodes
    mid, amp, n = er + 115, 95, 46
    wave = RGB(); wd = ImageDraw.Draw(wave)
    nodes = L0(); nd = ImageDraw.Draw(nodes)
    span = range(-2400, 2401)
    for phase, col, wgt in ((1.0, PINK, 1.0), (-1.0, CYAN, 1.0), (0.5, LAV, 0.5), (-0.5, LAV, 0.5)):
        pts = []
        for q in span:
            th = math.radians(-90 + q / 100)
            r = mid + amp * phase * math.sin(n * (th + math.pi / 2))
            pts.append((ex + r * math.cos(th), ey + r * math.sin(th)))
        wd.line(pts, fill=tuple(int(c * wgt) for c in col), width=2)
    for m in range(-12, 13):
        th = -math.pi / 2 + m * math.pi / n
        x, y = ex + mid * math.cos(th), ey + mid * math.sin(th)
        nd.ellipse((x - 4, y - 4, x + 4, y + 4), fill=255)
    img = add(img, add(wave, glow(wave, ((3, 0.6), (12, 0.35)))))
    img = add(img, glow(colorize(nodes, LAV), ((2, 1.0), (8, 0.6))))
    # the head, floating above it all
    P = Place(960, 400, 600)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    d = ImageDraw.Draw(img)
    d.text((W - 470, ey - mid - 150), "7 – 7.5 Hz", font=mono(34), fill=(190, 80, 170))
    d.text((W - 470, ey - mid - 106), "earth's ionospheric cavity · ~40,000 km", font=mono(15), fill=(110, 110, 180))
    lx = 170
    ly = ey - math.sqrt(ir ** 2 - (ex - lx) ** 2)
    d.text((lx, ly - 30), "IONOSPHERE", font=mono(15), fill=(130, 110, 190))
    gx = 170
    gy = ey - math.sqrt(er ** 2 - (ex - gx) ** 2)
    d.text((gx, gy + 14), "EARTH", font=mono(15), fill=(70, 150, 190))
    page_quote(img, 1380, 110, 6, "\u201cThis is occurring at a very long wavelength of about 40,000 Km, or just about the perimeter of the planet.\u201d", 'neon', 38)
    return neon_finish(img, 85)

# =============================================================================
# 14B. PENDULUM - the head as the bob of a swinging pendulum
# =============================================================================
def pendulum():
    """14B PENDULUM (riso, quote page 14).
    The head as the bob of a pendulum hung from above the screen: fading ghosts of it at earlier points of
    its swing, a dotted path and an angle scale under the pivot.
    """
    img = riso_paper(91)
    pv = (W / 2, -140)
    Lp = 880
    def bob(deg):
        a = math.radians(deg)
        return pv[0] + Lp * math.sin(a), pv[1] + Lp * math.cos(a)
    # the swing path, dotted
    path = L0(); pd = ImageDraw.Draw(path)
    for k in range(-42, 43):
        x, y = bob(k)
        pd.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=255)
    img = lay(img, path, INKS["teal"], 0, 0, 200)
    # earlier positions: string + head mass as fading halftone ghosts
    ghosts = [(-38, 0.50), (-21, 0.34), (-4, 0.22), (13, 0.13)]
    for deg, a in ghosts:
        x, y = bob(deg)
        G = Place(x, y, 360)
        e = ImageChops.multiply(G.head(14, 1.0), G.ink(90, 2, 1.2).filter(ImageFilter.MaxFilter(3)))
        e = add(e, G.head(30, 1.0).point(lambda v: v * 70 // 255))
        for poly in (FRONT, SIDE, FLAT):
            e = ImageChops.lighter(e, G.outline(poly, 3).point(lambda v: v * 160 // 255))
        img = lay(img, halftone(e.point(lambda v, a=a: int(v * a * 2.4)), 8, math.radians(75)), INKS["pink"], 0, 0, 170)
        st = L0(); ImageDraw.Draw(st).line([pv, (x - 0, y - 140)], fill=255, width=2)
        img = lay(img, st, INKS["blue"], -2, 1, int(255 * a))
    # the head now, at the end of its swing
    x, y = bob(30)
    st = L0(); ImageDraw.Draw(st).line([pv, (x, y - 160)], fill=255, width=4)
    img = lay(img, st, INKS["blue"], -3, 2, 235)
    P = Place(x, y, 400)
    img = riso_head(img, P)
    # angle scale, an arc just below the pivot
    sc = L0(); scd = ImageDraw.Draw(sc)
    rs = 330
    arc = [(pv[0] + rs * math.sin(math.radians(k / 2)), pv[1] + rs * math.cos(math.radians(k / 2))) for k in range(-84, 85)]
    scd.line(arc, fill=255, width=2)
    d = ImageDraw.Draw(img)
    for k in range(-40, 41, 10):
        a_ = math.radians(k)
        x0, y0 = pv[0] + rs * math.sin(a_), pv[1] + rs * math.cos(a_)
        L_ = 18 if k % 20 == 0 else 10
        x1, y1 = pv[0] + (rs + L_) * math.sin(a_), pv[1] + (rs + L_) * math.cos(a_)
        scd.line([(x0, y0), (x1, y1)], fill=255, width=2)
        if k % 20 == 0:
            tx_, ty_ = pv[0] + (rs + 44) * math.sin(a_), pv[1] + (rs + 44) * math.cos(a_)
            d.text((tx_ - 18, ty_ - 8), f"{k:+d}°" if k else "0°", font=mono(14), fill=lerp(INKS["teal"], (22, 18, 36), 0.25))
    img = lay(img, sc, INKS["teal"], 0, 0, 210)
    reg_marks(img)
    page_quote(img, 1480, 110, 14, "\u201cin the intermediate dimensions beyond time-space the limitations imposed on energy to put it into a state of oscillating motion are not uniform\u201d", "riso", 28)
    riso_footer(img, "PENDULUM · OSCILLATION")
    return no_white(grain(img, 26, 1, 97), 120)

# =============================================================================
# figures traced from the report itself (scans in ./figures)
# =============================================================================
def fig_ink(name, cx, cy, h, erase=(), blur=0.6, thr=40):
    """Load one of the report's figures (from ./figures) as a mask with white lines,
    `h` px tall and centred at (cx, cy).
    `erase`: boxes, in the figure's own pixels, to blank out first (captions, stray marks).
    `thr`: drops faint scan noise; `blur`: softens the lines.
    Returns (mask, (x0, y0, scale)), so callers can work out where a point of the figure lands on screen.
    """
    im = Image.open(os.path.join(FIGS, name)).convert("L")
    d = ImageDraw.Draw(im)
    for box in erase:
        d.rectangle(box, fill=255)
    sc = h / im.height
    w = int(im.width * sc)
    ink = ImageOps.invert(im).resize((w, int(h)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    ink = ink.point(lambda v: 0 if v < thr else min(255, int((v - thr) * 255 / (255 - thr))))
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    m = L0(); m.paste(ink, (x0, y0))
    return m, (x0, y0, sc)

def wrap_text(d, xy, text, font, fill, width_chars, lh):
    """Draw `text` wrapped at `width_chars` characters per line, lines `lh` px apart."""
    import textwrap
    for i, ln in enumerate(textwrap.wrap(text, width_chars)):
        d.text((xy[0], xy[1] + i * lh), ln, font=font, fill=fill)

def page_quote(img, x, y, page, text, style="riso", width=40, plate=False):
    """The page number, big, with a quote from that page under it (the look of 12 / PAGE 25).
    `page` can be a number or text such as "MEMO 1"; `width` is characters per line;
    `plate=True` puts a dark plate behind it when the art underneath is busy.
    """
    import textwrap
    d = ImageDraw.Draw(img)
    lines = textwrap.wrap(text, width)
    if plate:
        tw = max(d.textlength(l, font=mono(17)) for l in lines)
        d.rounded_rectangle((x - 16, y - 12, x + max(tw, 90) + 18, y + 92 + len(lines) * 26 + 10), radius=6,
                            fill=(20, 17, 34) if style == "riso" else (8, 7, 26))
    if style == "riso":
        num, txt = INKS["pink"], lerp(INKS["teal"], (22, 18, 36), 0.12)
    else:
        num, txt = (205, 75, 175), (120, 135, 195)
    d.text((x, y), str(page), font=mono(64), fill=num)
    for i, ln in enumerate(lines):
        d.text((x + 2, y + 92 + i * 26), ln, font=mono(17), fill=txt)

# =============================================================================
# 08B. COSMIC EGG - Exhibit 4, Figure B, printed in three inks
# =============================================================================
def cosmicegg():
    """08B COSMIC EGG (riso, quote page 8).
    Exhibit 4 Figure B, the report's hand-drawn cosmic egg, printed in three inks: a soft pink mass,
    blue halftone that follows the drawing's density, teal lines. A small head at the top left is linked to
    the egg's shell by a dashed line.
    """
    img = riso_paper(101)
    cx, cy, h = 1150, 560, 700
    m, (x0, y0, sc) = fig_ink("ex4_cosmic_egg.png", cx, cy, h, erase=[(0, 950, 2000, 1000), (0, 880, 380, 1000)], blur=0.35, thr=120)
    mass = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    img = lay(img, halftone(mass.point(lambda v: v * 9 // 10), 9, math.radians(45)), INKS["pink"], 5, -3, 95)
    dens = m.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, v * 18 // 10))
    img = lay(img, halftone(dens, 7, math.radians(15)), INKS["blue"], -4, 3, 170)
    img = lay(img, m, INKS["teal"], 0, 0, 240)
    img = lay(img, m, INKS["pink"], 6, 4, 70)
    # the head, small, linked to the nucleus
    P = Place(300, 300, 340)
    img = riso_head(img, P)
    nx, ny = x0 + 150 * sc, y0 + 330 * sc            # stop at the egg's outer shell
    hx, hy = P.pt(MID_X, 400)
    dash = L0(); dd = ImageDraw.Draw(dash)
    n = 34
    for i in range(0, n, 2):
        a, b = i / n, (i + 1) / n
        dd.line([(hx + 150 + (nx - hx - 150) * a, hy + 60 + (ny - hy - 60) * a),
                 (hx + 150 + (nx - hx - 150) * b, hy + 60 + (ny - hy - 60) * b)], fill=255, width=3)
    img = lay(img, dash, INKS["pink"], 0, 0, 220)
    d = ImageDraw.Draw(img)
    page_quote(img, 120, 680, 8, "\u201cthe human mind is also a hologram which attunes itself to the universal hologram\u201d", "riso", 40)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 4 · DIAGRAM OF THE COSMIC EGG")
    return no_white(grain(img, 26, 1, 103), 120)

# =============================================================================
# 14C. THE ABSOLUTE IN INFINITY - Exhibit 3, the "click out" diagram, in neon
# =============================================================================
def absolute():
    """14C THE ABSOLUTE IN INFINITY (neon, quote page 14).
    Exhibit 3 as glowing lines: the 'clicked out' bands at top and bottom in magenta, the time-space band
    in cyan, the titles in lavender. A small head on the left.
    """
    img = neon_bg(111)
    cx, cy, h = 1215, 540, 560
    m, (x0, y0, sc) = fig_ink("ex3_absolute.png", cx, cy, h, blur=0.7)
    fh = 1010 * sc
    def fy(f):
        return y0 + f * fh
    tint = RGB((150, 120, 220))                               # titles: lavender
    td = ImageDraw.Draw(tint)
    td.rectangle((0, fy(0.13), W, fy(0.27)), fill=(225, 75, 185))   # clicked out (upper)
    td.rectangle((0, fy(0.27), W, fy(0.67)), fill=(80, 200, 228))   # time-space
    td.rectangle((0, fy(0.67), W, fy(0.80)), fill=(225, 75, 185))   # clicked out (lower)
    tint = tint.filter(ImageFilter.GaussianBlur(14))
    inkc = ImageChops.multiply(Image.merge("RGB", [m] * 3), tint)
    img = add(img, glow(inkc, ((2, 0.8), (9, 0.5), (30, 0.25))))
    img = Image.composite(inkc, img, m.point(lambda v: v * 85 // 100))
    P = Place(300, 540, 380)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    d = ImageDraw.Draw(img)
    t = 'EXHIBIT 3 · GRAPHIC DISPLAY OF THE "CLICK OUT" PHENOMENON'
    d.text((W // 2 - d.textlength(t, font=mono(17)) / 2, H - 92), t, font=mono(17), fill=(140, 110, 195))
    page_quote(img, 120, 110, 14, "\u201caccess is opened to both the past and the future when the dimension of current time-space is left behind\u201d", 'neon', 34)
    return neon_finish(img, 113)

# =============================================================================
# 25. PAGE 25 - the torus, and the page that went missing
# =============================================================================
def page25():
    """25 PAGE 25 (riso).
    Exhibit 4 Figure C, the torus, printed big, with the quote from page 25, the page missing from most
    copies of the report.
    """
    img = riso_paper(121)
    cx, cy, h = 1290, 560, 780
    m, (x0, y0, sc) = fig_ink("ex4_torus.png", cx, cy, h, blur=0.4, thr=110)
    sil = m.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.MinFilter(25)).filter(ImageFilter.GaussianBlur(14))
    img = lay(img, halftone(sil.point(lambda v: v * 80 // 255), 9, math.radians(15)), INKS["blue"], -5, 3, 200)
    core = sil.filter(ImageFilter.GaussianBlur(60)).point(lambda v: max(0, v - 150))
    img = lay(img, halftone(core, 8, math.radians(45)), INKS["pink"], 4, -2, 120)
    img = lay(img, m, INKS["teal"], 0, 0, 240)
    img = lay(img, m, INKS["pink"], 6, 4, 70)
    P = Place(380, 690, 360)
    img = riso_head(img, P)
    d = ImageDraw.Draw(img)
    d.text((120, 130), "25", font=mono(64), fill=INKS["pink"])
    wrap_text(d, (122, 222), "\u201cTo the extent that we come to perceive ourselves fully in the context of that portion "
              "of the universal hologram which is the reflection of ourselves, to that extent we release "
              "ourselves from the prison of subjectivity.\u201d", mono(17), lerp(INKS["teal"], (22, 18, 36), 0.12), 44, 26)
    reg_marks(img)
    riso_footer(img, "PAGE 25 · KNOW THYSELF")
    return no_white(grain(img, 26, 1, 123), 120)

# =============================================================================
# 22B. THE WHEEL - Focus 15, time as a huge wheel with spokes into the past
# =============================================================================
def wheel():
    """22B THE WHEEL (riso, quote page 22).
    Focus 15's 'huge wheel' of time: a halftone rim with twelve spokes. Each spoke ends in an earlier copy
    of the head, fading the further back it goes; the present head sits at the hub.
    """
    img = riso_paper(131)
    cx, cy, R = 1190, 540, 420
    rim = L0(); ImageDraw.Draw(rim).ellipse((cx - R, cy - R, cx + R, cy + R), outline=255, width=46)
    img = lay(img, halftone(rim.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 170 // 255), 9, math.radians(15)), INKS["blue"], -4, 3)
    lines = L0(); ld = ImageDraw.Draw(lines)
    for r in (R - 22, R + 22, 190):
        ld.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=3)
    N = 12
    for k in range(N):
        a = -math.pi / 2 + k * 2 * math.pi / N
        ld.line([(cx + 190 * math.cos(a), cy + 190 * math.sin(a)), (cx + (R - 22) * math.cos(a), cy + (R - 22) * math.sin(a))], fill=255, width=3)
    img = lay(img, lines, INKS["teal"], 0, 0, 235)
    img = lay(img, lines, INKS["pink"], 5, 3, 70)
    # each spoke ends in an earlier self, fading the further back it goes
    for k in range(N):
        a = -math.pi / 2 + k * 2 * math.pi / N
        ex, ey = cx + R * math.cos(a), cy + R * math.sin(a)
        E = Place(ex, ey, 160)
        fade = 1 - k / (N + 3)
        knock = E.head(8, 1.15)
        img = Image.composite(riso_paper(131), img, knock)
        img = lay(img, halftone(E.head(10, 1.0).point(lambda v: v * 120 // 255), 5, math.radians(45), 2.6), INKS["pink"], 2, -1, int(210 * fade))
        img = lay(img, ImageChops.multiply(E.ink(90, 2.2, 0.5), E.head(4, 1.1)), INKS["teal"], 0, 0, int(240 * fade))
    P = Place(cx, cy, 330)
    img = riso_head(img, P)
    d = ImageDraw.Draw(img)
    page_quote(img, 120, 300, 22, "\u201ctime being visualized as a huge wheel in the universe with various spokes "
               "each of which gives access to a different part of the participant's past\u201d", "riso", 36)
    d.text((124, 640), "FOCUS 15 · travel into the past", font=mono(16), fill=lerp(INKS["pink"], (22, 18, 36), 0.2))
    reg_marks(img)
    riso_footer(img, "FOCUS 15 · THE WHEEL")
    return no_white(grain(img, 26, 1, 133), 120)

# =============================================================================
# 21A. COLOR BREATHING - Focus 12, vivid colours breathed around the head
# =============================================================================
def colorbreath():
    """21A COLOR BREATHING (neon, quote page 21).
    Soft bands of colour breathing out around the head, and a breath curve from inhale to exhale along
    the bottom.
    """
    img = neon_bg(141)
    cx, cy = 960, 540
    cols = [PINK, LAV, BLUE, CYAN, TEAL, LAV, PINK, BLUE]
    for k, c in enumerate(cols):
        r = 300 + k * 95
        band = L0()
        ImageDraw.Draw(band).ellipse((cx - r * 1.12, cy - r, cx + r * 1.12, cy + r), outline=255, width=60)
        band = band.filter(ImageFilter.GaussianBlur(26)).point(lambda v, k=k: int(v * (0.62 - k * 0.06)))
        img = add(img, colorize(band, c))
    # inhale/exhale marks: a breath curve across the bottom
    br = L0(); bd = ImageDraw.Draw(br)
    pts = [(x, H - 150 + 26 * math.sin(x / 140)) for x in range(120, W - 119, 3)]
    bd.line(pts, fill=150, width=2)
    img = add(img, glow(colorize(br, LAV), ((1, 0.8), (8, 0.4))))
    P = Place(cx, cy, 560)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    d = ImageDraw.Draw(img)
    d.text((120, H - 112), "inhale", font=mono(14), fill=(130, 110, 190))
    d.text((W - 180, H - 112), "exhale", font=mono(14), fill=(130, 110, 190))
    page_quote(img, W - 560, 110, 21, "\u201cto imagine various colors in a particularly intense and vivid manner so as to "
               "use them to resonate with and in turn to activate the body's own energies\u201d", "neon", 44, plate=True)
    t = "COLOR BREATHING · FOCUS 12"
    d.text((W // 2 - d.textlength(t, font=mono(17)) / 2, H - 92), t, font=mono(17), fill=(140, 110, 195))
    return neon_finish(img, 143)

# =============================================================================
# 15. OUR GALAXY - Exhibit 5, relative position of our galaxy in the universe
# =============================================================================
def galaxy():
    """15 OUR GALAXY (neon, quote page 15).
    Exhibit 5 as glowing lines, magenta at the top fading to cyan, a glowing dot where our galaxy sits,
    and a head on the left.
    """
    img = neon_bg(161)
    cx, cy, h = 1230, 545, 920
    m, (x0, y0, sc) = fig_ink("ex5_galaxy.png", cx, cy, h, blur=0.6, thr=90)
    tint = vgradient((225, 75, 185), (80, 200, 228))
    tint = Image.composite(tint, RGB((150, 120, 220)), Image.new("L", (W, H), 200))
    inkc = ImageChops.multiply(Image.merge("RGB", [m] * 3), tint)
    img = add(img, glow(inkc, ((2, 0.7), (9, 0.45), (30, 0.2))))
    img = Image.composite(inkc, img, m.point(lambda v: v * 85 // 100))
    gx, gy = x0 + 1320 * sc, y0 + 670 * sc
    dot = L0(); ImageDraw.Draw(dot).ellipse((gx - 6, gy - 6, gx + 6, gy + 6), fill=255)
    img = add(img, glow(colorize(dot, (150, 130, 230)), ((3, 1.0), (14, 0.8), (50, 0.4))))
    P = Place(330, 520, 400)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    d = ImageDraw.Draw(img)
    page_quote(img, 120, H - 340, 15, "\u201cLayered over this cosmic egg is the Absolute which sustains the radiating "
               "nucleus from which the original jet of matter issued forth.\u201d", "neon", 40)
    t = "EXHIBIT 5 · RELATIVE POSITION OF OUR GALAXY IN THE UNIVERSE"
    d.text((W // 2 - d.textlength(t, font=mono(17)) / 2 + 120, H - 70), t, font=mono(17), fill=(140, 110, 195))
    return neon_finish(img, 163)

# =============================================================================
# shared helpers for the pieces below
# =============================================================================
def head_center(P):
    """Where the centre of the head lands on screen for Place P."""
    x0, y0 = P.pt(*HEAD[:2]); x1, y1 = P.pt(*HEAD[2:])
    return (x0 + x1) / 2, (y0 + y1) / 2

def place_on_head(hx, hy, h):
    """A Place whose head (not the whole drawing) is centred at (hx, hy), `h` px tall."""
    s = h / (CY1 - CY0)
    return Place(hx - ((HEAD[0] + HEAD[2]) / 2 - (CX0 + CX1) / 2) * s, hy - ((HEAD[1] + HEAD[3]) / 2 - (CY0 + CY1) / 2) * s, h)

def riso_fig(img, m, mass_op=95, dens_op=170):
    """Print a report figure (a mask from fig_ink) in riso style: a pink mass behind it, a blue halftone
    of how dense the drawing is, the lines in teal with a faint pink ghost.
    `mass_op` and `dens_op` set the strength of the pink and blue layers.
    """
    mass = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    img = lay(img, halftone(mass.point(lambda v: v * 9 // 10), 9, math.radians(45)), INKS["pink"], 5, -3, mass_op)
    dens = m.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, v * 18 // 10))
    img = lay(img, halftone(dens, 7, math.radians(15)), INKS["blue"], -4, 3, dens_op)
    img = lay(img, m, INKS["teal"], 0, 0, 240)
    return lay(img, m, INKS["pink"], 6, 4, 70)

def neon_fig(img, m, tint):
    """Draw a mask as glowing lines. `tint` is a full-screen RGB image, so the colour can change across
    the screen (a plain colour is RGB(c)).
    """
    inkc = ImageChops.multiply(Image.merge("RGB", [m] * 3), tint)
    img = add(img, glow(inkc, ((2, 0.8), (9, 0.5), (30, 0.25))))
    return Image.composite(inkc, img, m.point(lambda v: v * 85 // 100))

def neon_label(img, t, dx=0):
    """The small caption centred at the bottom of a neon piece; `dx` nudges it sideways."""
    d = ImageDraw.Draw(img)
    d.text((W // 2 - d.textlength(t, font=mono(17)) / 2 + dx, H - 92), t, font=mono(17), fill=(140, 110, 195))

def neon_line(img, pts, col, width=2, g=((1, 0.8), (7, 0.45), (22, 0.2))):
    """Draw a glowing line through `pts`. Returns (new image, the line's mask)."""
    m = L0(); ImageDraw.Draw(m).line(pts, fill=255, width=width, joint="curve")
    return add(img, glow(colorize(m, col), g)), m

# =============================================================================
# 03. THE HOMUNCULUS - Exhibit 1, Figure A
# =============================================================================
def homunculus():
    """03 THE HOMUNCULUS (riso, quote page 3).
    Exhibit 1 Figure A, the homunculus, printed big in three inks, with a small head at the lower left.
    """
    img = riso_paper(171)
    m, _ = fig_ink("ex1_homunculus.png", 1230, 520, 560, blur=0.4, thr=110)
    img = riso_fig(img, m)
    img = riso_head(img, Place(330, 720, 320))
    page_quote(img, 120, 110, 3, "“polarize the cortex in such a way that it will tend to conduct a signal "
               "along the homunculus, starting from the toes and on up”", "riso", 32)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 1 · FIGURE A · THE HOMUNCULUS")
    return no_white(grain(img, 26, 1, 173), 120)

# =============================================================================
# 06B. BRAIN STIMULATION - Exhibit 1, Figure C, rocked by the heartbeat
# =============================================================================
def brainstim():
    """06B BRAIN STIMULATION (neon, quote page 6).
    Exhibit 1 Figure C (the brain and its ventricles) in cyan, with a faint magenta copy a few pixels
    higher for the brain's tiny up-and-down movement, over a heartbeat trace.
    """
    img = neon_bg(181)
    cx, cy, h = 1215, 470, 450
    m, _ = fig_ink("ex1_ventricles.png", cx, cy, h, blur=0.5, thr=100)
    ghost = ImageChops.offset(m, 0, -9).point(lambda v: v * 45 // 100)
    img = neon_fig(img, ghost, RGB((215, 80, 185)))
    img = neon_fig(img, m, RGB((90, 195, 230)))
    # the heartbeat that sets the brain moving
    y0 = 880
    pts = []
    for x in range(120, W - 119, 2):
        ph = ((x - 120) % 300) / 300
        v = 0
        if 0.30 < ph < 0.33: v = -14 * math.sin((ph - 0.30) / 0.03 * math.pi)
        elif 0.36 < ph < 0.39: v = 90 * math.sin((ph - 0.36) / 0.03 * math.pi)
        elif 0.39 < ph < 0.43: v = -30 * math.sin((ph - 0.39) / 0.04 * math.pi)
        elif 0.55 < ph < 0.68: v = -16 * math.sin((ph - 0.55) / 0.13 * math.pi)
        pts.append((x, y0 - v))
    img, _ = neon_line(img, pts, (205, 75, 175))
    img = neon_head(img, Place(300, 600, 330), tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    page_quote(img, 120, 110, 6, "“the brain moves up and down approximately 0.005 to 0.010 millimeters "
               "in a continuous pattern”", "neon", 34)
    neon_label(img, "BRAIN STIMULATION · EXHIBIT 1 · FIGURE C", 60)
    return neon_finish(img, 183)

# =============================================================================
# 06C. ENERGY ENTRAINMENT - the body as a coherent oscillator in the earth's field
# =============================================================================
def entrain():
    """06C ENERGY ENTRAINMENT (riso, quote page 6).
    Field lines like a magnet's loop out around the head; every other band is printed in blue halftone,
    and everything fades towards the edges of the screen.
    """
    img = riso_paper(191)
    P = Place(1060, 560, 500)
    hx, hy = head_center(P)
    bands = L0(); lines = L0()
    bd, ld = ImageDraw.Draw(bands), ImageDraw.Draw(lines)
    for k, Lr in enumerate(range(260, 1200, 120)):
        for side in (-1, 1):
            pts = []
            for i in range(1, 400):
                th = i / 400 * math.pi
                r = Lr * math.sin(th) ** 2
                pts.append((hx + side * r * math.sin(th), hy - r * math.cos(th)))
            ld.line(pts, fill=255, width=3, joint="curve")
            if k % 2 == 0:
                bd.line(pts, fill=255, width=46, joint="curve")
    far = L0(); fd = ImageDraw.Draw(far)
    for r in range(1300, 0, -20):
        fd.ellipse((hx - r * 1.5, hy - r, hx + r * 1.5, hy + r), fill=int(255 * max(0, 1 - r / 1000) ** 0.8))
    clear = Image.new("L", (W, H), 255); ImageDraw.Draw(clear).rectangle((0, 0, W, 130), fill=0); ImageDraw.Draw(clear).rectangle((0, H - 130, W, H), fill=0)
    far = ImageChops.multiply(far, clear.filter(ImageFilter.GaussianBlur(30)))
    bands = ImageChops.multiply(bands, far); lines = ImageChops.multiply(lines, far)
    img = lay(img, halftone(bands.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 120 // 255), 9, math.radians(15)), INKS["blue"], -4, 3, 200)
    knock = P.head(30, 1.3)
    lines = ImageChops.subtract(lines, knock)
    img = lay(img, lines, INKS["teal"], 0, 0, 220)
    img = lay(img, lines, INKS["pink"], 5, 3, 60)
    img = Image.composite(riso_paper(191), img, P.head(30, 1.25))
    img = riso_head(img, P)
    page_quote(img, 120, 110, 6, "“the body is turned into a coherent oscillator vibrating in harmony "
               "with the surrounding electrostatic medium”", "riso", 32, plate=True)
    reg_marks(img)
    riso_footer(img, "ENERGY ENTRAINMENT")
    return no_white(grain(img, 26, 1, 193), 120)

# =============================================================================
# 09. SELF COGNITION - knowing that you know: the head inside the head inside the head
# =============================================================================
def selfcog():
    """09 SELF COGNITION (neon, quote page 9).
    Knowing that you know: a big head with smaller heads nested inside it, each centred on the one
    around it.
    """
    img = neon_bg(201)
    P = Place(1080, 545, 760)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    hx, hy = head_center(P)
    for k, (h, c) in enumerate(((390, (150, 120, 220)), (190, (90, 195, 230)), (90, (215, 80, 185)))):
        Q = place_on_head(hx, hy + 6, h)
        img = Image.composite(RGB((7, 6, 30)), img, Q.head(8, 1.15).point(lambda v: v * 8 // 10))
        for poly in (SIDE, FRONT, FLAT):
            img = add(img, glow(colorize(Q.outline(poly, 2), c), ((1, 0.8), (6, 0.4))))
        ink = Q.ink(100, 2.2, 0.4)
        img = neon_fig(img, ink, RGB(c))
    page_quote(img, 120, 110, 9, "“Humans not only know, but they know that they know.”", "neon", 24)
    neon_label(img, "SELF COGNITION", 120)
    return neon_finish(img, 203)

# =============================================================================
# 20B. PATTERNING - a thought-hologram projected out into the universe
# =============================================================================
def patterning():
    """20B PATTERNING (riso, quote page 20).
    The head projects a cone of halftone out to a round 'thought hologram' (interference rings) that holds
    a small copy of the head.
    """
    img = riso_paper(211)
    P = Place(500, 590, 500)
    hx, hy = head_center(P)
    tx, ty, R = 1420, 400, 230
    # the projection cone
    sx, sy = hx + 60, hy - 60
    a = math.atan2(ty - sy, tx - sx); n = (-math.sin(a), math.cos(a))
    cone = L0()
    ImageDraw.Draw(cone).polygon([(sx, sy), (tx + n[0] * R * 0.9, ty + n[1] * R * 0.9), (tx - n[0] * R * 0.9, ty - n[1] * R * 0.9)], fill=255)
    fade = L0(); fd = ImageDraw.Draw(fade)
    for i in range(60):
        r = 40 + i * 22
        fd.ellipse((sx - r, sy - r, sx + r, sy + r), outline=min(255, 60 + i * 4), width=24)
    cone = ImageChops.multiply(cone.filter(ImageFilter.GaussianBlur(8)), fade.filter(ImageFilter.GaussianBlur(10)))
    img = lay(img, halftone(cone.point(lambda v: v * 120 // 255), 8, math.radians(45)), INKS["pink"], 3, -2, 160)
    # the thought-hologram: an interference disc holding a small head
    disc = L0(); ImageDraw.Draw(disc).ellipse((tx - R, ty - R, tx + R, ty + R), fill=255)
    rings = L0(); rd = ImageDraw.Draw(rings)
    for r in range(18, R, 16):
        rd.ellipse((tx - r, ty - r, tx + r, ty + r), outline=255, width=6)
    img = lay(img, halftone(ImageChops.multiply(rings.filter(ImageFilter.GaussianBlur(4)), disc).point(lambda v: v * 160 // 255), 7, math.radians(15)), INKS["blue"], -3, 2)
    ring = L0(); ImageDraw.Draw(ring).ellipse((tx - R, ty - R, tx + R, ty + R), outline=255, width=3)
    img = lay(img, ring, INKS["teal"], 0, 0, 230)
    img = riso_head(img, place_on_head(tx, ty, 260), ghost=False)
    img = riso_head(img, P)
    page_quote(img, 1180, 700, 20, "“the thought patterns generated by our consciousness in a state of expanded "
               "awareness create holograms which represent the situation we desire to bring about”", "riso", 40)
    reg_marks(img)
    riso_footer(img, "PATTERNING · FOCUS 12")
    return no_white(grain(img, 26, 1, 213), 120)

# =============================================================================
# 21B. REMOTE VIEWING - the energy bar turned into a whirling vortex
# =============================================================================
def remoteview():
    """21B REMOTE VIEWING (neon, quote page 21).
    The 'bar of energy' glows in front of the head, and a dashed line runs from it into a whirling spiral
    vortex on the right.
    """
    img = neon_bg(221)
    vx, vy = 1330, 520
    arms = 7
    for k in range(arms):
        pts = []
        for i in range(0, 700):
            t = i / 700
            r = 12 + 520 * t ** 1.4
            th = k * 2 * math.pi / arms + 4.4 * math.pi * (1 - t) ** 0.8
            pts.append((vx + r * math.cos(th) * 1.15, vy + r * math.sin(th) * 0.8))
        c = lerp((80, 200, 228), (215, 80, 185), k / (arms - 1))
        img, _ = neon_line(img, pts, lerp(c, (10, 8, 30), 0.12), 3)
    core = L0(); ImageDraw.Draw(core).ellipse((vx - 10, vy - 10, vx + 10, vy + 10), fill=255)
    img = add(img, glow(colorize(core, (150, 130, 230)), ((4, 1.0), (20, 0.7), (70, 0.4))))
    P = Place(430, 560, 520)
    hx, hy = head_center(P)
    # the bar of energy, then the imagination sent through
    img, _ = neon_line(img, [(hx + 230, hy - 150), (hx + 470, hy - 150)], (150, 130, 230), 7)
    dash = []
    for i in range(0, 40, 2):
        a, b = i / 40, (i + 1) / 40
        x0, y0 = hx + 480 + (vx - hx - 480) * a, hy - 150 + (vy - hy + 150) * a
        x1, y1 = hx + 480 + (vx - hx - 480) * b, hy - 150 + (vy - hy + 150) * b
        img, _ = neon_line(img, [(x0, y0), (x1, y1)], (90, 195, 230), 2, ((1, 0.7), (5, 0.3)))
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    page_quote(img, 120, 110, 21, "“the participant turns his bar of energy into a whirling vortex through which "
               "he sends his imagination in search of new and illuminating insights”", "neon", 42)
    neon_label(img, "REMOTE VIEWING", 120)
    return neon_finish(img, 223)

# =============================================================================
# 20C. PROBLEM SOLVING - the sudden, holistic answer
# =============================================================================
def problem():
    """20C PROBLEM SOLVING (riso, quote page 20).
    The sudden answer: a sunburst of alternating blue and pink rays bursting out from behind the head.
    """
    img = riso_paper(231)
    P = Place(1180, 560, 560)
    hx, hy = head_center(P)
    blue = L0(); pink = L0(); rays = L0()
    bd, pd, rd = ImageDraw.Draw(blue), ImageDraw.Draw(pink), ImageDraw.Draw(rays)
    N = 36
    for k in range(N):
        a0, a1 = k * 2 * math.pi / N, (k + 0.5) * 2 * math.pi / N
        poly = [(hx, hy), (hx + 2400 * math.cos(a0), hy + 2400 * math.sin(a0)), (hx + 2400 * math.cos(a1), hy + 2400 * math.sin(a1))]
        (bd if k % 2 == 0 else pd).polygon(poly, fill=255)
        rd.line([(hx, hy), (hx + 2400 * math.cos(a0), hy + 2400 * math.sin(a0))], fill=255, width=2)
    radial = L0(); fd = ImageDraw.Draw(radial)
    for r in range(1400, 0, -20):
        fd.ellipse((hx - r, hy - r, hx + r, hy + r), fill=int(255 * max(0, 1 - r / 900) ** 1.1))
    img = lay(img, halftone(ImageChops.multiply(blue, radial).point(lambda v: v * 140 // 255), 9, math.radians(15)), INKS["blue"], -4, 3, 200)
    img = lay(img, halftone(ImageChops.multiply(pink, radial).point(lambda v: v * 90 // 255), 8, math.radians(45)), INKS["pink"], 4, -2, 140)
    img = lay(img, ImageChops.multiply(rays, radial), INKS["teal"], 0, 0, 150)
    img = Image.composite(riso_paper(231), img, P.head(26, 1.3))
    img = riso_head(img, P)
    page_quote(img, 120, 110, 20, "“a sudden, holistic perception in which the individual suddenly finds "
               "that he simply knows the answer in all of its ramifications and completely in context”", "riso", 32, plate=True)
    reg_marks(img)
    riso_footer(img, "PROBLEM SOLVING")
    return no_white(grain(img, 26, 1, 233), 120)

# =============================================================================
# 23B. REM SLEEP - rapid eye movement, and the self that slips out
# =============================================================================
def remsleep():
    """23B REM SLEEP (neon, quote page 23).
    The sleeper's face drifting up out of the head in two fading copies, with a rapid-eye-movement trace
    on the right.
    """
    img = neon_bg(241)
    P = Place(1060, 640, 560)
    hx, hy = head_center(P)
    # the slipping-out self, drifting up from the sleeper
    for k, (dy, op) in enumerate(((-170, 0.55), (-330, 0.3))):
        Q = Place(1060 + 30 * (k + 1), 640 + dy, 560)
        g = ImageChops.multiply(Q.ink(100, 2.2, 0.6), Q.head(14, 0.95)).point(lambda v, o=op: int(v * o))
        img = neon_fig(img, g, RGB(lerp((150, 120, 220), (215, 80, 185), k)))
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    # eye-movement trace: quiet, then the rapid bursts
    rnd = random.Random(242)
    pts = []; y0 = 300; x = 1380; v = 0
    while x < W - 120:
        burst = 1580 < x < 1700 or 1760 < x < 1820
        v = (rnd.uniform(-38, 38) if burst and rnd.random() < 0.3 else v * 0.9 + rnd.uniform(-2, 2))
        pts.append((x, y0 + v)); x += 3
    img, _ = neon_line(img, pts, (90, 195, 230), 2)
    d = ImageDraw.Draw(img)
    d.text((1380, y0 - 70), "REM", font=mono(20), fill=(205, 75, 175))
    d.text((1380, y0 + 60), "rapid eye movement", font=mono(14), fill=(120, 135, 195))
    page_quote(img, 120, 110, 23, "“most if not all people reputedly go into an out-of-body state during REM sleep”", "neon", 30)
    neon_label(img, "ROLE OF REM SLEEP", 120)
    return neon_finish(img, 243)

# =============================================================================
# 01. STANDING WAVES - energy drawn up the spine into the ventricles (Exhibit 1, Fig B)
# =============================================================================
def standing():
    """01 STANDING WAVES (riso, quote page 1).
    Exhibit 1 Figure B (side view of the brain), with a column of energy rising up the spine into it,
    pinched into the lobes of a standing wave.
    """
    img = riso_paper(251)
    cx, cy, h = 1240, 380, 480
    m, (x0, y0, sc) = fig_ink("ex1_lateral.png", cx, cy, h, blur=0.4, thr=110)
    sx = x0 + 610 * sc                       # the column rises under the ventricles
    top = y0 + 370 * sc
    col = L0(); cd = ImageDraw.Draw(col)
    for y in range(int(top), H - 120):
        f = (y - top) / (H - 120 - top)
        amp = 70 * abs(math.sin(f * 5 * math.pi))
        cd.line([(sx - amp, y), (sx + amp, y)], fill=int(255 * (1 - f * 0.6)))
    img = lay(img, halftone(col.filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * 170 // 255), 8, math.radians(45)), INKS["pink"], 4, -2, 200)
    env = L0(); ed = ImageDraw.Draw(env)
    for s in (-1, 1):
        ed.line([(sx + s * 70 * abs(math.sin((y - top) / (H - 120 - top) * 5 * math.pi)), y) for y in range(int(top), H - 120, 2)], fill=255, width=3)
    ed.line([(sx, top), (sx, H - 120)], fill=255, width=2)
    img = lay(img, env, INKS["teal"], 0, 0, 220)
    img = riso_fig(img, m, 80, 150)
    img = riso_head(img, Place(380, 760, 330))
    page_quote(img, 120, 110, 1, "“single minded concentration on the process of drawing energy up the spinal cord "
               "ultimately results in what appears to be creation of acoustical standing waves in the cerebral ventricles”", "riso", 34)
    reg_marks(img)
    riso_footer(img, "STANDING WAVES · EXHIBIT 1 · FIGURE B")
    return no_white(grain(img, 26, 1, 253), 120)

# =============================================================================
# 08C. THE PART ENCODES THE WHOLE - the head as a mosaic of itself
# =============================================================================
def mosaic():
    """08C THE PART ENCODES THE WHOLE (riso, quote page 8).
    The big head-in-planes built only out of smaller copies of itself.
    A quadtree picks the tiles: start with big tiles and split any tile that sits on detail (strong contrast
    in the big drawing) or on the outline, down to about 14 px. Each tile is a tiny head-in-planes whose
    brightness follows the big drawing under it, so the face shows up in the pattern of tiles.
    """
    from PIL import ImageStat
    img = riso_paper(151)
    P = Place(1180, 545, 1000)
    big = P.ink(95, 2.4, 0.8)
    for poly in (FRONT, SIDE, FLAT):
        big = ImageChops.lighter(big, P.outline(poly, 6))
    big = big.filter(ImageFilter.GaussianBlur(3))
    head = P.head(6, 1.0)
    cover = head.copy()
    for poly in (FRONT, SIDE, FLAT):
        cover = ImageChops.lighter(cover, P.poly(poly))
    asp = (CX1 - CX0) / (CY1 - CY0)
    tiles = {}
    def tile(th):
        if th not in tiles:
            tw = round(th * asp)
            T = Place(tw / 2, th / 2, th)
            box = (0, 0, tw, th)
            out = L0()
            for poly in (FRONT, SIDE, FLAT):
                out = ImageChops.lighter(out, T.outline(poly, max(1, th // 40)))
            if th >= 40:
                out = ImageChops.lighter(out, T.ink(95, 2.2, 0.35 if th < 80 else 0.5))
            fill = L0()
            for poly, v in ((FLAT, 150), (FRONT, 110), (SIDE, 80)):
                fill = ImageChops.lighter(fill, T.poly(poly, v))
            tiles[th] = (tw, out.crop(box), T.head(0 if th < 40 else 2, 0.95).crop(box), fill.crop(box))
        return tiles[th]
    cells = []
    def visit(x, y, th):
        tw = round(th * asp)
        b = (int(x), int(y), int(x + tw), int(y + th))
        cv = ImageStat.Stat(cover.crop(b)).mean[0]
        if cv < 8:
            return
        sd = ImageStat.Stat(big.crop(b)).stddev[0]
        if th > 14 and (cv < 245 or sd > 34):
            h2 = th / 2
            for dx in (0, 1):
                for dy in (0, 1):
                    visit(x + dx * tw / 2, y + dy * h2, h2)
            return
        if cv > 150:
            cells.append((b, ImageStat.Stat(big.crop(b)).mean[0], ImageStat.Stat(head.crop(b)).mean[0] / 255))
    T0 = 112
    tw0 = T0 * asp
    for j in range(int(P.h // T0) + 2):
        for i in range(int(P.w // tw0) + 2):
            visit(P.ox - 10 + i * tw0, P.oy - 10 + j * T0, T0)
    teal, pink, blue = L0(), L0(), L0()
    for (x0, y0, x1, y1), mv, hv in cells:
        th = y1 - y0
        tw, out, hd, fill = tile(th)
        v = min(1.0, 0.05 + (mv / 255 * 2.8) ** 0.9)
        if th >= 40:
            v = max(v, 0.55)
        teal.paste(ImageChops.lighter(teal.crop((x0, y0, x0 + tw, y0 + th)), out.point(lambda p, v=v: int(p * v))), (x0, y0))
        pink.paste(ImageChops.lighter(pink.crop((x0, y0, x0 + tw, y0 + th)), hd.point(lambda p, v=v, hv=hv: int(p * (0.45 + 0.55 * v) * (0.12 + 0.88 * hv)))), (x0, y0))
        blue.paste(ImageChops.lighter(blue.crop((x0, y0, x0 + tw, y0 + th)), fill.point(lambda p, v=v: int(p * (0.2 + 0.8 * v)))), (x0, y0))
    img = lay(img, blue, INKS["blue"], -2, 1, 190)
    img = lay(img, pink, INKS["pink"], 1, -1, 210)
    img = lay(img, teal, INKS["teal"], 0, 0, 250)
    page_quote(img, 120, 300, 8, "\u201ceach individual piece would recreate the entire holographic image\u201d", "riso", 26)
    d = ImageDraw.Draw(img)
    d.text((124, 470), f"{len(cells)} pieces", font=mono(15), fill=lerp(INKS["pink"], (22, 18, 36), 0.25))
    reg_marks(img)
    riso_footer(img, "THE PART ENCODES THE WHOLE")
    return no_white(grain(img, 22, 1, 153), 120)

# =============================================================================
# the rest: one piece for every page of the report not yet quoted (cover memo, then pages 2-28)
# =============================================================================
def riso_head_inks(img, P, line="teal", mass="pink"):
    """riso_head with the inks moved around: `line` colours the drawing, `mass` the patch behind the head."""
    blue = L0()
    for poly, t in ((FLAT, 150), (FRONT, 105), (SIDE, 70)):
        blue = ImageChops.lighter(blue, ImageChops.multiply(P.poly(poly, t), fbm(30 + t).point(lambda v: 140 + v * 115 // 255)))
    img = lay(img, halftone(blue.filter(ImageFilter.GaussianBlur(3)), 9, math.radians(15)), INKS["blue"], -5, 3)
    img = lay(img, halftone(P.head(40, 1.05).point(lambda v: v * 150 // 255), 8, math.radians(45)), INKS[mass], 4, -2, 200)
    img = lay(img, P.ink(95, 2.4, 0.6), INKS[line], 0, 0, 240)
    edge = L0()
    for poly in (FRONT, SIDE, FLAT):
        edge = ImageChops.lighter(edge, P.outline(poly, 4))
    return lay(img, edge, INKS["blue"], -3, 5, 230)

def dashed(d, a, b, n=30, **kw):
    """Draw a dashed straight line from a to b: n pieces, every other one drawn."""
    for i in range(0, n, 2):
        t0, t1 = i / n, (i + 1) / n
        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], **kw)

# M1. cover memo, page 1 -------------------------------------------------------
def tasking():
    """M1 THE TASKING (riso, cover memo page 1).
    The memo's subject, recipient and date typed out on the left; the head inside a seal-like ring on the
    right.
    """
    img = riso_paper(261)
    P = Place(1380, 560, 640)
    ring = L0(); rd = ImageDraw.Draw(ring)
    hx, hy = head_center(P)
    rd.ellipse((hx - 330, hy - 330, hx + 330, hy + 330), outline=255, width=7)
    rd.ellipse((hx - 300, hy - 300, hx + 300, hy + 300), outline=255, width=2)
    img = lay(img, ring, INKS["pink"], 3, -2, 170)
    img = riso_head(img, P)
    d = ImageDraw.Draw(img)
    rows = [("SUBJECT:", "Analysis and Assessment of Gateway Process"), ("TO:", "Commander"), ("", "US Army Operational Group"), ("DATE:", "June 1983")]
    tc = lerp(INKS["teal"], (22, 18, 36), 0.12)
    for i, (k, v) in enumerate(rows):
        d.text((122, 520 + i * 34), k, font=mono(19), fill=lerp(INKS["pink"], (22, 18, 36), 0.15))
        d.text((240, 520 + i * 34), v, font=mono(19), fill=tc)
    rule = L0(); ImageDraw.Draw(rule).line([(122, 670), (720, 670)], fill=255, width=3)
    img = lay(img, rule, INKS["blue"], 0, 0, 220)
    page_quote(img, 120, 110, "MEMO 1", "“You tasked me to provide an assessment of the Gateway Experience in terms of "
               "its mechanics and ultimate practicality”", "riso", 40)
    reg_marks(img)
    riso_footer(img, "COVER MEMORANDUM · PAGE 1")
    return no_white(grain(img, 26, 1, 263), 120)

# M2. cover memo, page 2 -------------------------------------------------------
def lastword():
    """M2 NOT THE LAST WORD (neon, cover memo page 2).
    A trail of dots shrinking and fading away from the head: the study isn't the last word.
    """
    img = neon_bg(271)
    P = Place(700, 560, 600)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    hx, hy = head_center(P)
    x, y, r = hx + 420, hy + 40, 16
    for k in range(14):
        dot = L0(); ImageDraw.Draw(dot).ellipse((x - r, y - r, x + r, y + r), fill=255)
        c = lerp((90, 195, 230), (215, 80, 185), k / 13)
        img = add(img, glow(colorize(dot.point(lambda v, k=k: int(v * (1 - k / 16))), c), ((1, 1.0), (8, 0.5), (24, 0.25))))
        x += 52 + k * 9; y -= 8 + k * 1.5; r = max(2, r * 0.83)
    page_quote(img, 120, 110, "MEMO 2", "“This study is certainly not designed to be the last word on the subject”", "neon", 36)
    neon_label(img, "COVER MEMORANDUM · PAGE 2", 120)
    return neon_finish(img, 273)

# 02. page 2, Exhibit 1 whole --------------------------------------------------
def cortex():
    """02 THE CORTEX AND THE HOMUNCULUS (neon, page 2).
    All three Exhibit 1 drawings together, each in its own colour.
    """
    img = neon_bg(281)
    for name, cx, cy, h, c in (("ex1_homunculus.png", 1180, 330, 380, (225, 90, 195)),
                               ("ex1_lateral.png", 860, 790, 320, (170, 140, 235)),
                               ("ex1_ventricles.png", 1480, 790, 300, (100, 205, 235))):
        m, _ = fig_ink(name, cx, cy, h, blur=0.5, thr=80)
        img = neon_fig(img, m, RGB(c))
    page_quote(img, 120, 110, 2, "“The Cortex and the Homunculus”", "neon", 30)
    neon_label(img, "EXHIBIT 1 · FIGURES A · B · C", 120)
    return neon_finish(img, 283)

# 04. page 4, the cathode ray tube ---------------------------------------------
def crt():
    """04 CATHODE RAY TUBE (neon, page 4).
    An old monitor showing four brainwave traces that slow down and deepen from left to right (the subject
    relaxing), with scanlines over the screen and the head looking on.
    """
    img = neon_bg(291)
    x0, y0, x1, y1 = 950, 230, 1790, 830
    bez = L0(); bd = ImageDraw.Draw(bez)
    bd.rounded_rectangle((x0, y0, x1, y1), radius=60, outline=255, width=4)
    bd.rounded_rectangle((x0 + 40, y0 + 40, x1 - 40, y1 - 40), radius=80, outline=255, width=2)
    img = add(img, glow(colorize(bez, (150, 120, 220)), ((1, 0.9), (8, 0.4))))
    scr = L0(); ImageDraw.Draw(scr).rounded_rectangle((x0 + 42, y0 + 42, x1 - 42, y1 - 42), radius=78, fill=255)
    img = Image.composite(RGB((8, 14, 34)), img, scr.point(lambda v: v * 8 // 10))
    rnd = random.Random(292)
    for ch in range(4):
        cy = y0 + 130 + ch * 115
        pts = []
        ph = rnd.uniform(0, 6)
        for x in range(x0 + 90, x1 - 89, 2):
            t = (x - x0 - 90) / (x1 - x0 - 180)
            f = 0.30 - 0.24 * t                 # fast and small, then slow and deep
            a = 12 + 30 * t
            ph += f
            pts.append((x, cy + a * math.sin(ph) + rnd.uniform(-3, 3) * (1 - t)))
        img, _ = neon_line(img, pts, lerp((90, 195, 230), (215, 80, 185), ch / 3), 2)
    sl = L0(); sd = ImageDraw.Draw(sl)
    for y in range(y0 + 42, y1 - 42, 4):
        sd.line([(x0, y), (x1, y)], fill=60)
    img = Image.composite(RGB((8, 14, 34)), img, ImageChops.multiply(sl, scr))
    P = Place(430, 600, 460)
    img = neon_head(img, P, tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    page_quote(img, 120, 110, 4, "“Display of the subject's brainwave pattern on a cathode ray tube has proven to be a "
               "laboratory-validated means by which subjects may quickly learn to place themselves in profoundly relaxed states”", "neon", 40)
    neon_label(img, "CATHODE RAY TUBE", 160)
    return neon_finish(img, 293)

# 05. page 5, the beat frequency -----------------------------------------------
def beat():
    """05 BEAT FREQUENCY (riso, page 5).
    A left-ear wave and a right-ear wave of slightly different frequencies, their sum, and the pink 'beat'
    envelope the brain hears.
    """
    img = riso_paper(301)
    P = Place(1340, 400, 470)
    img = riso_head(img, P)
    y1, y2, y3 = 720, 800, 900
    f1, f2 = 2 * math.pi / 46, 2 * math.pi / 51
    w1 = L0(); w2 = L0(); env = L0(); sm = L0()
    xs = range(120, W - 119, 2)
    ImageDraw.Draw(w1).line([(x, y1 + 22 * math.sin(x * f1)) for x in xs], fill=255, width=3)
    ImageDraw.Draw(w2).line([(x, y2 + 22 * math.sin(x * f2)) for x in xs], fill=255, width=3)
    ed = ImageDraw.Draw(env)
    for x in xs:
        a = 60 * abs(math.cos(x * (f1 - f2) / 2))
        ed.line([(x, y3 - a), (x, y3 + a)], fill=255, width=2)
    ImageDraw.Draw(sm).line([(x, y3 + 30 * (math.sin(x * f1) + math.sin(x * f2))) for x in xs], fill=255, width=2)
    img = lay(img, halftone(env.filter(ImageFilter.GaussianBlur(3)).point(lambda v: v * 150 // 255), 7, math.radians(45)), INKS["pink"], 3, -2, 190)
    img = lay(img, w1, INKS["blue"], 0, 0, 230)
    img = lay(img, w2, INKS["teal"], 0, 0, 230)
    img = lay(img, sm, INKS["teal"], 0, 0, 200)
    d = ImageDraw.Draw(img)
    lc = lerp(INKS["teal"], (22, 18, 36), 0.3)
    d.text((W - 300, y1 - 56), "left ear", font=mono(15), fill=lc)
    d.text((W - 300, y2 - 56), "right ear", font=mono(15), fill=lc)
    d.text((W - 300, y3 - 92), "the beat", font=mono(15), fill=lerp(INKS["pink"], (22, 18, 36), 0.2))
    page_quote(img, 120, 110, 5, "“rather than hearing either of the two audible frequencies, the brain chooses to "
               "‘hear’ the difference between them, the ‘beat’ frequency”", "riso", 38)
    reg_marks(img)
    riso_footer(img, "FREQUENCY FOLLOWING RESPONSE")
    return no_white(grain(img, 26, 1, 303), 120)

# 07. page 7, oscillating energy grids -----------------------------------------
def grids():
    """07 OSCILLATING ENERGY GRIDS (riso, page 7).
    A wavy grid over the whole screen, printed strongly where the head and planes are, so the head is made
    of oscillating grid lines.
    """
    img = riso_paper(311)
    P = Place(1180, 545, 680)
    cover = P.head(10, 1.15)
    for poly in (FRONT, SIDE, FLAT):
        cover = ImageChops.lighter(cover, P.poly(poly, 150))
    g = L0(); gd = ImageDraw.Draw(g)
    for y in range(40, H, 26):
        gd.line([(x, y + 7 * math.sin(x / 31 + y / 50)) for x in range(0, W, 4)], fill=255, width=2)
    for x in range(40, W, 26):
        gd.line([(x + 7 * math.sin(y / 31 + x / 50), y) for y in range(0, H, 4)], fill=255, width=2)
    inside = ImageChops.multiply(g, cover.filter(ImageFilter.GaussianBlur(20)))
    outside = g.point(lambda v: v * 22 // 100)
    img = lay(img, outside, INKS["blue"], 0, 0, 200)
    img = lay(img, halftone(cover.filter(ImageFilter.GaussianBlur(20)).point(lambda v: v * 60 // 255), 9, math.radians(15)), INKS["blue"], -4, 3)
    img = lay(img, inside, INKS["pink"], 3, -2, 200)
    img = lay(img, ImageChops.multiply(P.ink(95, 2.4, 0.6), P.head(30, 1.1)), INKS["teal"], 0, 0, 240)
    edge = L0()
    for poly in (FRONT, SIDE, FLAT):
        edge = ImageChops.lighter(edge, P.outline(poly, 4))
    img = lay(img, edge, INKS["teal"], -2, 3, 230)
    page_quote(img, 120, 110, 7, "“Solid matter, in the strict construction of the term, simply does not exist.”", "riso", 30, plate=True)
    reg_marks(img)
    riso_footer(img, "CONSCIOUSNESS AND ENERGY · OSCILLATING ENERGY GRIDS")
    return no_white(grain(img, 26, 1, 313), 120)

# 10. page 10, Exhibit 2 as printed --------------------------------------------
def plate2():
    """10 CONSCIOUSNESS ENERGY GRID (riso, page 10).
    Exhibit 2 printed whole, labels and all: the plate the head drawing itself comes from.
    """
    img = riso_paper(321)
    m, _ = fig_ink("ex2_grid.png", 1010, 610, 520, blur=0.3, thr=110)
    img = riso_fig(img, m, 55, 110)
    page_quote(img, 120, 110, 10, "“The Functions of Brain Hemispheres in Consciousness”", "riso", 34)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 2 · CONSCIOUSNESS ENERGY GRID")
    return no_white(grain(img, 26, 1, 323), 120)

# 11. page 11, infinity --------------------------------------------------------
def infinity():
    """11 INFINITY (neon, page 11).
    A large infinity loop, magenta on one half and cyan on the other, crossing at the head.
    """
    img = neon_bg(331)
    cx, cy, a = 1150, 560, 560
    pts = []
    for i in range(0, 1201):
        t = i / 1200 * 2 * math.pi
        s = 1 + math.sin(t) ** 2
        pts.append((cx + a * math.cos(t) / s, cy + a * 0.9 * math.sin(t) * math.cos(t) / s))
    img, _ = neon_line(img, pts[:601], (215, 80, 185), 3)
    img, _ = neon_line(img, pts[600:], (90, 195, 230), 3)
    img = neon_head(img, place_on_head(cx, cy, 330), tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    page_quote(img, 120, 110, 11, "“It has no beginning, no end, no location. It is conscious force.”", "neon", 30)
    neon_label(img, "TIME-SPACE DIMENSION · INFINITY", 120)
    return neon_finish(img, 333)

# 12. page 12, through the looking glass ---------------------------------------
def lookingglass():
    """12 THROUGH THE LOOKING GLASS (riso, page 12).
    The head in front of an oval mirror. Inside the mirror is its reflection, mirrored and with its inks
    swapped.
    """
    img = riso_paper(341)
    mx, my, rx, ry = 1240, 540, 290, 410
    oval = L0(); ImageDraw.Draw(oval).ellipse((mx - rx, my - ry, mx + rx, my + ry), fill=255)
    img = lay(img, halftone(oval.filter(ImageFilter.GaussianBlur(30)).point(lambda v: v * 70 // 255), 9, math.radians(15)), INKS["blue"], -4, 3)
    other = riso_head_inks(riso_paper(342), Place(W - (mx + 20), 560, 560), line="pink", mass="teal")
    other = ImageOps.mirror(other)
    img = Image.composite(other, img, oval.filter(ImageFilter.GaussianBlur(3)))
    frame = L0(); fd = ImageDraw.Draw(frame)
    fd.ellipse((mx - rx, my - ry, mx + rx, my + ry), outline=255, width=12)
    fd.ellipse((mx - rx - 26, my - ry - 26, mx + rx + 26, my + ry + 26), outline=255, width=3)
    img = lay(img, frame, INKS["teal"], 0, 0, 230)
    img = lay(img, frame, INKS["pink"], 5, 3, 80)
    img = riso_head(img, Place(700, 600, 560))
    page_quote(img, 120, 110, 12, "“human consciousness passes through the looking glass of time-space after the "
               "fashion of Alice beginning her journey into wonderland”", "riso", 34, plate=True)
    reg_marks(img)
    riso_footer(img, "THROUGH THE LOOKING GLASS")
    return no_white(grain(img, 26, 1, 343), 120)

# 13. page 13, Exhibit 3 in ink ------------------------------------------------
def clickedout():
    """13 CLICKED OUT (riso, page 13).
    Exhibit 3 printed in three inks (piece 14C is its neon version).
    """
    img = riso_paper(351)
    m, _ = fig_ink("ex3_absolute.png", 1190, 600, 600, blur=0.4, thr=110)
    img = riso_fig(img, m, 90, 160)
    page_quote(img, 120, 110, 13, "“‘Clicked out’ portion of oscillating energy traversing intermediate dimensions”", "riso", 30)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 3 · PLANCK'S DISTANCE 10⁻³³ CM")
    return no_white(grain(img, 26, 1, 353), 120)

# 16. page 16, the quasar photograph -------------------------------------------
def quasar():
    """16 QUASAR (riso, page 16).
    Exhibit 4 Figure A, the report's photograph of a quasar, printed as big halftone dots: pink for the
    bright core, blue for its wider glow, the scan's own grain faintly in teal.
    """
    img = riso_paper(361)
    ph = Image.open(os.path.join(FIGS, "ex4_quasar.png")).convert("L")
    h = 760; w = int(ph.width * h / ph.height)
    ph = ph.resize((w, h), Image.LANCZOS)
    x0, y0 = 1150 - w // 2, 540 - h // 2
    lum = L0(); lum.paste(ph.filter(ImageFilter.GaussianBlur(6)), (x0, y0))
    raw = L0(); raw.paste(ImageOps.invert(ph).point(lambda v: 255 if v > 128 else 0), (x0, y0))
    box = L0(); ImageDraw.Draw(box).rectangle((x0, y0, x0 + w, y0 + h), fill=255)
    jet = lum.point(lambda v: max(0, min(255, (v - 120) * 2)))
    img = lay(img, halftone(jet, 11, math.radians(45)), INKS["pink"], 4, -2, 230)
    img = lay(img, halftone(jet.filter(ImageFilter.GaussianBlur(30)), 9, math.radians(15)), INKS["blue"], -4, 3, 200)
    img = lay(img, ImageChops.multiply(raw, box).point(lambda v: v * 45 // 100), INKS["teal"], 0, 0, 200)
    lab = L0(); ld = ImageDraw.Draw(lab)
    ld.line([(x0 + w - 60, y0 + int(h * 0.64)), (x0 + w + 50, y0 + int(h * 0.64))], fill=255, width=3)
    img = lay(img, lab, INKS["teal"], 0, 0, 230)
    ImageDraw.Draw(img).text((x0 + w + 62, y0 + int(h * 0.64) - 12), "Jet of Matter", font=mono(18), fill=lerp(INKS["teal"], (22, 18, 36), 0.1))
    img = riso_head(img, Place(330, 760, 300))
    page_quote(img, 120, 110, 16, "“Photograph of Quasar Emitting Jet of Matter”", "riso", 26)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 4 · FIGURE A")
    return no_white(grain(img, 26, 1, 363), 120)

# 17. page 17, Exhibit 5 in ink ------------------------------------------------
def torus5():
    """17 TORUS (riso, page 17).
    Exhibit 5 printed in three inks (piece 15 is its neon version).
    """
    img = riso_paper(371)
    m, _ = fig_ink("ex5_galaxy.png", 1250, 545, 900, blur=0.45, thr=100)
    img = riso_fig(img, m, 90, 170)
    img = riso_head(img, Place(400, 720, 340))
    page_quote(img, 120, 110, 17, "“Relative Position of Our Galaxy in the Universe”", "riso", 28)
    reg_marks(img)
    riso_footer(img, "EXHIBIT 5 · TORUS")
    return no_white(grain(img, 26, 1, 373), 120)

# 18. page 18, the story throughout time ---------------------------------------
def throughtime():
    """18 THROUGHOUT TIME (neon, page 18).
    Nine heads along a spiral from the past (left, magenta) to the future (right, cyan). Nearer heads are
    bigger, and they are drawn back to front so the near ones cover the far ones.
    """
    img = neon_bg(381)
    N = 9
    heads = []
    for k in range(N):
        t = k / (N - 1)
        x = 380 + t * 1220
        ang = t * 2.2 * math.pi
        depth = (math.cos(ang) + 1) / 2
        heads.append((depth, x, 600 + 150 * math.sin(ang), 160 + 230 * depth, t))
    spine = [(380 + i / 400 * 1220, 600 + 150 * math.sin(i / 400 * 2.2 * math.pi)) for i in range(401)]
    img, _ = neon_line(img, spine, (150, 120, 220), 2)
    for depth, x, y, h, t in sorted(heads):
        c = lerp((215, 80, 185), (80, 200, 225), t)
        img = neon_head(img, place_on_head(x, y, h), tint_l=c, tint_r=lerp(c, (150, 120, 220), 0.4), core=0.6 + 0.3 * depth)
    d = ImageDraw.Draw(img)
    for lab, x in (("past", 380), ("present", 990), ("future", 1600)):
        d.text((x - d.textlength(lab, font=mono(15)) / 2, 880), lab, font=mono(15), fill=(120, 135, 195))
    page_quote(img, 120, 110, 18, "“All of the movements of the energies which comprise the universe leave their mark "
               "and hence tell their story throughout time.”", "neon", 44)
    neon_label(img, "THE UNIVERSAL HOLOGRAM", 120)
    return neon_finish(img, 383)

# 24. page 24, pseudoscopic ----------------------------------------------------
def pseudoscopic():
    """24 PSEUDOSCOPIC (riso, page 24).
    On the left the head as normal; on the right the same head mirrored, upside down and with its inks
    swapped: 'inside out or backwards'.
    """
    img = riso_paper(391)
    img = riso_head(img, Place(560, 620, 520))
    other = riso_head_inks(riso_paper(392), Place(560, 620, 520), line="pink", mass="teal")
    other = ImageOps.flip(ImageOps.mirror(other))
    half = L0(); ImageDraw.Draw(half).rectangle((W // 2 + 60, 0, W, H), fill=255)
    img = Image.composite(other, img, half.filter(ImageFilter.GaussianBlur(20)))
    page_quote(img, 760, 110, 24, "“holograms can be viewed pseudoscopically, that is to say inside out or backwards "
               "just as well as they can be seen in proper perspective”", "riso", 40, plate=True)
    d = ImageDraw.Draw(img)
    lc = lerp(INKS["teal"], (22, 18, 36), 0.3)
    d.text((480, 940), "proper perspective", font=mono(15), fill=lc)
    d.text((1300, 940), "inside out, backwards", font=mono(15), fill=lerp(INKS["pink"], (22, 18, 36), 0.25))
    reg_marks(img)
    riso_footer(img, "PSEUDOSCOPIC")
    return no_white(grain(img, 26, 1, 393), 120)

# 26. page 26, step by step ----------------------------------------------------
def steps():
    """26 STEP BY STEP (neon, page 26).
    Glowing steps rising from the bottom left up to the head at the top right, magenta turning to cyan.
    """
    img = neon_bg(401)
    n = 8
    for i in range(n):
        x, y = 260 + i * 175, 930 - i * 78
        poly = [(x, y), (x + 240, y - 18), (x + 330, y + 26), (x + 90, y + 44)]
        c = lerp((215, 80, 185), (80, 200, 225), i / (n - 1))
        m = L0(); ImageDraw.Draw(m).polygon(poly, fill=40)
        img = add(img, colorize(m, c))
        o = L0(); ImageDraw.Draw(o).line(poly + [poly[0]], fill=255, width=2)
        img = add(img, glow(colorize(o, c), ((1, 0.9), (6, 0.45), (20, 0.2))))
    img = neon_head(img, place_on_head(1600, 300, 290), tint_l=(215, 80, 185), tint_r=(80, 200, 225))
    page_quote(img, 120, 110, 26, "“as the insights begin to come and the blockages begin to dissolve, the way ahead "
               "becomes increasingly clear”", "neon", 36)
    neon_label(img, "MOTIVATIONAL ASPECT", 120)
    return neon_finish(img, 403)

# 27. page 27, the multi-focus approach ----------------------------------------
def multifocus():
    """27 MULTI-FOCUS (riso, page 27).
    Three heads (the past, the present and the future) with dashed lines converging on one target.
    """
    img = riso_paper(411)
    tx, ty = 1150, 600
    viewers = [((540, 760, 290), "FOCUS 15 · the immediate past", INKS["blue"]),
               ((1150, 250, 260), "TIME-SPACE · here", INKS["teal"]),
               ((1690, 760, 290), "FOCUS 21 · the immediate future", INKS["pink"])]
    for (x, y, h), lab, ink in viewers:
        ln = L0(); dashed(ImageDraw.Draw(ln), (x, y), (tx, ty), 26, fill=255, width=4)
        img = lay(img, ln, ink, 0, 0, 220)
    rings = L0(); rd = ImageDraw.Draw(rings)
    for r in (18, 46, 74):
        rd.ellipse((tx - r, ty - r, tx + r, ty + r), outline=255, width=5)
    disc = L0(); ImageDraw.Draw(disc).ellipse((tx - 90, ty - 90, tx + 90, ty + 90), fill=255)
    img = Image.composite(riso_paper(411), img, disc)
    img = lay(img, rings, INKS["pink"], 0, 0, 230)
    for (x, y, h), lab, ink in viewers:
        img = Image.composite(riso_paper(411), img, place_on_head(x, y, h).head(20, 1.35))
        img = riso_head(img, place_on_head(x, y, h))
    d = ImageDraw.Draw(img)
    for (x, y, h), lab, ink in viewers:
        d.text((x - d.textlength(lab, font=mono(15)) / 2, y + h * 0.62), lab, font=mono(15), fill=lerp(ink, (22, 18, 36), 0.15))
    page_quote(img, 120, 110, 27, "“one viewing the target object here, in time-space, one viewing it at Focus 15 as it "
               "slips into the immediate past, and one viewing it at Focus 21 as it slips from the immediate future”", "riso", 36)
    reg_marks(img)
    riso_footer(img, "MULTI-FOCUS APPROACH")
    return no_white(grain(img, 26, 1, 413), 120)

# 28. page 28, the bibliography ------------------------------------------------
def bibliography():
    """28 BIBLIOGRAPHY (riso, page 28).
    The report's nine sources as book spines on a shelf, titles running up the spines, and the head as a
    bookend.
    """
    img = riso_paper(421)
    books = [("BENTOV", "STALKING THE WILD PENDULUM"), ("FERGUSON", "KARL PRIBRAM'S CHANGING REALITY"),
             ("GLIEDMAN", "EINSTEIN AGAINST THE ODDS"), ("JAGER", "THE LAMP TURN LASER"),
             ("MONROE", "JOURNEYS OUT OF THE BODY"), ("PURCE", "THE MYSTIC SPIRAL"),
             ("SANNELLA", "KUNDALINI - PSYCHOSIS OR TRANSCENDENCE"), ("STONE", "ALTERED STATES OF CONSCIOUSNESS"),
             ("TART", "ALTERED STATES OF CONSCIOUSNESS")]
    rnd = random.Random(422)
    x, base = 600, 900
    inks = ["blue", "pink", "teal"]
    for i, (au, ti) in enumerate(books):
        bw, bh = rnd.randint(78, 100), rnd.randint(560, 700)
        sp = L0(); ImageDraw.Draw(sp).rectangle((x, base - bh, x + bw, base), fill=255)
        ink = inks[i % 3]
        img = lay(img, halftone(sp.point(lambda v: v * 150 // 255), 8, math.radians(15 + 30 * (i % 3))), INKS[ink], 0, 0, 220)
        ol = L0(); ImageDraw.Draw(ol).rectangle((x, base - bh, x + bw, base), outline=255, width=3)
        img = lay(img, ol, INKS["teal" if ink != "teal" else "blue"], 0, 0, 230)
        txt = f"{ti}   ·   {au}"
        f = mono(17)
        tw = int(ImageDraw.Draw(L0()).textlength(txt, font=f)) + 10
        tim = Image.new("L", (tw, 26), 0); ImageDraw.Draw(tim).text((4, 2), txt, font=f, fill=255)
        tim = tim.rotate(90, expand=True)
        tm = L0(); tm.paste(tim, (x + bw // 2 - 13, base - 30 - tim.height))
        img = Image.composite(riso_paper(421), img, tm)
        x += bw + 10
    shelf = L0(); ImageDraw.Draw(shelf).rectangle((600, base, x + 30, base + 14), fill=255)
    img = lay(img, shelf, INKS["blue"], 0, 0, 230)
    img = riso_head(img, Place(x + 190, base - 170, 300))
    page_quote(img, 120, 110, 28, "“Bentov, Itzhak. Stalking the Wild Pendulum. New York, E. P. Dutton, 1977.”", "riso", 26)
    reg_marks(img)
    riso_footer(img, "BIBLIOGRAPHY")
    return no_white(grain(img, 26, 1, 423), 120)

# =============================================================================
# every piece, in page order: (number, title, the function that draws it). The number is the page
# its quote comes from (M1, M2: the cover memo), lettered when a page has more than one piece.
# The title is used in the label and file name.
SERIES = [("M1", "THE TASKING", tasking), ("M2", "NOT THE LAST WORD", lastword), ("01", "STANDING WAVES", standing),
          ("02", "THE CORTEX AND THE HOMUNCULUS", cortex), ("03", "THE HOMUNCULUS", homunculus),
          ("04", "CATHODE RAY TUBE", crt), ("05", "BEAT FREQUENCY", beat), ("06A", "EARTH RESONANCE", earth),
          ("06B", "BRAIN STIMULATION", brainstim), ("06C", "ENERGY ENTRAINMENT", entrain),
          ("07", "OSCILLATING ENERGY GRIDS", grids), ("08A", "HOLOGRAM", hologram), ("08B", "COSMIC EGG", cosmicegg),
          ("08C", "THE PART ENCODES THE WHOLE", mosaic), ("09", "SELF COGNITION", selfcog),
          ("10", "CONSCIOUSNESS ENERGY GRID", plate2), ("11", "INFINITY", infinity),
          ("12", "THROUGH THE LOOKING GLASS", lookingglass), ("13", "CLICKED OUT", clickedout),
          ("14A", "CLICK-OUT", clickout), ("14B", "PENDULUM", pendulum), ("14C", "THE ABSOLUTE IN INFINITY", absolute),
          ("15", "OUR GALAXY", galaxy), ("16", "QUASAR", quasar), ("17", "TORUS", torus5),
          ("18", "THROUGHOUT TIME", throughtime), ("19A", "ENERGY BALLOON", rebal), ("19B", "RESONATE TUNING", tuning),
          ("20A", "RISO", riso), ("20B", "PATTERNING", patterning), ("20C", "PROBLEM SOLVING", problem),
          ("21A", "COLOR BREATHING", colorbreath), ("21B", "REMOTE VIEWING", remoteview),
          ("22A", "FOCUS LEVELS", focus), ("22B", "THE WHEEL", wheel), ("23A", "HEMISPHERIC SYNC", hemisync),
          ("23B", "REM SLEEP", remsleep), ("24", "PSEUDOSCOPIC", pseudoscopic), ("25", "PAGE 25", page25),
          ("26", "STEP BY STEP", steps), ("27", "MULTI-FOCUS", multifocus), ("28", "BIBLIOGRAPHY", bibliography)]

# =============================================================================
# render: run each piece's function, add the series label at the top left, save it
# =============================================================================
os.makedirs(OUT, exist_ok=True)
for num, title, fn in SERIES:
    if WHICH and num not in WHICH:              # only the numbers given on the command line, if any
        continue
    img = fn()
    # "THE GATEWAY SERIES   14A   CLICK-OUT" on a small dark plate
    lbl = f"THE GATEWAY SERIES   {num}   {title}"
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = d.textbbox((120, 62), lbl, font=mono(16))
    d.rounded_rectangle((x0 - 10, y0 - 7, x1 + 10, y1 + 7), radius=4, fill=(14, 12, 28))
    d.text((120, 62), lbl, font=mono(16), fill=(110, 100, 150))
    slug = title.lower().replace(" ", "-")      # e.g. gateway-series-14a-click-out.jpg
    save(img, f"gateway-series-{num.lower()}-{slug}")
