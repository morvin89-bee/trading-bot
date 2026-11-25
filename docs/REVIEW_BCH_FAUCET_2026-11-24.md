# Review: BCH dari faucet — 2026-11-24

## Temuan

Pemilik menyatakan BCH (`0,000583`) berasal dari **faucet**, bukan pembelian.
Data mendukung: kuantitas konstan di 41 snapshot sejak 14 Okt, nol baris
`trades` untuk `bch_idr`, tidak ada cost basis. Saldo bursa `free = 0,000583`
(seluruhnya bisa dijual manual), harga publik Rp 3.587.000 (≈ Rp 2.091).

BCH sudah sengaja berada di luar `DEFAULT_TARGET` sejak keputusan 15 Nov
(`docs/REVIEW_2026-11-15.md`): bot tidak pernah menjual atau membelinya.

## Rekomendasi dan keputusan

1. **Jangan masukkan BCH ke target strategi.** Tidak ada thesis investasi;
   menambah bobot akan mengubah perilaku bot tanpa alasan.
2. **Bila dipegang, perlakukan sebagai koin tanpa biaya.** Nilainya kecil
   (~0,5% portofolio) dan tidak memengaruhi keputusan order.
3. **Bila dijual manual, hasilnya adalah pendapatan di luar P&L strategi**,
   bukan keuntungan DCA. Ini menjaga angka performa strategi tetap jujur.

## Perubahan kode

`pnl.py` kini punya konstanta bernama `KOIN_FAUCET = {"bch_idr"}` dengan
catatan bahwa mengubahnya perlu keputusan tertulis. Jual tanpa riwayat beli
pada pair itu dihitung sebagai `pendapatan_nol_basis` (hasil dikurangi fee).
Pair lain yang kehilangan riwayat beli tetap ditolak seperti sebelumnya —
jalur ini tidak dipakai untuk menyelamatkan data yang hilang.

Identitas rekonsiliasi diperpanjang menjadi:

```text
market = terwujud + pendapatan_faucet + berjalan + koin_tanpa_basis
         + kas_snapshot - kas_dari_setoran_order
```

Laporan menampilkan baris "Pendapatan koin faucet (di luar strategi)" hanya
bila ada, dan peringatan bahwa angkanya terpisah dari P&L strategi.

## Bukti RED → GREEN

- Tiga tes baru gagal karena field `pendapatan_nol_basis` belum ada.
- Sesudah implementasi: **14 passed** untuk `tests/test_pnl.py`,
  suite penuh **643 passed in 139.16s** (sebelumnya 640).
- Laporan pada DB saat ini tidak berubah: tidak ada penjualan BCH, jadi
  pendapatan faucet masih 0 dan BCH tetap di "koin tanpa basis" Rp 2.102.

## Yang tidak diubah

Tidak ada penulisan DB, tidak ada order, tidak ada perubahan `.env`,
sakelar, atau jalur order. BCH tetap di luar `DEFAULT_TARGET`.

## DECISION FOR ME

Jika pemilik menjual BCH manual di Indodax, `sync_trades` akan mencatatnya
otomatis (termasuk fee), dan laporan akan memasukkan hasil bersihnya ke
pendapatan faucet. Bot TIDAK akan menjualnya. Mengubah `KOIN_FAUCET` atau
memasukkan BCH ke target memerlukan keputusan tertulis terpisah.
