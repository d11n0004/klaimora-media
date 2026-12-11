"""Render konten carousel Primora ke PNG 1080x1350.

Pakai: python3 render_primora.py spec.json out_dir
spec.json = daftar slide: {"file":..., "lane":..., "type":..., ...isi}
Jalur (lane): edukasi (gelap), ceklis (krem), pov (navy), jualan (oranye).
Tipe slide: cover, point, list, sales.
  cover : chip, pill, title, sub, go
  point : num, label, title, body, box_label, box
  list  : chip, title, items[[tanda, teks], ...], note
  sales : chip, pill, title, items[...], note, cta
Teks [[kata]] = highlight aksen jalur; \\n = baris baru.
Font Poppins (judul) + Inter (isi) di folder fonts/.
Footer navy: logo P + "Primora" + @primora_id + nomor slide.
"""
import json, sys, html, pathlib
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent
FONTS = (BASE / "fonts").resolve()
HANDLE = "@primora_id"

LANES = {
    # bg, ink (judul), hl (highlight), body, chip, pill bg/fg, box, box border, box label, badge bg/fg, wm (huruf P watermark)
    "edukasi": dict(bg="#0C0C0C", ink="#FFFFFF", hl="#F97316", body="#D1D5DB", chip="#F97316", pill="#F97316", pillfg="#0C0C0C", box="#1F2937", boxb="#374151", boxl="#FBBF24", badge="#F97316", badgefg="#0C0C0C", wm="#1A1A1A"),
    "ceklis":  dict(bg="#FFF7ED", ink="#172033", hl="#C2530A", body="#3F3F46", chip="#C2530A", pill="#172033", pillfg="#FFF7ED", box="#FFFFFF", boxb="#FED7AA", boxl="#C2530A", badge="#F97316", badgefg="#FFFFFF", wm="#FFEBD6"),
    "pov":     dict(bg="#172033", ink="#FFFFFF", hl="#FBBF24", body="#CBD5E1", chip="#FBBF24", pill="#FBBF24", pillfg="#172033", box="#1F2A44", boxb="#33415C", boxl="#FBBF24", badge="#FBBF24", badgefg="#172033", wm="#1C2840"),
    "jualan":  dict(bg="#F97316", ink="#0C0C0C", hl="#FFFFFF", body="#1F1300", chip="#0C0C0C", pill="#0C0C0C", pillfg="#F97316", box="#FFF3E8", boxb="#FDBA74", boxl="#C2530A", badge="#0C0C0C", badgefg="#F97316", wm="#FB8A3C"),
}

def logo(size=44, bg="#F97316", fg="#FFFFFF"):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="{bg}"/>'
            f'<text x="50" y="69" text-anchor="middle" font-family="PP" font-weight="700" font-size="58" fill="{fg}">P</text></svg>')

def e(s):
    return html.escape(s or "").replace("[[", '<span class="hl">').replace("]]", "</span>").replace("\n", "<br>")

CSS = """
@font-face{font-family:PP;font-weight:500;src:url('file://%(f)s/Poppins-500.woff2')}
@font-face{font-family:PP;font-weight:600;src:url('file://%(f)s/Poppins-600.woff2')}
@font-face{font-family:PP;font-weight:700;src:url('file://%(f)s/Poppins-700.woff2')}
@font-face{font-family:PP;font-weight:800;src:url('file://%(f)s/Poppins-800.woff2')}
@font-face{font-family:IN;font-weight:400;src:url('file://%(f)s/Inter-400.woff2')}
@font-face{font-family:IN;font-weight:500;src:url('file://%(f)s/Inter-500.woff2')}
@font-face{font-family:IN;font-weight:600;src:url('file://%(f)s/Inter-600.woff2')}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden}
.s{position:relative;width:1080px;height:1350px;background:var(--bg);color:var(--ink);padding:84px;font-family:PP;overflow:hidden}
.wmP{position:absolute;right:-90px;bottom:120px;font-family:PP;font-weight:800;font-size:760px;line-height:1;color:var(--wm)}
.chip{position:relative;font-family:IN;font-weight:600;font-size:28px;color:var(--chip);letter-spacing:2px;text-transform:uppercase}
.mid{position:absolute;left:84px;right:84px;top:300px}
.pill{display:inline-block;background:var(--pill);color:var(--pillfg);font-family:PP;font-weight:700;font-size:26px;padding:12px 24px;border-radius:10px;letter-spacing:1px;margin-bottom:34px}
h1{font-family:PP;font-weight:800;font-size:82px;line-height:1.1;letter-spacing:-1.5px;color:var(--ink)}
.hl{color:var(--hl)}
.sub{font-family:IN;font-weight:500;font-size:36px;line-height:1.45;color:var(--body);margin-top:34px;max-width:820px}
.go{font-family:PP;font-weight:600;font-size:30px;color:var(--chip);margin-top:44px}
.ft{position:absolute;left:0;right:0;bottom:0;height:118px;background:#172033;padding:0 84px;display:flex;justify-content:space-between;align-items:center}
.ft .h{display:flex;align-items:center;gap:16px;font-family:PP;font-weight:700;font-size:30px;color:#FFFFFF}
.ft .h span{font-family:IN;font-weight:500;font-size:26px;color:#CBD5E1;margin-left:6px}
.ft .n{font-family:IN;font-weight:600;font-size:26px;color:#FBBF24}
.top{display:flex;align-items:center;gap:22px;position:relative}
.badge{min-width:84px;height:84px;padding:0 18px;border-radius:16px;background:var(--badge);color:var(--badgefg);font-family:PP;font-weight:800;font-size:38px;display:flex;align-items:center;justify-content:center}
h2{font-family:PP;font-weight:700;font-size:62px;line-height:1.15;letter-spacing:-1px;color:var(--ink)}
.body{font-family:IN;font-size:35px;line-height:1.5;color:var(--body);margin-top:30px}
.box{margin-top:42px;background:var(--box);border:2px solid var(--boxb);border-radius:22px;padding:34px 40px}
.box .l{font-family:IN;font-weight:600;font-size:25px;letter-spacing:1.5px;text-transform:uppercase;color:var(--boxl);margin-bottom:14px}
.box .t{font-family:IN;font-weight:500;font-size:33px;line-height:1.45;color:var(--ink)}
.mid h2+.it{margin-top:34px}
.it{display:flex;gap:22px;align-items:flex-start;background:var(--box);border:2px solid var(--boxb);border-radius:18px;padding:26px 30px;margin-top:18px}
.it b{flex:none;min-width:52px;height:52px;padding:0 10px;border-radius:12px;background:var(--badge);color:var(--badgefg);font-family:PP;font-weight:800;font-size:26px;display:flex;align-items:center;justify-content:center}
.it span{font-family:IN;font-weight:500;font-size:34px;line-height:1.38;color:var(--ink);padding-top:4px}
.note{font-family:IN;font-weight:500;font-size:27px;line-height:1.4;color:var(--body);margin-top:28px}
.btn{display:inline-block;background:#0C0C0C;color:#F97316;font-family:PP;font-weight:700;font-size:32px;padding:20px 34px;border-radius:14px;margin-top:30px}
"""

