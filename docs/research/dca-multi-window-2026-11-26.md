# Kalibrasi DCA — uji multi-jendela, 2026-11-26

## Tujuan

Menguji apakah ambang take-profit +50%/+100% lebih baik atau lebih buruk
dibanding alternatif di kondisi pasar yang berbeda, sebelum memutuskan
perubahan parameter.

## Data dan asumsi

- Sumber sama dengan riset pertama: `GET /tradingview/history_v2` Indodax,
  harian (`tf=1D`), pasangan IDR asli BTC/ETH/SOL.
- Jendela: 2023, 2024, 2025, serta 2025-11-25 s.d. 2026-11-26 (riset pertama).
- Setoran Rp 500.000/bulan, alokasi 55/25/10% + 10% kas, fee 0,2%.
- Eksekusi pada Close harian; tanpa spread, slippage, pajak, staking, atau
  faucet. Hasilnya **hipotetis**, bukan performa akun nyata.

## Hasil return dan frekuensi TP

| Jendela | Hari | Bot +50/100 | TP | +10/20 | TP | +20/40 | TP | Buy & hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 365 | +77,32% | 3 | +75,11% | 6 | +73,36% | 5 | +81,81% |
| 2024 | 366 | +38,81% | 3 | +34,99% | 6 | +35,85% | 6 | +40,44% |
| 2025 | 365 | −3,73% | 2 | −4,23% | 6 | −2,54% | 5 | −6,13% |
| 2025-11 → 2026-11 | 367 | −15,06% | 0 | −6,98% | 6 | belum diuji | — | −15,06% |

## Maks drawdown (rasio terhadap setoran terkumpul)

| Jendela | Bot +50/100 | +10/20 | +20/40 | Buy & hold |
|---|---:|---:|---:|---:|
| 2023 | −41,31% | −33,34% | −37,04% | −43,95% |
| 2024 | −54,70% | −45,66% | −47,37% | −58,56% |
| 2025 | −42,10% | −36,91% | −35,63% | −47,19% |

Korelasi return harian antar pasangan: 2023 **0,57–0,79**, 2024 **0,65–0,76**,
2025 **0,77**. Masih tinggi, tetapi tidak setinggi jendela terakhir (0,86–0,90).

## Interpretasi

- **Di tahun naik (2023, 2024), buy-and-hold menang.** Ambang TP apa pun
  memotong keuntungan karena koin dijual terlalu awal.
- **Di tahun turun/datar, TP lebih rendah mengurangi kerugian.** Di jendela
  terakhir, +10/20 memotong rugi dari −15,06% menjadi −6,98% dan menurunkan
  drawdown; di 2025 perbaikannya kecil dan +20/40 justru paling ringan.
- **Tidak ada ambang yang menang di semua jendela.** +50/100 adalah titik
  tengah: tidak memotong banyak di bull market, tapi juga hampir tidak
  melindungi di bear market.
- Ini menjelaskan mengapa aturan +50/+100 bisa terlihat "tidak berguna"
  baru-baru ini: dalam satu tahun terakhir harga tidak pernah menyentuh +50%.

## Rekomendasi

Saya **tidak menyarankan mengubah ambang TP** berdasarkan empat jendela ini.
Perubahan +10/20 hanya menguntungkan bila kita yakin pasar akan turun atau
datar; itu prediksi arah pasar, bukan kalibrasi parametrik yang andal.
Keputusan yang lebih aman: pertahankan desain, kumpulkan data harian dari
laporan P&L yang baru, dan evaluasi lagi setelah ada cukup periode.

**Tetap tidak ada dasar untuk menambah modal.**

## Keterbatasan

Empat jendela satu tahun dengan asumsi Close harian; belum ada uji dengan
biaya riil (spread/slippage), gerbang spread bot, atau eksekusi intraday.
Jendela 2025 dan 2025-11→2026-11 tumpang tindih sebagian, jadi tidak bisa
dihitung sebagai sampel independen.

## DECISION FOR ME

1. Pertahankan +50/100 (rekomendasi saya), atau
2. Uji ambang lain dengan jendela yang lebih panjang/moving-window sebelum
   memutuskan, atau
3. Terima risiko dan ubah parameter sebagai keputusan desain baru.

Tidak ada kode bot yang diubah oleh riset ini.
