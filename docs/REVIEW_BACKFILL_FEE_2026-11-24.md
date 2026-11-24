# Review: backfill fee historis — 2026-11-24

## Izin dan batas

Backfill ini dilakukan atas **izin eksplisit** pengguna untuk menulis
`portfolio.db`, hanya untuk langkah ini. Tidak ada order, tidak ada perubahan
`.env`, kode bot, atau sakelar live.

## Cadangan

Sebelum menulis, DB disalin ke:

```text
C:\Users\KakiTangan\Documents\bot-backup\portfolio_sebelum_backfill_fee_20261124_231013.db
```

MD5 sumber dan salinan sama (`a111d2f0ed55cf8bec4f874b4798879c`), dan skrip
apply memeriksa ulang kesamaan itu sebelum memulai transaksi.

## Sumber fee

Fee diambil dari `GET /api/v2/myTrades` (read-only) dengan jendela maksimal
7 hari. Pencocokan memakai `tradeId` yang sudah tersimpan di
`trades.external_id` (`<pair>:<tradeId>`, atau hanya `<tradeId>` untuk baris
`dca_db`). Hanya `commission` dengan `commissionAsset = "idr"` yang dipakai.

## Hasil

| id | pair | source | fee sebelum | fee sesudah |
|---|---|---|---|---|
| 1 | eth_idr | dca_db | 0 | 406 |
| 2 | eth_idr | api | 0 | 27 |
| 3 | sol_idr | api | 0 | 57 |
| 4 | btc_idr | api | 0 | 289 |
| 5 | eth_idr | api | 0 | 117 |

Total fee tercatat sekarang **Rp 896**. Kelima baris cocok; tidak ada yang dilewati.

## Pengaman penulisan

- `BEGIN IMMEDIATE`, satu transaksi untuk kelima baris;
- `UPDATE trades SET fee = ? WHERE id = ? AND fee = 0` — tidak menimpa fee
  yang sudah ada;
- roll back jika ada satu `rowcount != 1`;
- hanya kolom `fee` yang disentuh.

## Verifikasi sesudah

```text
integrity_check: ok
trades: 5 (tidak berubah)
snapshots: 41 (tidak berubah)
sum(fee): 896
```

Laporan `python -m pnl --db portfolio.db` kini menunjukkan
"Fee tercatat: Rp 896 (0 dari 5 trade belum tercatat)" dan tidak lagi
mencetak peringatan fee.

## Yang masih terbuka

- **Ketidaksesuaian qty ETH** antara snapshot (0,00335785) dan riwayat trades
  (0,00780305) belum diselesaikan; P&L berjalan masih sengaja tidak dihitung.
  Ini butuh keputusan tertulis (butir 2/3 di `REVIEW_FEE_API_2026-11-24.md`).
- `my_trades` belum menerima parameter waktu; backfill memanggil
  `_v2_get` langsung. Dukungan rentang waktu di `my_trades` belum diubah.