def slide_html(p):
    L = LANES[p["lane"]]
    vars_ = ";".join(f"--{k}:{v}" for k, v in L.items())
    t = p["type"]
    foot = (f'<div class="ft"><div class="h">{logo(54)}Primora<span>{HANDLE}</span></div>'
            f'<div class="n">{e(p.get("counter",""))}</div></div>')
    wm = '<div class="wmP">P</div>' if t == "cover" else ""
    if t == "cover":
        pill = f'<div class="pill">{e(p["pill"])}</div>' if p.get("pill") else ""
        sub = f'<div class="sub">{e(p["sub"])}</div>' if p.get("sub") else ""
        go = f'<div class="go">{e(p.get("go","geser →"))}</div>' if p.get("go", "geser →") else ""
        inner = f'{wm}<div class="chip">{e(p["chip"])}</div><div class="mid">{pill}<h1>{e(p["title"])}</h1>{sub}{go}</div>'
    elif t == "point":
        box = f'<div class="box"><div class="l">{e(p["box_label"])}</div><div class="t">{e(p["box"])}</div></div>' if p.get("box") else ""
        inner = (f'<div class="top"><div class="badge">{e(p["num"])}</div><div class="chip">{e(p["label"])}</div></div>'
                 f'<div class="mid" style="top:280px"><h2>{e(p["title"])}</h2><div class="body">{e(p["body"])}</div>{box}</div>')
    elif t in ("list", "sales"):
        items = "".join(f'<div class="it"><b>{e(k)}</b><span>{e(v)}</span></div>' for k, v in p["items"])
        pill = f'<div class="pill">{e(p["pill"])}</div>' if p.get("pill") else ""
        note = f'<div class="note">{e(p["note"])}</div>' if p.get("note") else ""
        cta = f'<div class="btn">{e(p["cta"])}</div>' if p.get("cta") else ""
        size = p.get("title_size", 60)
        inner = (f'<div class="chip">{e(p["chip"])}</div><div class="mid" style="top:{p.get("top",220)}px">{pill}'
                 f'<h2 style="font-size:{size}px">{e(p["title"])}</h2>{items}{note}{cta}</div>')
    else:
        raise ValueError(t)
    return (f'<html><head><meta charset="utf-8"><style>{CSS % {"f": FONTS}}</style></head>'
            f'<body><div class="s" style="{vars_}">{inner}{foot}</div></body></html>')

def main(spec, out):
    posts = json.loads(pathlib.Path(spec).read_text())
    out = pathlib.Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for p in posts:
            f = out / "tmp.html"; f.write_text(slide_html(p))
            pg.goto(f"file://{f}"); pg.wait_for_timeout(300)
            # cek teks keluar area (sebelum footer)
            over = pg.evaluate("""() => {const m=document.querySelector('.mid'); if(!m) return 0;
                const r=m.getBoundingClientRect(); return Math.round(r.bottom);}""")
            pg.screenshot(path=str(out / p["file"]))
            print("ok", p["file"], "bawah-konten", over, "(batas 1200)" + (" !! TERLALU PANJANG" if over > 1200 else ""))
        f.unlink(); b.close()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
