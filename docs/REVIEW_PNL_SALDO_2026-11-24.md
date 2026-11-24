# Review: P&L memakai saldo bursa sebagai otoritas — 2026-11-24

## Temuan

Informasi pengguna: ETH mendapat reward staking setiap hari. Data snapshot
mengonfirmasi koin ETH naik terus (`0,0033545` pada 13 Nov → `0,00335785`
pada 24 Nov), tetapi `trades` tidak punya satu pun baris `side='reward'`.
Pemeriksaan qty lama di `pnl.py` karena itu menolak semua P&L berjalan.

Desain `portfolio.compute_holdings` sebenarnya sudah jelas: **saldo bursa
otoritatif untuk qty**, `trades` hanya dipakai untuk biaya; reward menambah
koin tanpa menambah biaya.

## Perbaikan

`pnl.py`:

- qty diambil dari `snapshots.breakdown_json`, bukan dari `trades`;
- kelebihan qty terhadap `buy − sell + reward_tercatat` dibaca sebagai
  **estimasi reward staking berbiaya nol**, dicantumkan di hasil dan peringatan;
- baris `side='reward'` yang sudah ada dikurangi supaya tidak dihitung dua kali;
- kekurangan qty tetap **fail closed**: P&L berjalan tidak dihitung, karena itu
  menandakan penjualan di luar catatan, bukan reward.

## Bukti RED → GREEN

- Tes baru `test_reward_staking_dibaca_dari_saldo_bukan_ditolak` gagal
  (`KeyError: reward_terinferensi`) sebelum implementasi.
- Satu ekspektasi disesuaikan: tidak ada kunci bila estimasi reward nol
  (tes memakai `.get(..., 0)`), bukan mengubah perilaku kode.
- Akhirnya **9 passed** untuk `tests/test_pnl.py`; suite penuh
  **638 passed in 135.92s** (sebelumnya 636).

## Temuan API terkait baris lama `dca_db`

Panggilan read-only ke `/api/v2/myTrades` untuk ETH mengembalikan dua transaksi
yang cocok dengan riwayat:

| tradeId | isBuyer | price | qty | quoteQty | commission |
|---|---|---|---|---|---|
| 72057594149797069 | true | 44.439.000 | 0,00445846 | 198.129 | 406 |
| 72057594149876262 | false | 44.850.000 | 0,00454928 | 204.035 | 643 |

Ini membuktikan baris `dca_db` di DB (id 1) **sudah dijual** di bursa, dengan
fee 643. Transaksi jual itu belum ada di tabel `trades`, sehingga `pnl.py`
masih benar menolak P&L berjalan untuk ETH:

```text
eth_idr: qty snapshot 0.00335785 tidak cocok dengan riwayat trades 0.00780305
```

## Yang tidak diubah

Tidak ada penulisan DB pada perubahan kode ini. Tidak ada order, tidak ada
perubahan `.env`, sakelar, atau jalur order. `pnl.py` tetap read-only.

## DECISION FOR ME

Bolehkah saya menambah **satu baris `sell`** ke `trades` untuk
`eth_idr:72057594149876262` (qty 0,00454928, price 44.850.000,
(quote 204.035, fee 643, ts 1791733225, source `api`) setelah mengambil
cadangan DB seperti sebelumnya? Tanpa baris itu, P&L berjalan ETH tidak bisa
dihitung dengan jujur.
