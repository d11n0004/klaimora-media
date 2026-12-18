"""Render template konten IG Klaimora (6 jalur warna) ke PNG 1080x1350.

Pakai: python3 render_konten_ig.py posts.json out_dir
posts.json = daftar slide: {"file":..., "lane":..., "type":..., ...isi}
Jalur: edukasi, verifikator, kuis, pov, kamus, jualan.
Tipe slide: cover, point, quiz, sales.
Font: folder _tools/fonts (SpaceGrotesk.ttf, JetBrainsMono.ttf, PlusJakartaSans.ttf).
Teks [[kata]] = highlight warna aksen jalur; \\n = baris baru.
"""
import json, sys, html, base64, pathlib
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent
FONTS = (BASE / "fonts").resolve()

LANES = {
    # bg, ink(judul), sub, body, pill bg/fg, chip, watermark, cursor watermark, garis, K logo, box bg, box border, box label
    "edukasi":     dict(bg="#F4F8FC", ink="#14284B", sub="#2B579A", body="#3A4A66", pill="#EF7B65", pillfg="#14284B", chip="#2B579A", wm="#CFE0F5", wmc="#F8D3CB", line="#CFE0F5", k="#2B579A", box="#FFFFFF", boxb="#CFE0F5", boxl="#C2492F", badge="#2B579A", badgefg="#FFFFFF"),
    "verifikator": dict(bg="#FDE3DC", ink="#14284B", sub="#C2492F", body="#3A4A66", pill="#14284B", pillfg="#FDE3DC", chip="#C2492F", wm="#F8CBBE", wmc="#F4B3A2", line="#F3C2B4", k="#2B579A", box="#FFF7F4", boxb="#F3C2B4", boxl="#C2492F", badge="#C2492F", badgefg="#FFFFFF"),
    "kuis":        dict(bg="#F6C453", ink="#14284B", sub="#14284B", body="#14284B", pill="#14284B", pillfg="#F6C453", chip="#14284B", wm="#F9D47F", wmc="#F7B98A", line="#E0AE3E", k="#14284B", box="#FFF6DC", boxb="#14284B", boxl="#14284B", badge="#14284B", badgefg="#F6C453"),
    "pov":         dict(bg="#14284B", ink="#FFFFFF", sub="#F6C453", body="#CFE0F5", pill="#F6C453", pillfg="#14284B", chip="#CFE0F5", wm="#1D355F", wmc="#4A3A4F", line="#2A4470", k="#CFE0F5", box="#1D355F", boxb="#2A4470", boxl="#F6C453", badge="#F6C453", badgefg="#14284B"),
    "kamus":       dict(bg="#DDF2EA", ink="#14284B", sub="#1F7A63", body="#3A4A66", pill="#1F7A63", pillfg="#FFFFFF", chip="#1F7A63", wm="#BFE6D7", wmc="#F5C9BD", line="#B5DFCF", k="#2B579A", box="#FFFFFF", boxb="#B5DFCF", boxl="#1F7A63", badge="#1F7A63", badgefg="#FFFFFF"),
    "jualan":      dict(bg="#2B579A", ink="#FFFFFF", sub="#CFE0F5", body="#CFE0F5", pill="#EF7B65", pillfg="#14284B", chip="#CFE0F5", wm="#3866AA", wmc="#B8746F", line="#4A75B5", k="#FFFFFF", box="#244C88", boxb="#4A75B5", boxl="#F6C453", badge="#EF7B65", badgefg="#14284B"),
}

def logo(color, size=36):
    return f'''<svg width="{size}" height="{size}" viewBox="280 250 480 560"><rect x="287" y="253" width="88" height="560" rx="44" fill="{color}"/>
<polyline points="697,316 437,540 697,764" fill="none" stroke="{color}" stroke-width="88" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="642" y="484" width="104" height="112" rx="22" fill="#EF7B65"/></svg>'''

def watermark(c, cc):
    return f'''<svg class="wm" viewBox="280 250 480 560"><rect x="287" y="253" width="88" height="560" rx="44" fill="{c}"/>
<polyline points="697,316 437,540 697,764" fill="none" stroke="{c}" stroke-width="88" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="642" y="484" width="104" height="112" rx="22" fill="{cc}"/></svg>'''

def e(s):
    return html.escape(s or "").replace("[[", '<span class="hl">').replace("]]", "</span>").replace("\n", "<br>")

