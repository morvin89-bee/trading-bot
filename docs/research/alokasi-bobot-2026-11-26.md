# Uji alokasi bobot DCA — 2026-11-26

## Sumber dan metode

Data historis Indodax IDR yang sama dengan riset sebelumnya: 2023, 2024,
2025, dan 2025-11-25 s.d. 2026-11-26. Setoran Rp 500.000/bulan, fee 0,2%,
eksekusi Close harian, TP sesuai aturan bot (+50%/+100%). Tidak ada spread,
slippage, pajak, staking, atau faucet dalam simulasi.

Empat alokasi diuji:

- **Saat ini**: BTC 275.000, ETH 125.000, SOL 50.000, kas 50.000.
- **Tanpa SOL**: BTC 275.000, ETH 175.000, kas 50.000.
- **Defensif**: BTC 200.000, ETH 100.000, kas 200.000.
- **Merata**: BTC 165.000, ETH 165.000, SOL 100.000, kas 70.000.

Semua nominal masih di bawah atap `MAX_ORDER_IDR` 275.000.

## Hasil (return / maks drawdown)

| Jendela | Saat ini | Tanpa SOL | Defensif | Merata |
|---|---:|---:|---:|---:|
| 2023 | +77,32% / −41,3% | +45,27% / −32,6% | +30,98% / −21,9% | +102,65% / −49,9% |
| 2024 | +38,81% / −54,7% | +37,29% / −56,8% | +26,07% / −37,2% | +31,56% / −56,4% |
| 2025 | −3,73% / −42,1% | −1,59% / −46,0% | −1,83% / −29,6% | −1,27% / −43,7% |
| 2025-11 → 2026-11 | −15,06% / −39,0% | −15,02% / −38,7% | −9,80% / −25,3% | −15,66% / −40,4% |

## Interpretasi

- **Defensif** paling konsisten menurunkan drawdown, tetapi memberi return
  jauh lebih rendah di tahun naik. Ini pilihan risiko, bukan peningkatan hasil.
- **Merata** menang di 2023 karena SOL kuat, tapi drawdown terdalam dan
  hasil terburuk di jendela terakhir — cocok untuk menaikkan eksposur, bukan
  untuk mengurangi risiko.
- **Tanpa SOL** hampir sama dengan alokasi saat ini; manfaatnya kecil dan
  tidak konsisten.
- Tidak ada alokasi yang dominan di keempat jendela.

## Catatan mengenai walk-forward

Dokumen `dca-walk-forward-2026-11-26.md` (17 jendela bergeser) menyimpulkan
bahwa aturan TP +50%/+100% punya rata-rata dan median tertinggi di antara
variasi TP, dan ambang lebih rendah hanya menang di 4/17 jendela. Itu
memperkuat rekomendasi untuk tidak mengubah ambang TP.

## Rekomendasi

Pertahankan konfigurasi saat ini. Kumpulkan dulu data P&L harian dari akun
nyata. Jangan tambah modal sebelum ada bukti bahwa hasil bersih konsisten
lebih baik dari benchmark.

## DECISION FOR ME

Pilihan ada di tangan pemilik: bertahan, mengurangi eksposur (defensif), atau
mengubah ambang TP dengan risiko yang sudah dijelaskan. Semua perubahan
merupakan keputusan desain baru: dicatat, test-first, dan tidak dijalankan
pada bot live tanpa izin restart.

Riset ini **tidak mengubah kode bot**.
