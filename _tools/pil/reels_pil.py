"""Port Pillow dari _tools/reels_pov.py (layout & warna sama), tanpa playwright/chrome.
Pakai: python3 -I reels_pil.py <tools_dir> spec.json out.mp4"""
import sys, json, pathlib, subprocess, re
from PIL import Image, ImageDraw, ImageFont

TOOLS = pathlib.Path(sys.argv[1]).resolve()
SPEC = json.loads(pathlib.Path(sys.argv[2]).read_text())
OUTFILE = pathlib.Path(sys.argv[3]).resolve()
FR = OUTFILE.parent / ("_frames_" + OUTFILE.stem); FR.mkdir(parents=True, exist_ok=True)
MUSIC = TOOLS / "musik" / f"musik-{SPEC.get('music','kalem')}.mp3"
W, H = 1080, 1920
BG, WHITE, YEL, PALE, NAVY, CORAL = "#14284B", "#FFFFFF", "#F6C453", "#CFE0F5", "#14284B", "#EF7B65"

def font(name, size, wght):
    f = ImageFont.truetype(str(TOOLS / "fonts" / name), size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f
SG = lambda s, w=400: font("SpaceGrotesk.ttf", s, w)
JB = lambda s, w=400: font("JetBrainsMono.ttf", s, w)

def logo(c, s):
    k = 4; S = s * k; sc = S / 560.0; ox = (S - 480 * sc) / 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x, y: (ox + (x - 280) * sc, (y - 250) * sc)
    d.rounded_rectangle([*P(287, 253), *P(375, 813)], radius=44 * sc, fill=c)
    pts = [P(697, 316), P(437, 540), P(697, 764)]
    sw = 88 * sc; d.line(pts, fill=c, width=int(sw), joint="curve")
    for p in pts: d.ellipse([p[0] - sw / 2, p[1] - sw / 2, p[0] + sw / 2, p[1] + sw / 2], fill=c)
    d.rounded_rectangle([*P(642, 484), *P(746, 596)], radius=22 * sc, fill=CORAL)
    return im.resize((s, s), Image.LANCZOS)

def tokens(txt):
    """-> list of lines, each list of (word, highlighted)"""
    out, hl = [], False
    for raw in txt.split("\n"):
        line = []; endsp = True
        for part in re.split(r"(\[\[|\]\])", raw):
            if part == "[[": hl = True; continue
            if part == "]]": hl = False; continue
            if part == "": continue
            for i, wd in enumerate(part.split(" ")):
                if wd == "": continue
                glue = (i == 0 and part[:1] != " " and not endsp and line != [])
                line.append([wd, hl, glue])
            endsp = part.endswith(" ")
        out.append(line)
    return out

def wlen(f, s, ls):
    return f.getlength(s) + ls * max(len(s) - 1, 0)

def draw_word(d, x, y, s, f, fill, ls):
    if ls == 0: d.text((x, y), s, font=f, fill=fill); return
    for i, ch in enumerate(s):
        d.text((x + f.getlength(s[:i]) + ls * i, y), ch, font=f, fill=fill)

def draw_rich(d, x0, y0, maxw, txt, f, lh, ls=0):
    sp = f.getlength(" ")
    asc, desc = f.getmetrics(); off = (lh - (asc + desc)) / 2
    y = y0
    for line in tokens(txt):
        # merge glued pieces into words of segments
        words = []
        for wd, hl, glue in line:
            if glue and words: words[-1].append((wd, hl))
            else: words.append([(wd, hl)])
        rows, cur, cw = [], [], 0
        for w in words:
            ww = sum(wlen(f, s, ls) for s, _ in w)
            add = ww if not cur else cw + sp + ww
            if cur and add > maxw: rows.append(cur); cur, cw = [w], ww
            else: cur.append(w); cw = add
        rows.append(cur)
        for r in rows:
            x = x0
            for w in r:
                for s, hl in w:
                    draw_word(d, x, y + off, s, f, YEL if hl else WHITE, ls); x += wlen(f, s, ls)
                x += sp
            y += lh
    return y

def lab_draw(d, x, y, s, color=YEL):
    f = JB(44); lh = round(44 * 1.32)
    asc, desc = f.getmetrics()
    draw_rich_plain(d, x, y + (lh - asc - desc) / 2, s, f, color)
    return y + lh

def draw_rich_plain(d, x, y, s, f, color):
    d.text((x, y), s.replace("[[", "").replace("]]", ""), font=f, fill=color)

def scene(lab, txt, size):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    head = foot = True
    if txt.startswith("CTA:"):
        head = foot = False
        lg = logo(PALE, 220); im.paste(lg, (96, 560), lg)
        y = 560 + 220 + 70
        y = draw_rich(d, 96, y, 888, txt[4:], SG(118, 700), round(118 * 1.05), -2)
        lab_draw(d, 96, y + 60, "follow @klaimora.id", PALE)
    elif txt.startswith("LIST:"):
        y = 620
        if lab: y = lab_draw(d, 96, y, lab)
        y += 34 - 26
        f = SG(76, 700); rowh = round(76 * 1.28); bf = JB(44, 500)
        for n, t in enumerate(txt[5:].split("|"), 1):
            y += 26
            by = y + (rowh - 84) / 2
            d.rounded_rectangle([96, by, 96 + 84, by + 84], radius=16, fill=YEL)
            d.text((96 + 42, by + 42), str(n), font=bf, fill=NAVY, anchor="mm")
            draw_rich(d, 96 + 84 + 30, y, 888 - 114, t, f, rowh)
            y += rowh
    else:
        y = 620
        if lab: y = lab_draw(d, 96, y, lab) + 34
        fs = 92 if size == "small" else 118
        draw_rich(d, 96, y, 888, txt, SG(fs, 700), round(fs * 1.05), -2)
    if head:
        d.text((96, 220), SPEC.get("chip", "// pov koder"), font=JB(38), fill=PALE)
        pf = SG(32, 700); pt = SPEC.get("pill", "REELS"); tw = pf.getlength(pt); ph = round(32 * 1.28) + 24
        d.rounded_rectangle([96, 300, 96 + tw + 52, 300 + ph], radius=ph / 2, fill=YEL)
        d.text((96 + 26 + tw / 2, 300 + ph / 2), pt, font=pf, fill=NAVY, anchor="mm")
    if foot:
        lg = logo(PALE, 52); top = 1620 - 52; im.paste(lg, (96, top), lg)
        d.text((96 + 52 + 18, top + 26), "@klaimora.id", font=SG(40, 700), fill=PALE, anchor="lm")
    return im

for i, (lab, txt, size) in enumerate(SPEC["scenes"]):
    scene(lab, txt, size).save(FR / f"scene{i}.png")

DUR = SPEC["durations"]; XF = 0.35
inputs, filt = [], []
for i, dd in enumerate(DUR): inputs += ["-loop", "1", "-t", str(dd), "-i", str(FR / f"scene{i}.png")]
prev = "[0:v]"; off = 0.0
for i in range(1, len(DUR)):
    off += DUR[i - 1] - XF; lab = f"[v{i}]"
    filt.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.2f}{lab}"); prev = lab
total = sum(DUR) - XF * (len(DUR) - 1)
filt.append(f"{prev}format=yuv420p[vout]")
filt.append(f"[{len(DUR)}:a]atrim=0:{total:.2f},afade=t=in:d=0.3,afade=t=out:st={total-1.2:.2f}:d=1.2,volume=0.8[aout]")
cmd = ["ffmpeg", "-y", *inputs, "-i", str(MUSIC), "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]",
       "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(OUTFILE)]
subprocess.run(cmd, check=True, capture_output=True)
print("ok", OUTFILE.name, round(total, 2), "s")
