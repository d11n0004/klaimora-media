"""Reels POV Klaimora 9:16 (jalur pov): render scene PNG -> MP4 dengan crossfade + musik."""
import pathlib, subprocess, html
from playwright.sync_api import sync_playwright

import json, sys
BASE = pathlib.Path(__file__).resolve().parent
FONTS = (BASE / "fonts").resolve()
# Pakai: python3 reels_pov.py spec.json out.mp4
# spec.json = {"chip":"// pov koder","pill":"REELS","scenes":[["label","teks [[highlight]]","small|null"],...,["","LIST:Item1|Item2",null],["","CTA:Judul CTA\n[[highlight]]",null]],"durations":[2.2,...]}
SPEC = json.loads(pathlib.Path(sys.argv[1]).read_text())
# "music": kalem | upbeat | tegang | lofi  (file musik/musik-<nama>.mp3; default kalem)
MUSIC = str(BASE / "musik" / f"musik-{SPEC.get('music', 'kalem')}.mp3")
OUTFILE = pathlib.Path(sys.argv[2]).resolve()
OUT = OUTFILE.parent / "_reels_frames"; OUT.mkdir(parents=True, exist_ok=True)

LOGO = lambda c, s: f'''<svg width="{s}" height="{s}" viewBox="280 250 480 560"><rect x="287" y="253" width="88" height="560" rx="44" fill="{c}"/><polyline points="697,316 437,540 697,764" fill="none" stroke="{c}" stroke-width="88" stroke-linecap="round" stroke-linejoin="round"/><rect x="642" y="484" width="104" height="112" rx="22" fill="#EF7B65"/></svg>'''

def h(s):
    return html.escape(s).replace("[[", '<span class="y">').replace("]]", "</span>").replace("\n", "<br>")

SCENES = [tuple(x) for x in SPEC["scenes"]]

CSS = f"""
@font-face{{font-family:SG;src:url('file://{FONTS}/SpaceGrotesk.ttf')}}
@font-face{{font-family:JB;src:url('file://{FONTS}/JetBrainsMono.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;background:#14284B;color:#fff;font-family:SG;overflow:hidden}}
.chip{{position:absolute;top:220px;left:96px;font-family:JB;font-size:38px;color:#CFE0F5}}
.pill{{position:absolute;top:300px;left:96px;background:#F6C453;color:#14284B;font-weight:700;font-size:32px;padding:12px 26px;border-radius:40px}}
.wrap{{position:absolute;left:96px;right:96px;top:620px}}
.lab{{font-family:JB;font-size:44px;color:#F6C453;margin-bottom:34px}}
.big{{font-weight:700;font-size:118px;line-height:1.05;letter-spacing:-2px}}
.big.small{{font-size:92px}}
.y{{color:#F6C453}}
.li{{display:flex;gap:30px;align-items:center;font-weight:700;font-size:76px;margin:26px 0}}
.li b{{font-family:JB;font-weight:500;font-size:44px;background:#F6C453;color:#14284B;width:84px;height:84px;border-radius:16px;display:flex;align-items:center;justify-content:center}}
.ft{{position:absolute;left:96px;right:96px;bottom:300px;display:flex;align-items:center;gap:18px;font-weight:700;font-size:40px;color:#CFE0F5}}
.cta{{position:absolute;left:96px;right:96px;top:560px;text-align:left}}
"""

def scene_html(i, lab, txt, size):
    head = f'<div class="chip">{h(SPEC.get("chip","// pov koder"))}</div><div class="pill">{h(SPEC.get("pill","REELS"))}</div>'
    foot = f'<div class="ft">{LOGO("#CFE0F5", 52)}@klaimora.id</div>'
    if txt.startswith("LIST:"):
        items = "".join(f'<div class="li"><b>{n}</b>{h(t)}</div>' for n, t in enumerate(txt[5:].split("|"), 1))
        body = f'<div class="wrap"><div class="lab">{h(lab)}</div>{items}</div>'
    elif txt.startswith("CTA:"):
        head = ""
        body = f'<div class="cta">{LOGO("#CFE0F5", 220)}<div class="big" style="margin-top:70px">{h(txt[4:])}</div><div class="lab" style="margin-top:60px;color:#CFE0F5">follow @klaimora.id</div></div>'
        foot = ""
    else:
        lab_html = f'<div class="lab">{h(lab)}</div>' if lab else ""
        body = f'<div class="wrap">{lab_html}<div class="big {size or ""}">{h(txt)}</div></div>'
    return f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{head}{body}{foot}</body></html>'

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    for i, (lab, txt, size) in enumerate(SCENES):
        f = OUT / "s.html"; f.write_text(scene_html(i, lab, txt, size))
        pg.goto(f"file://{f}"); pg.wait_for_timeout(250)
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
