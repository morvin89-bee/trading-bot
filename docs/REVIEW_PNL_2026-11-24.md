# Review: laporan P&L bersih read-only — 2026-11-24

## Temuan

`trades.fee` tidak pernah diisi (`sync_trades` menulis `fee: 0`, dan normalisasi
`indodax_api` membuang field fee), sehingga tidak ada cara untuk mengetahui
P&L setelah biaya. Di sisi lain, `snapshots.market_idr` sudah menghitung
selisih nilai portofolio terhadap kontribusi, tetapi tidak bisa memisahkan
hasil yang sudah terealisasi dari yang belum.

## Perbaikan

Modul baru `pnl.py` dan CLI `python -m pnl --db portfolio.db`. Batas yang
disengaja:

- **read-only**: koneksi memakai `file:...?mode=ro`, tidak ada `INSERT/UPDATE`;
- tidak membuka jaringan dan tidak menyentuh jalur order;
- tidak mengarang fee: hanya memakai `fee_pct` dari cache metadata pair, dan
  selalu diberi label **estimasi**;
- basis rata-rata dipakai untuk P&L terwujud; fee beli menaikkan basis, fee
  jual mengurangi hasil;
- bila qty di snapshot tidak cocok dengan sisa qty di `trades`, P&L berjalan
  **tidak dihitung** — fail closed, bukan angka yang tampak meyakinkan.

## Bukti RED → GREEN

1. Sebelum implementasi: `ModuleNotFoundError: No module named 'pnl'`.
2. Setelah implementasi awal, `test_estimasi_fee...` gagal karena peringatan
   belum menyebut "belum tercatat" — teks peringatan diperbaiki.
3. `test_qty_snapshot_tidak_cocok...` gagal dengan hasil `-100.0`, padahal
   harus `None` — pengaman ketidaksesuaian qty ditambahkan.
4. Akhirnya: **7 passed** untuk `tests/test_pnl.py`, dan suite penuh
   **630 passed in 137.46s** (sebelumnya 623).

## Hasil pada `portfolio.db` produksi (dibaca saja)

```text
Kontribusi: Rp 502,606
Nilai portofolio: Rp 393,791
Hasil pasar (snapshot): Rp -108,815
P&L terwujud: Rp 0
P&L berjalan: tidak dihitung
Fee tercatat: Rp 0 (5 dari 5 trade belum tercatat)
Estimasi fee dari metadata: Rp 1,330
eth_idr: qty snapshot 0.00335785 tidak cocok dengan riwayat trades 0.00780305
```

Database tidak ditulis: jumlah `trades` tetap 5 dan `snapshots` tetap 41
sebelum dan sesudah CLI dijalankan.

## Risiko dan keterbatasan

- `fee_pct` metadata adalah tarif taker dari endpoint publik; apakah order
  aktualnya maker/taker dan apakah ada diskon volume tidak diverifikasi.
- Estimasi Rp 1.330 **bukan** fee aktual. Jangan dipakai sebagai angka final.
- Belum ada jual di DB, jadi P&L terwujud = 0 bukan berarti strategi tidak
  pernah merugi; kerugian ada di posisi terbuka.
- Baris `eth_idr` lama dengan `source='dca_db'` (0,00445846 ETH) tidak lagi
  tercermin di holdings snapshot. Sampai direkonsiliasi, P&L berjalan tidak
  bisa dihitung jujur.
- Modul tidak mengubah kebijakan order, ambang batas, atau sakelar.

## DECISION FOR ME

1. Apakah fee aktual bisa diambil dari respons bursa? `indodax_api.my_trades`
   saat ini membuang field fee; menambahnya perlu konfirmasi nama field yang
   benar dari dokumentasi/respons nyata Indodax.
2. Bagaimana memperlakukan baris lama `source='dca_db'` — ditandai sebagai
   historis, disesuaikan, atau dibiarkan? Saya tidak mengubah DB produksi.
3. Setelah butir 2 selesai, apakah snapshot atau `trades` yang menjadi
   otoritas untuk qty? Pilihan ini menentukan rumus P&L berjalan.
