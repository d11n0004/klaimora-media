# Mesin konten brand (Rapi HR, Ruang TU, Arsipa)

Turunan `_tools/primora/` (dibuat 18 Des 2026, chat Ruang Kontrol → dipegang chat Konten Organik).
Font memakai `_tools/primora/fonts/`, musik `_tools/musik/`.

- Carousel 1080×1350: `python3 _tools/brand/render_brand.py <rapihr|ruangtu|arsipa> spec.json out_dir`
  Spec & tipe slide sama persis dengan render_primora.py (lane edukasi/ceklis/pov/jualan; type cover/point/list/sales).
- Reels 9:16: `python3 _tools/brand/reels_brand.py <rapihr|ruangtu|arsipa> spec.json out.mp4`
  Spec sama dengan reels_primora.py, theme `gelap|terang`.
- Tema (warna, huruf logo, subjudul footer, disclaimer) di `tema.json`, sesuai `claude/parameter-bisnis.md` bagian 4.

Media hasil render TIDAK di-push ke repo: diunggah ke Asset Library Daekan toko Minov
(`create_asset_upload_url` + curl PUT) → `view_url` CDN dipakai di Sheet kolom H.
