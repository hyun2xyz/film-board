"""One A4 overview followed by a linked page for every shot. Coordinates run from the top."""

from math import ceil
from pathlib import Path
from statistics import median
from unicodedata import normalize

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

W, H = A4
M = 18 * mm
SPAN = W - 2 * M
SERIF, BOLD = "Nanum", "NanumBold"


def stamp(seconds, precision=3):
    unit = 10**precision
    minute, rem = divmod(round(seconds * unit), 60 * unit)
    hour, minute = divmod(minute, 60)
    return (f"{hour}:" if hour else "") + f"{minute:02}:{rem // unit:02}.{rem % unit:0{precision}}"


def duration(s):
    return s["end"] - s["start"]


def percentages(palette):
    # Allocate tenths by largest remainder so displayed values add up to 100.0%.
    exact = [1000 * weight for _, weight in palette]
    units = [int(value) for value in exact]
    order = sorted(range(len(units)), key=lambda i: exact[i] - units[i], reverse=True)
    for i in order[: 1000 - sum(units)]:
        units[i] += 1
    return [f"{value / 10:.1f}%" for value in units]


def clean(s):
    chars = pdfmetrics.getFont(SERIF).face.charWidths
    return "".join(c if ord(c) in chars else "?" for c in normalize("NFC", " ".join(s.split())))


def label(c, x, y, s, size=9.6, font=SERIF, align="left"):
    c.setFont(font, size)
    draw = {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align]
    draw(x, H - y, clean(s))


def wrap(s, width, size=9.6, font=SERIF):
    lines, line = [], ""
    for word in clean(s).split():
        joined = (line + " " + word).strip()
        if pdfmetrics.stringWidth(joined, font, size) <= width:
            line = joined
            continue
        if line:
            lines.append(line)
        line = ""
        for ch in word:
            if pdfmetrics.stringWidth(line + ch, font, size) > width:
                lines.append(line)
                line = ""
            line += ch
    return lines + ([line] if line else [])


def photo(c, path, x, y, w, h):
    c.drawImage(str(path), x, H - y - h, w, h, preserveAspectRatio=True, anchor="c")


def block(c, x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)
    c.setFillGray(0)


def stripe(c, s, x, y, w, h, vertical=False):
    position = 0
    for color, weight in s["palette"]:
        if vertical:
            block(c, x, y + h * position, w, h * weight, color)
        else:
            block(c, x + w * position, y, w * weight, h, color)
        position += weight


def link(c, key, x, y, w, h):
    c.linkRect("", str(key), (x, H - y - h, x + w, H - y), thickness=0)


def footer(c, page, count):
    if page > 1:
        label(c, M, H - 25, "← 01", 8.5)
        c.setLineWidth(0.4)
        c.line(M, 22, M + 22, 22)
        link(c, "all", M, H - 40, 54, 23)
    label(c, W / 2, H - 23, f"{page:02} / {count + 1:02}", 7.5, align="center")
    c.showPage()


def grid(n, ratio, height):
    # Prefer large pictures and full rows. On 4:3 footage put timings beside the still.
    choices = []
    for columns in range(1, min(n, 6) + 1):
        rows = ceil(n / columns)
        w, h = (SPAN + 12) / columns - 12, height / rows
        for side in (True, False):
            if side and (w < 148 or h < 66):
                continue
            iw = min(w - 53 if side else w, (h - (10 if side else 27)) * ratio)
            if iw <= 0 or (side and iw / ratio < 57):
                continue
            score = iw * n / (rows * columns)
            choices.append((score, columns, w, h, iw, side))
    return max(choices)[1:]


