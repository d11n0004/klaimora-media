# _tools — mesin produksi konten IG Klaimora

- `render_konten_ig.py spec.json out_dir` → PNG 1080×1350 per slide (6 jalur warna: edukasi, verifikator, kuis, pov, kamus, jualan; tipe slide: cover, point, quiz, sales). Contoh spec: `contoh-batch-w1.json`. Untuk slide jualan, field `"mockup":"mockup-koding.png"` (path relatif ke folder ini).
- `reels_pov.py spec.json out.mp4` → Reels 9:16 teks animasi + musik original buatan Claude (bebas hak cipta). Pilih lewat field `"music"` di spec: `kalem` (default, tips/edukasi, 21 dtk), `upbeat` (mitos vs fakta, POV ringan), `tegang` (kuis kilat, detak jam), `lofi` (rekap, POV cerita) — 32 dtk, semua ±-14 LUFS. Rotasi: Reels dalam satu minggu jangan pakai musik yang sama berurutan. Generator: `musik/buat_musik.py`. Contoh: `contoh-reels-spec.json`, `contoh-reels-w2/`.
- Font OFL di `fonts/`. Butuh playwright + google-chrome + ffmpeg.
- Instagram API hanya menerima JPEG: konversi PNG → JPEG (quality 92) sebelum push.
- Link publik untuk Make/IG: `https://cdn.jsdelivr.net/gh/d11n0004/klaimora-media@main/<folder>/<file>`.
