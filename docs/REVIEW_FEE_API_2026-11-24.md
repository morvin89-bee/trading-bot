# Review: fee aktual dari API Indodax — 2026-11-24

## Temuan

`indodax_api.my_trades` membuang field fee, dan `portfolio.sync_trades`
menulis `fee: 0` secara hardcoded. Akibatnya laporan P&L hanya bisa memberi
estimasi dari tarif metadata.

## Sumber yang diverifikasi

Dokumentasi resmi Indodax (`INDODAXCOM-API-DOCUMENTATION.pdf`):

- v2 `GET /api/v2/myTrades` mengembalikan `commission` (total fee termasuk
  pajak) dan `commissionAsset` (`idr` atau `usdt`);
- v1 `tradeHistory` mengembalikan `fee`; endpoint v1 diumumkan dihentikan
  per 7 April 2026, tetapi jalur lama tetap didukung bila masih menjawab.

## Perbaikan

- `_fee_idr()` di `indodax_api.py` mengambil `commission` hanya bila
  `commissionAsset == "idr"`, dan `fee` v1 hanya untuk pair `*_idr`.
  Aset non-IDR dikembalikan 0 — tidak dikonversi dengan harga rekaan.
- `_normalize_v1`/`_normalize_v2` kini menyertakan kunci `fee` (rupiah) dalam
  format baku; `my_trades` meneruskan `pair` ke normalisasi v1.
- `portfolio.sync_trades` meneruskan `t["fee"]` ke `portfolio_store`, bukan angka 0.

## Bukti RED → GREEN

- Sebelum perbaikan: 5 tes gagal (field `fee` tidak ada di keluaran
  normalisasi; `sync_trades` menyimpan 0).
- Sesudah perbaikan: **6 passed** untuk `tests/test_indodax_fee.py`;
  suite penuh **636 passed in 135.41s** (sebelumnya 630).
- `ruff check indodax_api.py portfolio.py tests/test_indodax_fee.py` bersih.

## Verifikasi terhadap API nyata

Panggilan **read-only** (tanpa kredensial dicetak, tanpa order, tanpa DB
ditulis):

```text
my_trades('btc_idr' / 'eth_idr' / 'sol_idr') -> 0 trade (jendela bawaan)
_v2_get('/api/v2/myTrades', symbol=btcidr,
        startTime=1793500000000, endTime=1794104800000) -> 1 trade
kunci baris: clientOrderId, commission, commissionAsset, isBuyer, isMaker,
             orderId, price, qty, quoteQty, symbol, time, tradeId
commission: 289 | commissionAsset: idr
```

Artinya `_fee_idr` akan menghasilkan fee = 289 rupiah untuk transaksi itu.
Kunci `commission`/`commissionAsset` sesuai dokumentasi.

## Yang belum diubah

- **5 baris `trades` lama di DB produksi tetap `fee = 0`.** Mengisi ulang
  mereka berarti menulis ke `portfolio.db` — dilarang oleh aturan proyek
  tanpa izin eksplisit. Jumlah baris tetap 5 dan snapshot tetap 41 sebelum
  dan sesudah pemeriksaan ini.
- `my_trades` belum menerima `startTime`/`endTime`; jendela bawaan
  mengembalikan kosong untuk akun ini. Backfill perlu dukungan rentang waktu
  dengan potongan maksimal 7 hari (batas API).

## DECISION FOR ME

1. Bolehkah saya menulis ke `portfolio.db` untuk backfill fee 5 transaksi
   lama? Ini satu-satunya cara laporan P&L historis menjadi akurat.
2. Apakah `my_trades` perlu ditambah parameter waktu agar backfill dan
   sinkronisasi historis bisa dijalankan? Perubahan ini menyentuh jalur
   pembacaan API, bukan jalur order, tetapi tetap perlu keputusan tertulis.
3. Konfirmasi bahwa `commission` (sudah termasuk pajak) adalah angka yang
   diinginkan, bukan komponen fee tanpa pajak.
