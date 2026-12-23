"""Drawing primitives for the lesson video (1280x720 slides)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
CONTENT_TOP, CONTENT_BOT = 78, 560
SUB_TOP = 572

BG = (15, 23, 42)
PANEL = (30, 41, 59)
WHITE = (241, 245, 249)
GREY = (148, 163, 184)
DIM = (100, 116, 139)
BLUE = (59, 130, 246)
CYAN = (6, 182, 212)
GREEN = (34, 197, 94)
RED = (239, 68, 68)
ORANGE = (249, 115, 22)
YELLOW = (250, 204, 21)
PURPLE = (168, 85, 247)
PINK = (236, 72, 153)
TEAL = (20, 184, 166)

_FD = "/usr/share/fonts/truetype/"
_cache = {}


def font(size, bold=False, mono=False, urdu=False):
    key = (size, bold, mono, urdu)
    if key not in _cache:
        if urdu:
            p = _FD + "noto/NotoNastaliqUrdu-Regular.ttf"
            _cache[key] = ImageFont.truetype(p, size, layout_engine=ImageFont.Layout.RAQM)
        else:
            name = "DejaVuSansMono" if mono else "DejaVuSans"
            if bold:
                name += "-Bold"
            _cache[key] = ImageFont.truetype(_FD + "dejavu/" + name + ".ttf", size)
    return _cache[key]


def lighten(c, f=0.35):
    return tuple(int(v + (255 - v) * f) for v in c)


def darken(c, f=0.45):
    return tuple(int(v * (1 - f)) for v in c)


# ---------------------------------------------------------------- elements
# Each element is a function (img, draw, hl) -> None. hl = newly added in this step.

def box(x, y, w, h, text="", col=BLUE, fs=20, tc=WHITE, bold=True, r=12):
    def f(img, d, hl):
        d.rounded_rectangle([x, y, x + w, y + h], r, fill=darken(col, 0.35),
                            outline=YELLOW if hl else col, width=4 if hl else 2)
        if text:
            d.multiline_text((x + w / 2, y + h / 2), text, font=font(fs, bold), fill=tc,
                             anchor="mm", align="center", spacing=4)
    return f


def circle(cx, cy, r, text="", col=PURPLE, fs=22):
    def f(img, d, hl):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=darken(col, 0.35),
                  outline=YELLOW if hl else col, width=4 if hl else 2)
        if text:
            d.multiline_text((cx, cy), text, font=font(fs, True), fill=WHITE, anchor="mm",
                             align="center", spacing=4)
    return f


def arrow(x1, y1, x2, y2, col=GREY, w=4, label=None, fs=16, dashed=False):
    def f(img, d, hl):
        c = YELLOW if hl else col
        ang = math.atan2(y2 - y1, x2 - x1)
        ex, ey = x2 - 12 * math.cos(ang), y2 - 12 * math.sin(ang)
        if dashed:
            L = math.hypot(ex - x1, ey - y1)
            n = max(1, int(L // 14))
            for i in range(0, n, 2):
                a, b = i / n, min(1, (i + 1) / n)
                d.line([x1 + (ex - x1) * a, y1 + (ey - y1) * a, x1 + (ex - x1) * b, y1 + (ey - y1) * b],
                       fill=c, width=w)
        else:
            d.line([x1, y1, ex, ey], fill=c, width=w)
        p1 = (x2, y2)
        p2 = (x2 - 18 * math.cos(ang - 0.4), y2 - 18 * math.sin(ang - 0.4))
        p3 = (x2 - 18 * math.cos(ang + 0.4), y2 - 18 * math.sin(ang + 0.4))
        d.polygon([p1, p2, p3], fill=c)
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            d.text((mx, my - 6), label, font=font(fs, True), fill=c, anchor="md")
    return f


def txt(x, y, s, fs=24, col=WHITE, bold=False, anchor="la", mono=False, align="left"):
    def f(img, d, hl):
        d.multiline_text((x, y), s, font=font(fs, bold, mono), fill=col, anchor=anchor,
                         align=align, spacing=6)
    return f


def formula(x, y, s, fs=24, col=YELLOW, anchor="la", pad=12):
    """Formula on a dark panel."""
    def f(img, d, hl):
        fnt = font(fs, False, True)
        bb = d.multiline_textbbox((x, y), s, font=fnt, anchor=anchor, spacing=8)
        d.rounded_rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], 10,
                            fill=(2, 6, 23), outline=YELLOW if hl else DIM, width=3 if hl else 1)
        d.multiline_text((x, y), s, font=fnt, fill=col, anchor=anchor, spacing=8)
    return f


def bullets(x, y, items, fs=22, col=WHITE, gap=1.75, dot=CYAN):
    def f(img, d, hl):
        for i, it in enumerate(items):
            yy = y + i * fs * gap
            d.ellipse([x, yy + fs * 0.35, x + 10, yy + fs * 0.35 + 10], fill=dot)
            d.text((x + 22, yy), it, font=font(fs), fill=col)
    return f


def image(src, x, y, w, h, label=None, border=GREY):
    def f(img, d, hl):
        im = src if isinstance(src, Image.Image) else Image.open(src).convert("RGB")
        s = min(w / im.width, h / im.height)
        nw, nh = int(im.width * s), int(im.height * s)
        ox, oy = int(x + (w - nw) // 2), int(y + (h - nh) // 2)
        img.paste(im.resize((nw, nh), Image.LANCZOS), (ox, oy))
        d.rectangle([ox - 2, oy - 2, ox + nw + 1, oy + nh + 1], outline=YELLOW if hl else border,
                    width=3 if hl else 1)
        if label:
            d.text((x + w / 2, oy + nh + 8), label, font=font(17, True), fill=WHITE, anchor="ma")
    return f


def outline(x, y, w, h, col=YELLOW, width=5, label=None):
    def f(img, d, hl):
        d.rounded_rectangle([x, y, x + w, y + h], 8, outline=col, width=width)
        if label:
            d.text((x + 6, y - 6), label, font=font(18, True), fill=col, anchor="ld")
    return f


def hbars(x, y, w, items, vmin, vmax, fmt="{:.2f}", bh=30, gap=10, lw=330, fs=17, ref=None):
    """items: (label, value, color). Horizontal bars; ref=(value,label) draws a vertical line."""
    def f(img, d, hl):
        bw = w - lw - 80
        for i, (lab, v, c) in enumerate(items):
            yy = y + i * (bh + gap)
            d.text((x + lw - 10, yy + bh / 2), lab, font=font(fs, True), fill=WHITE, anchor="rm")
            frac = (v - vmin) / (vmax - vmin)
            d.rounded_rectangle([x + lw, yy, x + lw + max(4, bw * frac), yy + bh], 6, fill=c)
            d.text((x + lw + bw * frac + 8, yy + bh / 2), fmt.format(v), font=font(fs, True),
                   fill=WHITE, anchor="lm")
        if ref:
            rv, rl = ref
            rx = x + lw + bw * (rv - vmin) / (vmax - vmin)
            total = len(items) * (bh + gap)
            for k in range(0, int(total) + 20, 12):
                d.line([rx, y - 14 + k, rx, y - 14 + k + 6], fill=YELLOW, width=3)
            d.text((rx, y - 18), rl, font=font(16, True), fill=YELLOW, anchor="md")
    return f


def table(x, y, colw, rows, fs=17, rh=34, hl_rows=()):
    def f(img, d, hl):
        tw = sum(colw)
        for r, row in enumerate(rows):
            yy = y + r * rh
            fill = darken(BLUE, 0.3) if r == 0 else (PANEL if r % 2 else (22, 32, 50))
            if r in hl_rows:
                fill = (66, 56, 10)
            d.rectangle([x, yy, x + tw, yy + rh], fill=fill)
            xx = x
            for c, cell in enumerate(row):
                d.text((xx + 10, yy + rh / 2), str(cell), font=font(fs, r == 0 or c == 0),
                       fill=WHITE, anchor="lm")
                xx += colw[c]
        d.rectangle([x, y, x + tw, y + rh * len(rows)], outline=YELLOW if hl else DIM, width=2)
    return f


def linechart(x, y, w, h, xs, ys, xlab, ylab, col=CYAN, fmt="{:.2f}", ymin=None, ymax=None):
    def f(img, d, hl):
        lo = ymin if ymin is not None else min(ys) * 0.8
        hi = ymax if ymax is not None else max(ys) * 1.1
        d.line([x, y, x, y + h, x + w, y + h], fill=GREY, width=2)
        pts = []
        for i, (a, b) in enumerate(zip(xs, ys)):
            px = x + 30 + (w - 60) * i / max(1, len(xs) - 1)
            py = y + h - h * (b - lo) / (hi - lo)
            pts.append((px, py))
            d.text((px, y + h + 8), str(a), font=font(16), fill=GREY, anchor="ma")
        d.line(pts, fill=col, width=4)
        for (px, py), b in zip(pts, ys):
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=col)
            d.text((px, py - 12), fmt.format(b), font=font(17, True), fill=WHITE, anchor="md")
        d.text((x + w / 2, y + h + 32), xlab, font=font(16, True), fill=GREY, anchor="ma")
        d.text((x - 8, y - 10), ylab, font=font(16, True), fill=GREY, anchor="ld")
    return f


def poly(points, col=GREY, width=3, fill=None):
    def f(img, d, hl):
        if fill:
            d.polygon(points, fill=fill)
        d.line(points + [points[0]] if fill else points, fill=YELLOW if hl else col, width=width)
    return f


def scatter(pts, col, r=6):
    def f(img, d, hl):
        for (px, py) in pts:
            d.ellipse([px - r, py - r, px + r, py + r], fill=col, outline=WHITE if hl else None)
    return f


def custom(fn):
    """fn(img, draw, hl)"""
    return fn


# ---------------------------------------------------------------- procedural pictures
_rng = np.random.default_rng(7)


def make_photo(w=320, h=240, seed=3):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.zeros((h, w, 3), np.float32)
    t = yy / h
    sky_top, sky_bot = np.array([70, 120, 200]), np.array([250, 190, 140])
    img[:] = (sky_top * (1 - t[..., None]) + sky_bot * t[..., None])
    sun = ((xx - w * 0.72) ** 2 + (yy - h * 0.33) ** 2) < (h * 0.09) ** 2
    img[sun] = [255, 235, 160]
    m1 = h * 0.55 + 28 * np.sin(xx / w * 6.0 + 1) + 14 * np.sin(xx / w * 17)
    img[yy > m1] = [95, 90, 140]
    m2 = h * 0.66 + 18 * np.sin(xx / w * 9.0 + 3) + 8 * np.sin(xx / w * 23)
    img[yy > m2] = [60, 110, 80]
    lake = (yy > h * 0.82)
    img[lake] = np.array([60, 120, 170]) + 20 * np.sin(xx[lake] / 6)[..., None]
    # tree
    tx = w * 0.22
    trunk = (abs(xx - tx) < 5) & (yy > h * 0.55) & (yy < h * 0.8)
    img[trunk] = [90, 60, 40]
    crown = ((xx - tx) ** 2 + (yy - h * 0.5) ** 2) < (h * 0.13) ** 2
    img[crown] = [40, 130, 60]
    # house
    hx0, hx1, hy0, hy1 = int(w * .45), int(w * .6), int(h * .62), int(h * .8)
    img[hy0:hy1, hx0:hx1] = [200, 180, 150]
    img[int(h * .7):hy1, int(w * .51):int(w * .54)] = [110, 70, 50]
    for r in range(int(h * .1)):
        a = hx0 - 6 + r * 1.2
        b = hx1 + 6 - r * 1.2
        if a < b:
            img[hy0 - r, int(a):int(b)] = [170, 60, 50]
    img += rng.normal(0, 2, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def add_scratches(im, seed=1, n=10):
    rng = np.random.default_rng(seed)
    im = im.copy()
    mask = Image.new("L", im.size, 0)
    d, dm = ImageDraw.Draw(im), ImageDraw.Draw(mask)
    w, h = im.size
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        ang = rng.uniform(0, math.pi)
        pts = [(x, y)]
        for _ in range(int(rng.integers(15, 40))):
            ang += rng.normal(0, 0.15)
            x += 6 * math.cos(ang)
            y += 6 * math.sin(ang)
            pts.append((x, y))
        wd = int(rng.integers(1, 3))
        d.line(pts, fill=(245, 245, 235), width=wd)
        dm.line(pts, fill=255, width=wd + 1)
    for _ in range(40):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.ellipse([x, y, x + 2, y + 2], fill=(235, 235, 225))
        dm.ellipse([x, y, x + 2, y + 2], fill=255)
    return im, mask


def add_holes(im, mask, seed=2, n=2):
    rng = np.random.default_rng(seed)
    w, h = im.size
    alpha = Image.new("L", im.size, 0)
    da = ImageDraw.Draw(alpha)
    for _ in range(n):
        cx, cy = rng.uniform(0.15 * w, 0.85 * w), rng.uniform(0.2 * h, 0.8 * h)
        r = rng.uniform(12, 26)
        pts = [(cx + r * (1 + 0.4 * rng.normal()) * math.cos(a), cy + r * (1 + 0.4 * rng.normal()) * math.sin(a))
               for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
        da.polygon(pts, fill=255)
    alpha = alpha.filter(ImageFilter.GaussianBlur(2))
    paper = np.array([228, 214, 180], np.float32) + rng.normal(0, 10, (h, w, 1))
    a = np.array(alpha, np.float32)[..., None] / 255
    out = np.array(im, np.float32) * (1 - a) + paper * a
    m = np.maximum(np.array(mask), (np.array(alpha) > 127) * 255)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), Image.fromarray(m.astype(np.uint8))


def add_grain(im, sigma=18, seed=4):
    rng = np.random.default_rng(seed)
    a = np.array(im, np.float32)
    a += rng.normal(0, sigma, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def add_blur(im, s=1.4):
    return im.filter(ImageFilter.GaussianBlur(s))


def sepia(im, fade=0.35):
    a = np.array(im, np.float32)
    g = a.mean(-1, keepdims=True)
    s = g * np.array([1.07, 0.9, 0.68])
    s = s * (1 - fade) + 200 * fade
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    v = 1 - 0.5 * (((xx - w / 2) / w) ** 2 + ((yy - h / 2) / h) ** 2) * 2
    return Image.fromarray(np.clip(s * v[..., None], 0, 255).astype(np.uint8))


def latent_img(seed=0, n=16, size=150, hue=(0.2, 0.5, 0.9)):
    rng = np.random.default_rng(seed)
    a = rng.normal(0, 1, (n, n, 3))
    a = (a - a.min()) / (a.max() - a.min())
    a = a * np.array(hue) * 255 + 30
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((size, size), Image.NEAREST)
    d = ImageDraw.Draw(im)
    step = size / n
    for i in range(n + 1):
        d.line([i * step, 0, i * step, size], fill=(10, 10, 20))
        d.line([0, i * step, size, i * step], fill=(10, 10, 20))
    return im


# ---------------------------------------------------------------- frame composition
import re as _re
_AR = "\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF"
_SPLIT = _re.compile("[" + _AR + "]+|[^" + _AR + "]+")
_ISAR = _re.compile("[" + _AR + "]")


def _tokens(text):
    """(text, is_latin, space_before) in logical order."""
    out = []
    for wi, word in enumerate(text.split()):
        for pi, p in enumerate(_SPLIT.findall(word)):
            out.append([p, not _ISAR.search(p), pi == 0 and wi > 0])
    return out


def _fonts(size):
    return font(size, urdu=True), font(int(size * 0.8), bold=True)


def _tw(tok, size):
    fu, fl = _fonts(size)
    if tok[1]:
        return fl.getlength(tok[0])
    return fu.getlength(tok[0], direction="rtl", language="ur")


def _draw_line(d, toks, right, cy, size, col, latin_col):
    """Lay out tokens right-to-left; consecutive Latin tokens form one left-to-right run."""
    fu, fl = _fonts(size)
    sp = fu.getlength(" ")
    runs = []
    for t in toks:
        if runs and runs[-1][1] == t[1]:
            runs[-1][0].append(t)
        else:
            runs.append([[t], t[1]])
    x = right
    for ri, (rt, latin) in enumerate(runs):
        if ri > 0 and rt[0][2]:
            x -= sp
        s = ""
        for k, t in enumerate(rt):
            s += (" " if (k > 0 and t[2]) else "") + t[0]
        if latin:
            w = fl.getlength(s)
            d.text((x - w, cy + size * 0.1), s, font=fl, fill=latin_col, anchor="lm")
        else:
            w = fu.getlength(s, direction="rtl", language="ur")
            d.text((x - w, cy), s, font=fu, fill=col, anchor="lm", direction="rtl", language="ur")
        x -= w


def _line_w(toks, size):
    sp = _fonts(size)[0].getlength(" ")
    return sum(_tw(t, size) for t in toks) + sp * sum(1 for k, t in enumerate(toks) if k > 0 and t[2])


def mixed_width(text, size):
    return _line_w(_tokens(text), size)


def draw_mixed(d, text, right, cy, size, col=WHITE, latin_col=None):
    _draw_line(d, _tokens(text), right, cy, size, col, latin_col or col)


def wrap_mixed(text, size, maxw):
    lines, cur = [], []
    for t in _tokens(text):
        if cur and t[2] and _line_w(cur + [t], size) > maxw:
            lines.append(cur)
            t = [t[0], t[1], False]
            cur = [t]
        else:
            cur.append(t)
    if cur:
        lines.append(cur)
    return lines


def render(title_en, title_ur, elements, new_ids, sub_ur, progress, scene_no):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, el in enumerate(elements):
        el(img, d, i in new_ids)
    # header (drawn after content so nothing overlaps it)
    d.rectangle([0, 0, W, 64], fill=PANEL)
    d.rectangle([0, 64, W, 67], fill=BLUE)
    if scene_no is not None:
        d.rounded_rectangle([14, 14, 62, 50], 8, fill=BLUE)
        d.text((38, 32), str(scene_no), font=font(22, True), fill=WHITE, anchor="mm")
    uw = 0
    if title_ur:
        uw = mixed_width(title_ur, 26)
        draw_mixed(d, title_ur, W - 18, 30, 26, YELLOW)
    avail = W - 76 - uw - 50
    fs = 26
    while fs > 16 and font(fs, True).getlength(title_en) > avail:
        fs -= 1
    d.text((76, 32), title_en, font=font(fs, True), fill=WHITE, anchor="lm")
    # subtitle panel
    d.rectangle([0, SUB_TOP, W, H], fill=(2, 6, 23))
    d.rectangle([0, SUB_TOP, W, SUB_TOP + 2], fill=DIM)
    if sub_ur:
        draw_urdu(d, sub_ur, W // 2, SUB_TOP + 8, W - 60, H - 14)
    d.rectangle([0, H - 6, int(W * progress), H], fill=CYAN)
    return img


def draw_urdu(d, text, cx, top, maxw, bottom):
    for size in (28, 26, 24, 22, 20, 18):
        lines = wrap_mixed(text, size, maxw)
        lh = int(size * 1.75)
        if len(lines) * lh <= bottom - top:
            break
    y = top + ((bottom - top) - len(lines) * lh) / 2
    for ln in lines:
        lw = _line_w(ln, size)
        _draw_line(d, ln, cx + lw / 2, y + lh / 2, size, WHITE, (125, 211, 252))
        y += lh
