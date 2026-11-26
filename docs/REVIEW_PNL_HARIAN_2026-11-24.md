# Review: P&L di snapshot Telegram harian — 2026-11-24

## Tujuan

Memberi deret waktu harian yang bisa dipakai untuk menilai apakah strategi
membaik, tanpa perlu menjalankan laporan manual setiap hari.

## Perubahan

`scheduler._summary(out, conn=None)` kini menerima koneksi DB opsional dan
menambahkan tiga baris dari `pnl.ringkasan(conn)` (read-only):

```text
P&L bersih (setelah fee): Rp -109.721
- pasar Rp -107.417 | terwujud Rp 4.857 | berjalan Rp -114.578
- fee Rp 1.539 | reward eth_idr=1.357e-05 | kas Rp 202
```

Keputusan format:

- baris P&L **tidak** diawali dua spasi, supaya tes lama yang menjumlahkan
  komposisi aset tidak ikut menjumlahkannya;
- `P&L bersih` = terwujud + pendapatan faucet + berjalan; `pasar` adalah
  hasil hitung ulang dari setoran;
- reward staking dan selisih kas hanya tampil bila tidak nol;
- baca P&L gagal = pesan tetap dikirim dengan catatan "P&L tidak tersedia",
  tidak menggagalkan snapshot.

`main()` meneruskan `conn` yang sudah ada. Tidak ada jalur order yang
disentuh; scheduler tetap hanya menulis satu baris snapshot seperti sedia.

## Bukti RED → GREEN

- Tes baru gagal karena `_summary` hanya menerima satu argumen.
- Ekspektasi angka diperbaiki: `Rp 100` adalah hasil pasar, sedangkan
  terwujud + berjalan = `Rp -10`; kedua angka kini ditampilkan.
- Akhirnya **5 passed** untuk `tests/test_scheduler.py`; suite penuh
  **646 passed in 137.30s** (sebelumnya 644).
- `ruff check scheduler.py tests/test_scheduler.py` bersih.

## Verifikasi manual (read-only)

Memanggil `_summary` dengan koneksi `mode=ro` menghasilkan tiga baris P&L
di atas memakai data DB saat ini. Tidak ada snapshot baru yang ditulis dan
tidak ada pesan Telegram yang dikirim dalam pemeriksaan ini.

## Risiko

- Angka "P&L bersih" tidak sama dengan "pasar" karena BCH tanpa basis dan
  selisih kas Rp 202 berada di luar komponen strategi. Keduanya sengaja
  ditampilkan berdampingan supaya bedanya terlihat.
- Reward staking masih berupa estimasi dari selisih qty snapshot, bukan
  baris `reward` yang tercatat.

## DECISION FOR ME

Tidak ada tindakan lanjutan yang diusulkan. Format ini bisa disesuaikan
kalau kamu ingin ringkasan yang lebih pendek.
