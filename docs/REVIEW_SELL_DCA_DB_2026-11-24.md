# Review: tambah baris jual ETH lama — 2026-11-24

## Izin dan pengaman

Atas izin eksplisit, satu baris `sell` ditambahkan ke `portfolio.db`.
Sebelum menulis, DB dicadangkan ke:

```text
C:\Users\KakiTangan\Documents\bot-backup\portfolio_sebelum_sell_dca_db_20261124_232927.db
```

MD5 cadangan sama dengan sumber. Skrip memeriksa `external_id` dulu
(duplikat = 0), lalu menulis dalam satu `BEGIN IMMEDIATE` dan commit.

## Baris yang ditambahkan

```text
id           : 8
pair         : eth_idr
side         : sell
price        : 44.850.000
qty          : 0,00454928
quote        : 204.035
fee          : 643
ts           : 1791733225
source       : api
external_id  : eth_idr:72057594149876262
```

Sumber: `GET /api/v2/myTrades`, tradeId `72057594149876262`, terverifikasi
read-only pada review `REVIEW_PNL_SALDO_2026-11-24.md`.

## Verifikasi sesudah

```text
integrity_check : ok
trades          : 6 (sebelumnya 5)
snapshots       : 41 (tidak berubah)
sum(fee)        : 1539 (sebelumnya 896)
```

Tidak ada kolom lain yang diubah; tidak ada order; `.env`, kode, dan sakelar
tidak disentuh.

## Laporan P&L sesudah

```text
Kontribusi                    : Rp 502.606
Nilai portofolio              : Rp 393.791
Hasil pasar (snapshot)        : Rp -108.815
P&L terwujud                  : Rp 4.857
P&L berjalan                  : Rp -108.311
Reward staking terinferensi   : eth_idr = 1,326e-05 koin
Fee tercatat                  : Rp 1.539
```

Pengaman qty kini lolos: saldo ETH `0,00335785` lebih besar dari
`buy − sell = 0,00325377`, dan selisih `0,00001326` ETH dibaca sebagai reward
staking berbiaya nol.

## Catatan rekonsiliasi yang belum selesai

`P&L terwujud + P&L berjalan = -103.454`, sedangkan `market_idr` snapshot
= `-108.815`. Selisihnya **Rp 5.361**. Penyebab yang perlu ditelusuri:

- `pnl_berjalan` hanya menjumlahkan nilai pasangan koin, bukan kas IDR;
- riwayat `trades` belum mencakup semua arus setoran/penarikan di luar bot
  (kontribusi snapshot Rp 502.606 tidak sama dengan total `quote` order).

Angka di atas jadi **bukan** pengganti laporan arus kas; lebih tepat dipakai
sebagai indikator, bukan angka final profit sebelum rekonsiliasi selesai.

## DECISION FOR ME

Perlu tinjauan terpisah untuk menyelaraskan `deposits`, `trades`, dan
`snapshots` agar `market_idr` benar-benar sama dengan `terwujud + berjalan`.
Saya belum mengubah apa pun untuk itu.
