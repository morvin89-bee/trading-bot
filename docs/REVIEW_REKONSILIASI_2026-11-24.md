# Review: rekonsiliasi arus kas — 2026-11-24

## Tujuan

Menjelaskan mengapa `market_idr` snapshot tidak sama dengan
`P&L terwujud + P&L berjalan`, tanpa mengarang transaksi dan tanpa menulis DB.

## Identitas yang diverifikasi

```text
market_idr = terwujud + berjalan + koin_tanpa_basis
             + kas_snapshot - kas_dari_setoran_order
```

Nilai akhir (snapshot 24 Nov 21:00 WIB):

| Komponen | Nilai (Rp) |
|---|---:|
| P&L terwujud | 4.857 |
| P&L berjalan | −108.311 |
| Koin tanpa basis (BCH) | 2.102 |
| Kas di snapshot | 32.484 |
| Kas dari setoran − order | 39.947 |
| **Hasil hitungan** | **−108.815** |
| `market_idr` snapshot | **−108.815** |

Identitas **tertutup** (selisih 0). Jadi tidak ada komponen P&L yang hilang;
yang tersisa hanyalah selisih kas.

## Selisih kas

```text
kas dari setoran-order : 39.947
kas di snapshot        : 32.484
selisih                : -7.463
```

Penelusuran 41 snapshot menunjukkan selisih **−7.463 sudah ada sejak snapshot
paling awal (31 Okt 2026 12:09)** dan konstan sampai hari ini. Artinya ini
bukan kebocoran baru dari order bot, melainkan perbedaan modal/catatan sejak
awal pencatatan: `deposits` berjumlah Rp 502.606, sedangkan kas aktual saat
itu Rp 500.000.

Saya tidak menambahkan setoran, penarikan, atau transaksi apa pun untuk
"menambal" angka ini. Itu butuh penjelasan dari pemilik akun.

## Perubahan kode

`pnl.py` kini membaca `deposits`, menghitung komponen di atas, menampilkan
blok **Rekonsiliasi**, dan memberi peringatan bila selisih kas tidak nol.
Modul tetap read-only.

## Bukti RED → GREEN

- Tes rekonsiliasi baru gagal karena `ringkasan_dari_data` belum menerima
  `deposits`.
- Setelah implementasi, muncul bug: kunci breakdown kas adalah `"IDR"`, bukan
  `None`, sehingga Rp 32.484 ikut terhitung sebagai koin tanpa basis. Filter
  diperbaiki.
- Akhirnya **11 passed** untuk `tests/test_pnl.py`; suite penuh
  **640 passed in 136.45s** (sebelumnya 638).

## Yang tidak diubah

Tidak ada penulisan DB; tidak ada order; `.env`, sakelar, dan jalur order
tidak disentuh.

## DECISION FOR ME

Apakah selisih Rp 7.463 berasal dari:

1. setoran awal yang tercatat lebih besar dari saldo yang benar-benar masuk,
2. penarikan/transfer keluar yang belum dicatat, atau
3. transaksi lama lain di luar bot?

Setelah kamu menentukan, saya bisa mengoreksi `deposits` atau menambah catatan
penarikan — tetapi itu memerlukan izin menulis DB yang terpisah.