CSS = """
@font-face{font-family:SG;src:url('file://%(f)s/SpaceGrotesk.ttf')}
@font-face{font-family:JB;src:url('file://%(f)s/JetBrainsMono.ttf')}
@font-face{font-family:PJ;src:url('file://%(f)s/PlusJakartaSans.ttf')}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden}
.s{position:relative;width:1080px;height:1350px;background:var(--bg);color:var(--ink);padding:88px;font-family:SG}
.chip{font-family:JB;font-size:30px;color:var(--chip);letter-spacing:.5px}
.wm{position:absolute;right:-120px;bottom:150px;width:400px;height:466px}
.mid{position:absolute;left:88px;right:88px;top:330px}
.pill{display:inline-block;background:var(--pill);color:var(--pillfg);font-family:SG;font-weight:700;font-size:26px;padding:12px 22px;border-radius:40px;letter-spacing:.5px;margin-bottom:34px}
h1{font-family:SG;font-weight:700;font-size:86px;line-height:1.06;letter-spacing:-1.5px;color:var(--ink)}
h1 .hl,h2 .hl{color:var(--sub)}
.sub{font-family:SG;font-weight:500;font-size:38px;line-height:1.3;color:var(--sub);margin-top:34px;max-width:660px}
.go{font-family:JB;font-size:30px;color:var(--ink);margin-top:46px}
.ft{position:absolute;left:88px;right:88px;bottom:88px;border-top:2px solid var(--line);padding-top:30px;display:flex;justify-content:space-between;align-items:center}
.ft .h{display:flex;align-items:center;gap:14px;font-family:SG;font-weight:700;font-size:30px;color:var(--ink)}
.ft .n{font-family:JB;font-size:28px;color:var(--chip)}
.top{display:flex;align-items:center;gap:22px}
.badge{width:84px;height:84px;border-radius:18px;background:var(--badge);color:var(--badgefg);font-family:JB;font-size:38px;display:flex;align-items:center;justify-content:center}
h2{font-family:SG;font-weight:700;font-size:66px;line-height:1.1;letter-spacing:-1px;color:var(--ink)}
.body{font-family:PJ;font-size:36px;line-height:1.5;color:var(--body);margin-top:30px}
.box{margin-top:44px;background:var(--box);border:2px solid var(--boxb);border-radius:28px;padding:38px 42px}
.box .l{font-family:JB;font-size:26px;color:var(--boxl);margin-bottom:14px}
.box .t{font-family:SG;font-weight:500;font-size:36px;line-height:1.35;color:var(--ink)}
.opt{display:flex;gap:24px;align-items:center;background:var(--box);border:3px solid var(--boxb);border-radius:22px;padding:24px 30px;margin-top:20px;font-family:SG;font-weight:500;font-size:36px}
.opt b{font-family:JB;font-weight:500;background:var(--badge);color:var(--badgefg);width:58px;height:58px;border-radius:12px;display:flex;align-items:center;justify-content:center;flex:none;font-size:30px}
.case{font-family:PJ;font-size:34px;line-height:1.5;color:var(--body);margin-top:26px;margin-bottom:12px}
.price{margin-top:40px}
.price s{display:block;font-family:SG;font-size:36px;color:var(--sub)}
.price b{font-family:SG;font-weight:700;font-size:76px;color:#F6C453}
.btn{display:inline-block;background:#EF7B65;color:#14284B;font-family:SG;font-weight:700;font-size:34px;padding:22px 36px;border-radius:18px;margin-top:30px}
.mock{position:absolute;right:0px;bottom:150px;width:540px}
"""

def slide_html(p):
    L = LANES[p["lane"]]
    vars_ = ";".join(f"--{k}:{v}" for k, v in L.items())
    t = p["type"]
    foot = f'<div class="ft"><div class="h">{logo(L["k"],38)}@klaimora.id</div><div class="n">{e(p.get("counter",""))}</div></div>'
    wm = watermark(L["wm"], L["wmc"]) if p.get("wm", t in ("cover",)) else ""
    if t == "cover":
        pill = f'<div class="pill">{e(p["pill"])}</div>' if p.get("pill") else ""
        sub = f'<div class="sub">{e(p["sub"])}</div>' if p.get("sub") else ""
        go = f'<div class="go">{e(p.get("go","geser →"))}</div>'
        inner = f'<div class="chip">{e(p["chip"])}</div>{wm}<div class="mid">{pill}<h1>{e(p["title"])}</h1>{sub}{go}</div>'
    elif t == "point":
        box = f'<div class="box"><div class="l">{e(p["box_label"])}</div><div class="t">{e(p["box"])}</div></div>' if p.get("box") else ""
        inner = f'<div class="top"><div class="badge">{e(p["num"])}</div><div class="chip">{e(p["label"])}</div></div><div class="mid" style="top:300px"><h2>{e(p["title"])}</h2><div class="body">{e(p["body"])}</div>{box}</div>'
    elif t == "quiz":
        opts = "".join(f'<div class="opt"><b>{k}</b><span>{e(v)}</span></div>' for k, v in p["options"])
        inner = f'<div class="chip">{e(p["chip"])}</div><div class="mid" style="top:200px"><div class="pill">{e(p["pill"])}</div><h2>{e(p["title"])}</h2><div class="case">{e(p["case"])}</div>{opts}<div class="go">{e(p.get("go",""))}</div></div>'
    elif t == "sales":
        mock = f'<img class="mock" src="data:image/png;base64,{base64.b64encode((BASE/p["mockup"]).read_bytes()).decode()}">' if p.get("mockup") else ""
        # Aturan 18 Des 2026: tanpa harga di gambar. Harga hanya dirender kalau "price" diisi eksplisit (default: kosong).
        price_html = f'<div class="price"><s>{e(p["strike"])}</s><b>{e(p["price"])}</b></div>' if p.get("price") else ""
        inner = f'<div class="chip">{e(p["chip"])}</div>{mock}<div class="mid" style="top:250px;right:88px"><div class="pill">{e(p["pill"])}</div><h1 style="font-size:80px;max-width:900px">{e(p["title"])}</h1><div class="sub" style="max-width:480px;font-size:34px">{e(p["sub"])}</div>{price_html}<div class="btn">{e(p["cta"])}</div></div>'
    else:
        raise ValueError(t)
    return f'<html><head><meta charset="utf-8"><style>{CSS % {"f": FONTS}}</style></head><body><div class="s" style="{vars_}">{inner}{foot}</div></body></html>'

def main(spec, out):
    posts = json.loads(pathlib.Path(spec).read_text())
    out = pathlib.Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for p in posts:
            f = out / "tmp.html"; f.write_text(slide_html(p))
            pg.goto(f"file://{f}"); pg.wait_for_timeout(250)
            pg.screenshot(path=str(out / p["file"]))
            print("ok", p["file"])
        f.unlink(); b.close()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
