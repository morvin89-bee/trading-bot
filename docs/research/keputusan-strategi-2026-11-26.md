# Keputusan strategi — 2026-11-26

## Keputusan pemilik

**Pertahankan strategi yang berjalan saat ini.** Tidak ada perubahan parameter,
alokasi, ambang take-profit, atau setoran bulanan.

Konfigurasi yang dipertahankan:

- DCA Rp 500.000/bulan; BTC 55%, ETH 25%, SOL 10%, kas 10%;
- take-profit 25% di +50% dari harga rata-rata, lalu 25% dari sisa di +100%;
- atap order Rp 275.000 per transaksi;
- BCH tetap di luar target dan tidak pernah dijual bot;
- reward staking tetap diperlakukan berbiaya nol dan dilaporkan terpisah;
- bot tetap dalam mode live seperti kondisi sekarang, tanpa restart.

## Dasar keputusan

1. Riset walk-forward 17 jendela 12 bulan (`dca-walk-forward-2026-11-26.md`):
   ambang +50%/+100% memiliki rata-rata dan median return tertinggi di antara
   variasi TP; +10%/+20% hanya menang di 4/17 jendela.
2. Riset multi-jendela empat tahun kalender
   (`dca-multi-window-2026-11-26.md`): tidak ada ambang yang dominan; TP cepat
   membantu di tahun turun tetapi memotong keuntungan di tahun naik.
3. Uji empat alokasi (`alokasi-bobot-2026-11-26.md`): alokasi defensif
   menurunkan drawdown, tetapi mengorbankan return di pasar naik; tidak ada
   bobot yang lebih baik di semua jendela.
4. Data akun nyata masih terbatas dan sedang dikumpulkan lewat baris P&L
   harian yang baru ditambahkan ke snapshot Telegram.

## Konsekuensi

- **Tidak ada kode bot yang diubah.** Tidak ada test-first yang diperlukan,
  tidak ada restart, tidak ada izin order baru.
- **Tidak ada penambahan modal** sampai ada bukti konsisten dari akun nyata.
- Evaluasi ulang direncanakan setelah beberapa bulan data harian terkumpul;
  kriteria pembanding: P&L bersih akun nyata versus buy-and-hold dan versus
  performa strategi itu sendiri pada periode sebelumnya.
- Jika kemudian ada keinginan mengubah parameter, itu adalah keputusan desain baru:
  harus dicatat di dokumen terpisah, diuji dengan test-first, dan tidak
  dijalankan pada bot live tanpa izin restart.

## Status

Keputusan ini **final untuk saat ini**. Semua riset terkait sudah disimpan di
`docs/research/` dan tidak diimpor oleh kode bot.
