# Review: koreksi setoran awal — 2026-11-24

## Izin dan pengaman

Atas izin eksplisit, nilai `deposits` id 1 dikoreksi. Sebelum menulis, DB
dicadangkan ke:

```text
C:\Users\KakiTangan\Documents\bot-backup\portfolio_sebelum_koreksi_deposit_20261126_135603.db
```

MD5 sumber dan cadangan sama. Penulisan memakai `BEGIN IMMEDIATE` dengan syarat
`WHERE id = 1 AND idr = 206000`; `rowcount` harus 1, kalau tidak, roll back.
**Hanya kolom `idr`** yang diubah — `ts` dan `note` dibiarkan.

## Perubahan

| id | sebelum | sesudah |
|---|---:|---:|
| 1 | 206.000 | 198.335 |
| 2 | 296.606 | 296.606 (tidak diubah) |

Total setoran sekarang **Rp 494.941**, sesuai dua deposit yang terverifikasi
di riwayat fiat Indodax (`orderNo 45544513` dan `45682426`).

## Verifikasi

```text
integrity_check : ok
deposits        : 2 baris, total 494.941
trades          : 6 (tidak berubah)
```

Laporan setelah koreksi (snapshot 25 Nov 15:26 WIB):

```text
Kontribusi                 : Rp 494.941
Nilai portofolio           : Rp 387.524
Hasil pasar (hitung ulang) : Rp -107.417
P&L terwujud               : Rp 4.857
P&L berjalan               : Rp -114.578
Kas dari setoran-order     : Rp 32.282
Kas di snapshot            : Rp 32.484
Selisih kas                : Rp 202
Identitas tertutup         : ya
```

`pnl.py` kini menghitung ulang `market_idr` dari setoran terkini, karena
kolom `market_idr` di snapshot lama masih memakai kontribusi Rp 502.606
dan memicu peringatan "basi". Baris-baris snapshot historis tidak diubah.

## Yang tersisa

Selisih kas **Rp 202** dibiarkan sebagai catatan terbuka. Nominalnya terlalu
kecil untuk diarbitrasi tanpa bukti, dan saya tidak akan mengarang transaksi
untuk menutupnya.

Tidak ada order, tidak ada perubahan `.env`, sakelar, atau jalur order.

## DECISION FOR ME

Tidak ada tindakan lanjutan yang disarankan untuk Rp 202. Jika kemudian kamu
menemukan bukti transaksinya, sampaikan angka dan tanggalnya; saya bisa
mencatatnya dengan cadangan DB terlebih dahulu.