def overview(c, title, shots, frames, ratio):
    c.bookmarkPage("all")
    c.addOutlineEntry("한눈에 보기", "all")
    n, start, end = len(shots), shots[0]["start"], shots[-1]["end"]
    lengths = [duration(s) for s in shots]
    title_lines = wrap(title, SPAN, 20, BOLD)
    if len(title_lines) > 2:
        title_lines = [title_lines[0], title_lines[1][:-2].rstrip() + "…"]
    for i, line in enumerate(title_lines):
        label(c, W / 2, 65 + i * 25, line, 20, BOLD, "center")
    y = 91 + 25 * (len(title_lines) - 1)
    label(
        c,
        W / 2,
        y,
        f"{stamp(start)} – {stamp(end)}     ·     {end - start:.2f}초     ·     {n}샷     ·     평균 {sum(lengths) / n:.2f}초     ·     중앙값 {median(lengths):.2f}초",
        10,
        align="center",
    )
    y += 20
    limit = 20 if ratio < 0.85 else 24
    indices = range(n) if n <= limit else [round(i * (n - 1) / (limit - 1)) for i in range(limit)]
    cols, cw, rh, iw, side = grid(len(indices), ratio, 704 - y)
    ih = iw / ratio
    for pos, idx in enumerate(indices):
        s = shots[idx]
        x = M + (pos % cols) * (cw + 12)
        top = y + (pos // cols) * rh + (rh - ih - (0 if side else 18)) / 2
        px = x if side else x + (cw - iw) / 2
        photo(c, frames / s["frames"][1], px, top, iw, ih)
        if side:
            tx = x + iw + 7
            label(c, tx, top + 15, f"{idx + 1:02}", 14, BOLD)
            label(c, tx, top + 30, stamp(s["start"], 2), 7.5 if s["start"] >= 3600 else 8)
            label(c, tx, top + 43, f"{duration(s):.2f}초", 8)
            stripe(c, s, tx, top + ih - 9, cw - iw - 7, 8)
        else:
            label(c, x, top + ih + 13, f"{idx + 1:02}", 9, BOLD)
            label(c, x + cw, top + ih + 13, stamp(s["start"], 2), 8, align="right")
        link(c, idx + 1, x, top, cw, ih + (0 if side else 17))

    if n > limit:
        label(c, W - M, 710, f"{limit} / {n}", 8.2, align="right")
    for s in shots:
        x = M + SPAN * (s["start"] - start) / (end - start)
        w = SPAN * duration(s) / (end - start)
        stripe(c, s, x, 720, w, 51, True)
        link(c, s["id"], x, 720, w, 51)
    for j in range(5):
        label(
            c,
            M + j * SPAN / 4,
            785,
            stamp(start + (end - start) * j / 4, 2),
            8,
            align="left" if j == 0 else "right" if j == 4 else "center",
        )
    footer(c, 1, n)


def readings(c, s, x, y, width, height, stacked=False):
    stats = [
        ("중간", stamp(s["samples"][1])),
        ("밝기", f"{s['brightness']:.2f}"),
        ("채도", f"{s['saturation']:.2f}"),
        ("변화량", "—" if s["change"] is None else f"{s['change']:.2f}"),
    ]
    c.setLineWidth(0.4)
    if stacked:
        step = height / 4
        for i, (key, value) in enumerate(stats):
            y0 = y + step * i
            c.line(x, H - y0, x + width, H - y0)
            label(c, x + 2, y0 + step / 2 + 3, key, 9)
            label(c, x + width - 2, y0 + step / 2 + 3, value, 10, BOLD, "right")
        c.line(x, H - y - height, x + width, H - y - height)
    else:
        c.line(x, H - y, x + width, H - y)
        for i, (key, value) in enumerate(stats):
            col = x + (i + 0.5) * width / 4
            label(c, col, y + 18, key, 8.5, align="center")
            label(c, col, y + 38, value, 11, BOLD, "center")


def detail(c, s, count, frames, ratio):
    i = s["id"]
    heading = f"샷 {i:02}"
    c.bookmarkPage(str(i))
    c.addOutlineEntry(heading, str(i))
    times = f"{stamp(s['start'])} – {stamp(s['end'])}    ·    {duration(s):.3f}초    ·    {s['frame_count']} f"
    label(c, M, 65, heading, 16, BOLD)
    label(c, W - M, 65, times, 10, align="right")
    c.setLineWidth(0.55)
    c.line(M, H - 79, W - M, H - 79)
    a, b, d = [frames / name for name in s["frames"]]
    t0, t1, t2 = [stamp(t) for t in s["samples"]]
    top, gap = 92, 7
    if ratio < 1.27:
        if ratio < 0.8:
            # Let the centre of a portrait triptych occupy the greatest height.
            big = min(SPAN * 0.46, 402 * ratio)
            small = min((SPAN - big - 2 * gap) / 2, big * 0.80)
            x = (W - big - 2 * small - 2 * gap) / 2
            for path, w, time in [(a, small, t0), (b, big, t1), (d, small, t2)]:
                y = top + (big - w) / ratio / 2
                photo(c, path, x, y, w, w / ratio)
                label(c, x + w / 2, y + w / ratio + 14, time, 8.5, align="center")
                x += w + gap
            bottom = top + big / ratio
        else:
            h = min(404, (SPAN - gap) / (ratio * 1.5))
            w = h * ratio
            sh = (h - 21) / 2
            sw = sh * ratio
            left = (W - w - sw - gap) / 2
            photo(c, b, left, top, w, h)
            for j, (p, t) in enumerate(((a, t0), (d, t2))):
                y = top + j * (sh + 21)
                photo(c, p, left + w + gap, y, sw, sh)
                label(c, left + w + gap + sw / 2, y + sh + 12, t, 8.2, align="center")
            bottom = top + h
        readings(c, s, M, bottom + 28, SPAN, 44)
        palette_y = bottom + 89
    else:
        height = SPAN / ratio
        photo(c, b, M, top, SPAN, height)
        y = top + height + gap
        compact = ratio < 1.61
        small = (SPAN - 2 * gap) / 3 if compact else (SPAN - gap) / 2
        sh = small / ratio
        for j, (p, t) in enumerate(((a, t0), (d, t2))):
            x = M + j * (small + gap)
            photo(c, p, x, y, small, sh)
            label(c, x + small / 2, y + sh + 13, t, 8.2, align="center")
        if compact:
            readings(c, s, M + 2 * (small + gap) + 6, y, small - 6, sh, True)
            palette_y = y + sh + 32
        else:
            readings(c, s, M, y + sh + 32, SPAN, 44)
            palette_y = y + sh + 91
    # Equal widths keep rare colours readable. The separate strip encodes frequency.
    sw = SPAN / len(s["palette"])
    labels = percentages(s["palette"])
    for k, (color, _) in enumerate(s["palette"]):
        x = M + k * sw
        block(c, x, palette_y, sw, 710 - palette_y, color)
        label(c, x + sw / 2, 730, color, 11, BOLD, "center")
        rgb = "  ".join(str(x) for x in bytes.fromhex(color[1:]))
        label(c, x + sw / 2, 747, rgb, 8.6, align="center")
        label(c, x + sw / 2, 763, labels[k], 10.5, align="center")
    stripe(c, s, M, 778, SPAN, 12)
    footer(c, i + 1, count)


def build(path, title, shots, frames):
    for face, weight in [(SERIF, "Regular"), (BOLD, "Bold")]:
        font = Path(__file__).parent / "fonts" / f"NanumMyeongjo-{weight}.ttf"
        pdfmetrics.registerFont(TTFont(face, str(font)))
    with Image.open(frames / shots[0]["frames"][1]) as sample:
        ratio = sample.width / sample.height
    c = Canvas(str(path), pagesize=A4, pageCompression=1, lang="ko-KR")
    c.setTitle(clean(title))
    c.setAuthor("Film Board")
    c.setCreator("Film Board")
    c.setSubject("샷별 스토리보드와 색채 분석")
    overview(c, title, shots, frames, ratio)
    for s in shots:
        detail(c, s, len(shots), frames, ratio)
    c.save()
