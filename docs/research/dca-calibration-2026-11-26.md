# Kalibrasi DCA — data Indodax IDR, 2026-11-26

## Status prasyarat

Skill `dca-calibration-research` mensyaratkan MCP `trading-skills` **jika
terpasang**. MCP itu tidak tersedia di sesi ini, jadi riset **tidak** dijalankan
lewat MCP dan tidak ada angka yang diambil dari sana. Saya memakai endpoint
publik Indodax dan menghitung semuanya dari data yang benar-benar diunduh.

Hasil ini **hanya dokumen**. Tidak ada modul bot yang mengimpornya.

## Sumber dan getData

- Endpoint: `GET https://indodax.com/tradingview/history_v2`
- Parameter: `symbol=BTCIDR|ETHIDR|SOLIDR`, `tf=1D`, rentang 366 hari
- Diambil: 2026-11-26 07:57 UTC
- Periode bersama: **2025-11-25 s.d. 2026-11-26**, **367 baris harian**
- Ini **pasangan IDR asli**, bukan proxy USD seperti yang diperingatkan skill.

## Metrik pasar (penutupan harian)

| Aset | Std harian | Std tahunan | Maks drawdown | Return periode |
|---|---:|---:|---:|---:|
| BTC/IDR | 2,17% | 41,39% | −35,63% | −23,69% |
| ETH/IDR | 3,01% | 57,57% | −50,05% | −37,01% |
| SOL/IDR | 3,06% | 58,52% | −54,31% | −43,82% |

Korelasi return harian: BTC–ETH **0,898**, BTC–SOL **0,863**, ETH–SOL **0,868**.
Ketiganya bergerak hampir searah, jadi pembagian bobot di antara mereka
memberi diversifikasi yang sangat lemah.

## Backtest DCA + take-profit

Asumsi (sengaja disederhanakan dan dicantumkan):

- setoran Rp 500.000 pada hari trading pertama tiap bulan (13 bulan → total
  **Rp 6.500.000**);
- alokasi BTC 275.000, ETH 125.000, SOL 50.000, sisa 50.000 tetap kas;
- fee 0,2% per transaksi (dari `pair_meta.fee_pct`);
- eksekusi pada **Close harian**, tanpa spread dan tanpa slippage;
- aturan bot: jual 25% saat +50% dari harga rata-rata, lalu 25% dari sisa
  saat +100%;
- drawdown dihitung dari rasio nilai portofolio terhadap setoran
  terkumpul, bukan dari nilai absolut yang terpengaruh setoran baru.

| Skenario | Nilai akhir | P&L | Return | Maks DD | TP terpicu |
|---|---:|---:|---:|---:|---:|
| DCA + TP sesuai bot | Rp 5.521.290 | −Rp 978.710 | −15,06% | −38,97% | 0 |
| Buy-and-hold (tanpa TP) | Rp 5.521.290 | −Rp 978.710 | −15,06% | −38,97% | 0 |
| Hipotesis TP +10%/+20% | Rp 6.046.227 | −Rp 453.773 | −6,98% | −30,38% | 6 |

**Temuan utama:** dalam jendela satu tahun yang bearish ini, aturan TP bot
**tidak pernah terpicu** — harga tidak pernah mencapai +50% dari basis.
Strategi yang berjalan efektifnya sama dengan buy-and-hold. Skenario hipotetis
dengan ambang lebih rendah mengurangi kerugian, tetapi itu **bukan rekomendasi
mengubah parameter**: dalam pasar naik, TP cepat bisa justru mengurangi hasil.

## Keterbatasan yang wajib diingat

- Satu jendela waktu saja, dan kondisinya bearish. Tidak bisa digeneralisasi.
- Close harian bukan harga tick yang dipakai bot; bot juga punya gerbang
  spread yang bisa membatalkan order.
- Fee 0,2% diasumsikan konstan; spread, slippage, dan pajak tidak dimasukkan,
  jadi hasil nyata bisa lebih buruk.
- Reward staking ETH dan BCH faucet tidak termasuk dalam price series;
  keduanya kecil dibanding total setoran.
- DCA di simulasi selalu jalan; bot nyata bisa melewati bulan bila gerbang
  saldo/izin menolak.

## Kesimpulan untuk keputusan

Data ini **tidak mendukung penambahan modal**. Ia menunjukkan tiga hal:
volatilitas tinggi, korelasi antar aset terlalu rapat untuk disebut
diversifikasi, dan aturan TP saat ini tidak memberi kontribusi apa pun dalam
tahun terakhir. Sebelum mengubah ambang TP atau menambah setoran, perlu
diuji beberapa jendela waktu (bullish, sideways, bearish) dan biaya riil.

## DECISION FOR ME

1. Apakah ambang TP +50%/+100% mau diuji lebih lanjut dengan beberapa
   jendela historis, atau dibiarkan sebagai keputusan desain yang sudah ada?
2. Bila mau diubah, itu perubahan parameter strategi dan harus dicatat
   sebagai keputusan baru — tidak boleh disisipkan lewat perbaikan bug.
3. Riset lanjutan membutuhkan izin untuk mengunduh data historis tambahan;
   saya tidak akan mengarang angka untuk periode yang belum diunduh.
