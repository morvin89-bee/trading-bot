# Walk-forward DCA — ambang take-profit, 2026-11-26

## Tujuan

Menguji apakah keputusan mengubah ambang take-profit didukung oleh lebih dari
sekadar empat tahun kalender. Kali ini pakai **17 jendela 12 bulan yang
bergeser 90 hari**, dari periode bersama 2021-11-11 s.d. 2026-11-26.

## Sumber dan metode

- Sumber: `GET https://indodax.com/tradingview/history_v2`, `tf=1D`,
  pasangan `BTCIDR`, `ETHIDR`, `SOLIDR` (IDR asli).
- Data diunduh 2026-11-26 UTC; periode bersama 1.842 hari (SOL baru listing
  11 Nov 2021, jadi sebelum itu tidak dipakai).
- Jendela: 365 hari, langkah 90 hari → 17 jendela yang **saling tumpang
  tindih**. Ini bukan 17 sampel independen.
- Setoran Rp 500.000/bulan; alokasi BTC 55%, ETH 25%, SOL 10%, kas 10%.
- Fee 0,2%, eksekusi pada Close harian, tanpa spread/slippage/pajak.
- Aturan TP: jual 25% saat harga menyentuh ambang pertama dari harga rata-rata,
  lalu 25% dari sisa di ambang kedua.

## Ringkasan 17 jendela

| Skenario | Rata-rata | Median | Terburuk | Terbaik | Rata-rata max DD | Menang vs bot |
|---|---:|---:|---:|---:|---:|---:|
| Bot +50%/+100% | **+19,55%** | **+19,44%** | −36,77% | +75,41% | −46,66% | — |
| +20%/+40% | +17,45% | +17,65% | −36,77% | +65,41% | −43,70% | 4/17 |
| +10%/+20% | +17,36% | +15,69% | −36,77% | +71,06% | −43,43% | 4/17 |
| Buy-and-hold | +21,78% | +19,44% | −36,77% | +90,58% | −51,25% | 8/17 |

## Interpretasi

- **Aturan bot saat ini memiliki return rata-rata dan median tertinggi di
  antara variasi TP**, dengan drawdown lebih ringan daripada buy-and-hold.
- Ambang lebih rendah memang mengurangi drawdown rata-rata sekitar 3 poin
  persentase, tetapi menurunkan return rata-rata sekitar 2 poin dan hanya
  mengalahkan aturan bot di **4 dari 17 jendela**.
- Buy-and-hold punya return rata-rata tertinggi, tetapi drawdown terdalam
  dan hanya menang di 8/17 jendela — tidak konsisten pula.
- Tidak ada ambang yang dominan. Perubahan +10/20 atau +20/40 lebih berupa
  preferensi terhadap drawdown yang lebih rendah, bukan peningkatan hasil
  yang terbukti.

## Kesimpulan

Bukti walk-forward **tidak mendukung perubahan ambang TP**. Saya tetap
menyarankan **+50%/+100%**, tidak menambah modal, dan menggunakan laporan P&L
harian untuk mengumpulkan bukti dari akun nyata sebelum keputusan berikutnya.

## Keterbatasan

- Jendela tumpang tindih; efektifnya bukan 17 percobaan independen.
- Satu rentang harga dengan episode bearish panjang di akhir; tidak ada
  uji pada siklus bull besar sebelum 2021.
- Close harian bukan harga tick bot; gerbang spread, slippage, dan pajak
  tidak dimodelkan.
- Reward staking ETH dan BCH faucet tidak masuk price series.
- Alokasi dan setoran diasumsikan konstan; bot nyata bisa melewati bulan.

## DECISION FOR ME

1. Pertahankan +50%/+100% (rekomendasi saya), atau
2. Ubah ke +20%/+40% karena prioritasi drawdown lebih rendah, atau
3. Ubah ke +10%/+20% dengan risiko return lebih rendah.

Apa pun pilihannya, itu keputusan desain baru: harus dicatat, diuji dengan
test-first, dan tidak dijalankan pada bot live sampai ada izin restart.
Riset ini sendiri **tidak mengubah kode bot**.
