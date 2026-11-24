# AGENTS.md — bot DCA Indodax

Bot semi-otomatis (Python 3.11+, Windows, SQLite, persetujuan Telegram) dengan
mode bayangan sebagai bawaan: tidak ada order tanpa tombol Setuju. Tujuan kerja:
perbaiki cacat yang terbukti dan keraskan pengaman **tanpa** melemahkan satu pun
sifat keselamatan.

> **Status operasional (24 Nov 2026): LIVE** sejak 23 Nov 2026 07:55 WIB.
> Lihat bagian "Operasional" dan `docs/REVIEW_GOLIVE_2026-11-23.md`.

## Aturan keras

- Jangan pernah menyalakan `v1_enabled`/`aktifkan_live`, mengubah `.env`,
  menulis ke `portfolio.db` (salinan cadangan boleh), atau mengirim/mensimulasi
  order ke bursa.
- Fail closed. Tidak boleh ada jalur order baru yang melewati: persetujuan
  Telegram → cek mode bayangan → `safeguards.gates` → gerbang spread →
  `permissions_ok` → idempotensi `client_order_id`.
- Jangan mengubah keputusan desain eksplisit secara diam-diam (mis. "DCA: satu
  percobaan per bulan", 2026-10-17). Bila terpaksa: konstanta bernama + catat di
  bagian "DECISIONS FOR ME" pada laporan review.
- Kerjakan di branch baru, satu commit per temuan.

## Perintah

```powershell
python -m pytest -q                  # suite penuh, ±620 tes, ~2m20s
python -m pytest tests/test_x.py -q  # satu berkas
python -m pytest tests/scenarios -q  # replay lintas hari (jam disuntikkan)
ruff check .                         # satu-satunya lint (F + E9 saja)
python -m preflight                  # GO/NO-GO read-only, target live
python -m preflight --target bayangan
python main_loop.py                  # bot manual; --siklus N untuk uji singkat
python scheduler.py --telegram       # snapshot harian, tidak pernah order
```

- Bila pytest gagal membuat folder sementara, tambahkan
  `--basetemp=C:\Users\KakiTangan\AppData\Local\Temp\opencode\ptX`.
- `python main_loop.py` menolak start bila bot sudah berjalan (kunci instance
  tunggal, satu konsumen `getUpdates`) — matikan task dulu. Pemeriksaan itu
  berjalan sebelum argparse, jadi `--help` pun ikut ditolak.
- Tes tidak boleh membuka jaringan: `conftest.py` di root memblokir socket/urllib
  dan melempar `BaseException`. Suntikkan `fetch`/`send`/`transport`/`verdict`.
- Waktu selalu parameter (`now=`); jangan `time.time()` di logika baru.

## Peta arsitektur (tidak terbaca dari nama berkas)

- `main_loop.py` — loop + Telegram + pemilik `conn`. `tick_cycle` memutuskan
  `dca_enabled`/`dca_lewati` per siklus, lalu memanggil `engine.tick`.
- `engine.py` — `collect_actions` (take-profit → DCA → reserve buy; DCA mengklaim
  pasangan lebih dulu) dan `tick`/`on_answer` (gerbang + kirim). Nama aturan
  dititipkan lewat `_catat_asal`, bukan dibaca dari teks alasan.
- `rules.py` — logika murni dan **tidak boleh mengimpor `safeguards`** (impor
  melingkar); `max_order` disuntikkan pemanggil.
- `safeguards.gates` — daya beli per jenis aturan: BUY biasa `free - reserve`,
  BUY dengan `rule == "reserve_buy"` `(free - reserve) + 0.5*reserve`. Ejaan
  `"reserve_buy"` harus sama persis di engine/safeguards/proposal.
- `proposal.py` — jendela konfirmasi (DCA 24 jam, reaktif 90 detik), toleransi
  geser harga 0,5%, dan re-quote DCA sampai 3%.
- `dca_window.py` — pemilik skema `bot_state` dan DND 23:00–07:00 (Asia/Jakarta).
  Loop hanya aktif 07:00–23:00 (`ACTIVE_HOURS`), jadi denyut "basi" di malam hari
  itu normal, bukan kerusakan.
- `portfolio.py` — dua pembaca yang harus sepakat: `baca_konteks` (dipakai bot)
  dan `refresh` (dashboard/scheduler). Cadangan berasal dari
  `portfolio.reserve_idr()` (`RESERVE_IDR`); tidak diset = 0,0 dan reserve buy
  memang tidak pernah diusulkan.
- `preflight.py` — semua pemeriksaan read-only; kode keluar 0=GO, 1=NO-GO,
  2=tidak bisa dievaluasi (anggap NO-GO).

## Operasional

- Bot berjalan di sesi 0 lewat Task Scheduler `\IndodaxV1Shadow` (S4U).
  `Stop-Process`/WMI ditolak; hentikan dengan `taskkill /F /PID <pid>` elevated.
- `portfolio.db` dan `.env` ada di root repo dan di luar git. `.env` dibaca
  `indodax_api._load_env()`; environment menang atas berkas.
- Kunci `.env` yang dibaca kode: `INDODAX_KEY`, `INDODAX_SECRET`,
  `INDODAX_CAN_TRADE`, `INDODAX_CAN_WITHDRAW`, `TELEGRAM_TOKEN`,
  `TELEGRAM_CHAT_ID`, opsional `RESERVE_IDR`. `TAILSCALE_IP` dan
  `TOKO_API_KEY`/`TOKO_SECRET` tidak dibaca siapa pun (alamat dashboard
  di-hardcode di `.streamlit/config.toml`), jangan dijadikan sandaran.
- `INDODAX_CAN_TRADE`/`CAN_WITHDRAW` hanya deklarasi, bukan pembatas teknis:
  `IndodaxTransport.post_order` tidak memeriksanya. `preflight` mencocokkannya
  dengan `account_info()` (v2 melaporkan `canTrade`/`canWithdraw` per kunci;
  v1 tidak, jadi TAK TERBACA). Nilainya wajib sama dengan sakelar
  (`canTrade == v1_enabled`), kalau tidak `permissions_ok` halt.
- `shadow_day` naik sekali per hari lokal pada tick sukses; satu
  `gate_rejected`/`spread_rejected` mereset ke 0. Lantai live 7 hari
  (`GO_LIVE_SHADOW_DAYS`).
- Riwayat sakelar: 4 order terisi 2026-11-03; sakelar dimatikan manual
  2026-11-16 01:11 WIB dan `shadow_day` direset; `shadow_day` naik lagi ke 7
  pada 2026-11-23 07:00 WIB, lalu `v1_enabled` dinyalakan lewat `aktifkan_live`
  pada 2026-11-23 07:55 WIB. **Status sekarang: live** (`v1_enabled=1`,
  `canTrade=True`, `canWithdraw=False` menurut preflight 2026-11-24). Jangan
  membaca DB seolah belum pernah ada order sungguhan, dan jangan mengira bot
  masih bayangan. Rincian: `docs/REVIEW_GOLIVE_2026-11-23.md`.

## Konvensi

- Bahasa Indonesia untuk docstring, komentar, pesan pengguna, dan istilah domain
  (`denyut`, `usulan`, `sakelar`, `cadangan`).
- Komentar menjelaskan "mengapa", sering merujuk ruling atau keputusan
  bertanggal — pertahankan gaya itu, jangan diganti komentar "apa".
- Tes lebih dulu: reproduksi gagal → perbaikan minimal → suite penuh.
- Laporan review ditulis di `docs/REVIEW_<topik>_<tanggal>.md`.
- Skill proyek ada di `.opencode/skills/`: `bot-safety-invariants` (muat sebelum
  menyentuh `rules.py`, `safeguards.py`, `engine.py`, `main_loop.py`,
  `dca_window.py`), `test-first-fix`, `dca-calibration-research` (hasil hanya ke
  `docs/research/`, tidak boleh diimpor kode bot).
- Rujukan manusia: `docs/GOLIVE_CHECKLIST.md`, `docs/RUNBOOK_SAKELAR.md`,
  `README.md`.
