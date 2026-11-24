# Review: status go-live 2026-11-23 — 2026-11-24

## Ringkasan

Dokumen ini menyelaraskan dokumentasi dengan kondisi runtime. **Bot dalam mode
LIVE sejak 2026-11-23 07:55 WIB** (`v1_enabled=1`), bukan lagi mode bayangan.
Tidak ada kode, `.env`, `portfolio.db`, atau sakelar yang diubah oleh review
ini — hanya dokumen.

## Bukti yang diverifikasi

Sumber: `bot_state_audit`, `bot_state`, `v1_loop.log`, `errors.log`, dan
`python -m preflight` (read-only) yang dijalankan 2026-11-24.

| Waktu (WIB) | Peristiwa | Sumber |
|---|---|---|
| 2026-11-16 01:11:35 | `v1_enabled` 1→0, `shadow_day` 8→0 (`set_shadow_day`) | audit id 1–2 |
| 2026-11-17 09:05:08 | `shadow_day` 0→1 (tick pertama setelah reset) | audit id 3 |
| 2026-11-18 … 2026-11-22 | naik harian sampai 6 | audit id 4–8 |
| 2026-11-23 07:00:14 | `shadow_day` 6→7 — lantai `GO_LIVE_SHADOW_DAYS` tercapai | audit id 9 |
| 2026-11-23 07:55:08 | `v1_enabled` 0→1, sumber `aktifkan_live` | audit id 10 |
| 2026-11-23 07:55:47 | `Bot siap: polling Telegram aktif — eksekusi menyala — pantau dengan teliti.` | `v1_loop.log` |

`bot_state` saat ini: `v1_enabled=1`, `shadow_day=7`, `last_dca_date='2026-11'`,
`dca_status='confirmed'`, `denyut_ok_ts` 2026-11-23 22:58:36 WIB,
`galat_terakhir=None`. Preflight 2026-11-24:

```text
[OK] izin kunci: canTrade=True, canWithdraw=False (sakelar nyala)
[OK] izin kunci (bursa): cocok dengan deklarasi
[OK] mode: sakelar eksekusi NYALA (v1_enabled=1)
GO — semua pemeriksaan lolos
```

Preflight lolos berarti konfigurasi kunci dan sakelar **sejalan untuk live**;
itu bukan jaminan strategi menguntungkan. `canWithdraw=False` dan tetap
demikian.

## Yang TIDAK bisa diverifikasi dari berkas lokal

- Tidak ada catatan tertulis bahwa kotak-kotak `docs/GOLIVE_CHECKLIST.md`
  dicentang satu per satu tepat sebelum 23 Nov 07:55. Urutan audit dan lantai
  7 hari menunjukkan prosedur diikuti, tetapi ini bukan bukti centangan.
- Tidak ditemukan keluaran preflight yang tercatat tepat sebelum `aktifkan_live`.
- Tidak ada baris `trades` baru di DB lokal setelah 3 Nov 2026 (4 order API
  pada 3 Nov, 1 catatan `dca_db` lebih awal). Ini **bukan** bukti bahwa tidak
  ada order di bursa setelah go-live; cek riwayat akun Indodax bila perlu.
- Isi `.env` tidak dibaca dan tidak akan dicantumkan di sini.

## Dampak dan tindak lanjut

Karena bot sekarang live, temuan terbuka di `docs/REVIEW_PLAN.md` dengan
prioritas P1 menjadi lebih mendesak sebelum DCA bulan berikutnya (1 Des 2026):

- usulan pending hanya disimpan di memori — hilang saat restart;
- kegagalan kirim Telegram dapat menutup bulan DCA tanpa adanya order;
- `mark_confirmed` dipanggil sebelum hasil `on_answer` diketahui;
- jendela konfirmasi 24 jam vs toleransi geser harga 0,5% berpotensi
  membatalkan sebagian besar persetujuan terlambat;
- harga fallback cache sampai 24 jam;
- take-profit mengusulkan ulang tiap 24 jam dan SELL tidak di-clip ke
  `MAX_ORDER_IDR`.

Tidak ada perubahan kode yang dilakukan di review ini. Perbaikan temuan
tersebut butuh keputusan dan pengerjaan terpisah (test gagal dulu → perbaikan
minimal → suite penuh), sesuai konvensi `AGENTS.md`.

## Dokumen yang diselaraskan

- `AGENTS.md` — status operasional ditambahkan di bagian atas dan butir
  "Repo ini sudah pernah live" diperbarui.
- `README.md` — status live ditambahkan di pembuka dan bagian go-live.
- `docs/GOLIVE_CHECKLIST.md` — catatan penunjuk status, tanpa mengubah isi
  gerbang manusia.

## DECISION FOR ME

Status live saat ini **dibiarkan apa adanya** oleh review ini. Jika go-live
23 Nov ternyata tidak disengaja, jangan mengubah DB atau `.env` secara manual:
ikuti `docs/RUNBOOK_SAKELAR.md` §e1 / `docs/GOLIVE_CHECKLIST.md` §0 langkah 8
dan periksa order di bursa terlebih dahulu.
