"""Reels Primora 9:16: render scene PNG -> MP4 dengan crossfade + musik original.

Pakai: python3 reels_primora.py spec.json out.mp4
spec.json = {"chip":"// pov tim k3","pill":"REELS","theme":"gelap|navy",
             "scenes":[["label","teks [[highlight]]","small|null"], ..., ["","LIST:Item1|Item2",null], ["","CTA:Judul\n[[highlight]]",null]],
             "durations":[3.2, ...], "music":"kalem|upbeat|tegang|lofi"}
Musik memakai file musik original Klaimora di ../musik/ (buatan Claude, bebas hak cipta).
"""
import json, sys, pathlib, subprocess, html
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent
FONTS = (BASE / "fonts").resolve()
SPEC = json.loads(pathlib.Path(sys.argv[1]).read_text())
MUSIC = str(BASE.parent / "musik" / f"musik-{SPEC.get('music', 'kalem')}.mp3")
OUTFILE = pathlib.Path(sys.argv[2]).resolve()
OUT = OUTFILE.parent / "_reels_frames"; OUT.mkdir(parents=True, exist_ok=True)
HANDLE = "@primora_id"

THEMES = {
    "gelap": dict(bg="#0C0C0C", ink="#FFFFFF", hl="#F97316", soft="#D1D5DB", pill="#F97316", pillfg="#0C0C0C", wm="#161616"),
    "navy":  dict(bg="#172033", ink="#FFFFFF", hl="#FBBF24", soft="#CBD5E1", pill="#FBBF24", pillfg="#172033", wm="#1C2840"),
}
T = THEMES[SPEC.get("theme", "gelap")]

def LOGO(s):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="#F97316"/>'
            f'<text x="50" y="69" text-anchor="middle" font-family="PP" font-weight="700" font-size="58" fill="#FFFFFF">P</text></svg>')

def h(s):
    return html.escape(s).replace("[[", '<span class="y">').replace("]]", "</span>").replace("\n", "<br>")

SCENES = [tuple(x) for x in SPEC["scenes"]]

CSS = f"""
@font-face{{font-family:PP;font-weight:600;src:url('file://{FONTS}/Poppins-600.woff2')}}
@font-face{{font-family:PP;font-weight:700;src:url('file://{FONTS}/Poppins-700.woff2')}}
@font-face{{font-family:PP;font-weight:800;src:url('file://{FONTS}/Poppins-800.woff2')}}
@font-face{{font-family:IN;font-weight:500;src:url('file://{FONTS}/Inter-500.woff2')}}
@font-face{{font-family:IN;font-weight:600;src:url('file://{FONTS}/Inter-600.woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;background:{T['bg']};color:{T['ink']};font-family:PP;overflow:hidden;position:relative}}
.wmP{{position:absolute;right:-120px;bottom:260px;font-weight:800;font-size:900px;line-height:1;color:{T['wm']}}}
.chip{{position:absolute;top:220px;left:96px;font-family:IN;font-weight:600;font-size:36px;letter-spacing:2px;text-transform:uppercase;color:{T['hl']}}}
.pill{{position:absolute;top:296px;left:96px;background:{T['pill']};color:{T['pillfg']};font-weight:700;font-size:30px;padding:12px 26px;border-radius:12px;letter-spacing:1px}}
.wrap{{position:absolute;left:96px;right:96px;top:600px}}
.lab{{font-family:IN;font-weight:600;font-size:42px;color:{T['hl']};margin-bottom:34px}}
.big{{font-weight:800;font-size:108px;line-height:1.1;letter-spacing:-2px}}
.big.small{{font-size:84px}}
.y{{color:{T['hl']}}}
.li{{display:flex;gap:30px;align-items:center;font-weight:700;font-size:66px;line-height:1.15;margin:28px 0}}
.li b{{flex:none;font-weight:800;font-size:42px;background:{T['pill']};color:{T['pillfg']};width:84px;height:84px;border-radius:16px;display:flex;align-items:center;justify-content:center}}
.ft{{position:absolute;left:96px;right:96px;bottom:300px;display:flex;align-items:center;gap:20px;font-weight:700;font-size:40px;color:{T['soft']}}}
.cta{{position:absolute;left:96px;right:96px;top:520px}}
"""

def scene_html(lab, txt, size):
    head = f'<div class="wmP">P</div><div class="chip">{h(SPEC.get("chip","// primora"))}</div><div class="pill">{h(SPEC.get("pill","REELS"))}</div>'
    foot = f'<div class="ft">{LOGO(64)}Primora · {HANDLE}</div>'
    if txt.startswith("LIST:"):
        items = "".join(f'<div class="li"><b>{n}</b>{h(t)}</div>' for n, t in enumerate(txt[5:].split("|"), 1))
        body = f'<div class="wrap"><div class="lab">{h(lab)}</div>{items}</div>'
    elif txt.startswith("CTA:"):
        head = '<div class="wmP">P</div>'
        body = (f'<div class="cta">{LOGO(220)}<div class="big small" style="margin-top:70px">{h(txt[4:])}</div>'
                f'<div class="lab" style="margin-top:60px;color:{T["soft"]}">follow {HANDLE}</div></div>')
        foot = ""
    else:
        lab_html = f'<div class="lab">{h(lab)}</div>' if lab else ""
        body = f'<div class="wrap">{lab_html}<div class="big {size or ""}">{h(txt)}</div></div>'
    return f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{head}{body}{foot}</body></html>'

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    for i, (lab, txt, size) in enumerate(SCENES):
        f = OUT / "s.html"; f.write_text(scene_html(lab, txt, size))
        pg.goto(f"file://{f}"); pg.wait_for_timeout(300)
        bottom = pg.evaluate("() => {const m=document.querySelector('.wrap,.cta'); return m?Math.round(m.getBoundingClientRect().bottom):0}")
        if bottom > 1580:
            print(f"!! scene {i} terlalu panjang (bawah {bottom}px, batas 1580)")
        pg.screenshot(path=str(OUT / f"scene{i}.png"))
    b.close()

DUR = SPEC["durations"]
XF = 0.35
inputs, filt = [], []
for i, d in enumerate(DUR):
    inputs += ["-loop", "1", "-t", str(d), "-i", str(OUT / f"scene{i}.png")]
prev = "[0:v]"; off = 0.0
for i in range(1, len(DUR)):
    off += DUR[i - 1] - XF
    lab = f"[v{i}]"
    filt.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.2f}{lab}")
    prev = lab
total = sum(DUR) - XF * (len(DUR) - 1)
filt.append(f"{prev}format=yuv420p[vout]")
filt.append(f"[{len(DUR)}:a]atrim=0:{total:.2f},afade=t=in:d=0.3,afade=t=out:st={total-1.2:.2f}:d=1.2,volume=0.8[aout]")
cmd = ["ffmpeg", "-y", *inputs, "-i", MUSIC, "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]",
       "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
       str(OUTFILE)]
subprocess.run(cmd, check=True, capture_output=True)
print("ok", round(total, 2), "s")
