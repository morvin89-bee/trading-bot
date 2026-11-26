# Review: penelusuran selisih kas ke bursa — 2026-11-24

## Akses yang dipakai

Read-only, memakai kunci API yang sudah ada (v2). Tidak ada kredensial yang
dicetak, tidak ada order, tidak ada penulisan DB.

- Endpoint: `GET /api/v2/fiat/orders`
- Parameter: `transactionType` (`0` deposit, `1` penarikan), `beginTime`,
  `endTime`, `limit` — sesuai dokumentasi resmi Indodax; batas rentang 30 hari.
- Jalur v1 `transHistory` ditolak: `Access denied for this API key version`,
  jadi tidak dipakai.

## Hasil penelusuran

Rentang yang dicakup: sekitar 29 Mei sampai 24 Nov 2026, per potongan 30 hari.

| Tanggal (WIB) | orderNo | amount | totalFee | status |
|---|---|---:|---:|---|
| 2026-10-10 | 45544513 | 198.335 | 1.665 | success |
| 2026-10-22 | 45682426 | 296.606 | 1.665 | success |

Penarikan IDR (`transactionType=1`): **tidak ada** di semua rentang.

Tabel `deposits` di DB:

| id | idr | tanggal | catatan |
|---|---:|---|---|
| 1 | 206.000 | 2026-10-01 | modal awal |
| 2 | 296.606 | 2026-10-22 | topup bursa |

Baris ke-2 cocok persis dengan bursa. **Baris pertama tidak ditemukan** dalam
riwayat fiat bursa; yang ada justru deposit 198.335 pada 10 Okt, enam hari
setelah tanggal yang tercatat.

## Simulasi koreksi (tanpa menulis DB)

Arus order: beli + fee = 666.051; jual − fee = 203.392; bersih keluar = 462.659.
Kas aktual di snapshot terakhir = 32.484.

| Asumsi deposit | Kas terhitung | Kas aktual | Selisih |
|---|---:|---:|---:|
| 502.606 (sekarang) | 39.947 | 32.484 | −7.463 |
| 494.941 (198.335 + 296.606) | 32.282 | 32.484 | +202 |

Selisih deposit = 206.000 − 198.335 = **7.665**. Mengganti angka itu
mengecilkan selisih kas dari −7.463 menjadi **+202**.

## Kesimpulan

Bukti kuat menunjukkan setoran awal yang benar adalah **198.335**, bukan
206.000. Sisa **+202** kecil dan belum bisa dijelaskan dari data yang ada;
bisa jadi saldo awal kecil atau pembulatan. Saya tidak mengarang transaksi
untuk menutupnya.

## DECISION FOR ME

Bolehkah saya mengoreksi `deposits` id 1 dari 206.000 menjadi 198.335, dengan
catatan `orderNo 45544513 / riwayat fiat Indodax 2026-10-10`, setelah
membuat cadangan DB? Ini akan menyisakan selisih kas +202 yang saya sarankan
dibiarkan sebagai catatan terbuka, bukan ditambal dengan angka rekaan.
