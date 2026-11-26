"""Laporan P&L bersih untuk portofolio Indodax — READ-ONLY.

Modul ini sengaja tidak menulis database, tidak membuka jaringan, dan tidak
menyentuh jalur order. Ia menjawab satu pertanyaan: "berapa untung/ rugi
setelah memperhitungkan biaya yang tercatat?"

Kuantitas position diambil dari snapshot saldo bursa (otoritatif, sesuai
`portfolio.compute_holdings`), bukan dari `trades`. Kelebihan qty dibaca
sebagai reward staking berbiaya nol. Kekurangan qty berarti ada penjualan
di luar catatan — P&L berjalan sengaja tidak dihitung.

Koin dalam `KOIN_FAUCET` (dinyatakan pemilik berasal dari faucet) diperlakukan
berbiaya nol bila dijual tanpa riwayat beli; hasilnya dilaporkan terpisah
sebagai pendapatan, bukan P&L strategi.

`trades.fee` berisi fee aktual untuk transaksi yang disinkronkan. Bila fee
benar-benar tidak tersedia, modul tidak mengarang angka: tarif `fee_pct`
metadata dipakai hanya sebagai estimasi dan diberi label demikian.
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import portfolio_store

MAX_UMUR_METADATA_S = 86400

# Koin yang dinyatakan pemilik berasal dari faucet, jadi biaya perolehan nol.
# Keputusan 2026-11-24. Mengubah daftar ini perlu catatan tertulis: jalur ini
# tidak boleh dipakai untuk menyelamatkan transaksi yang kehilangan riwayat beli.
KOIN_FAUCET = frozenset({"bch_idr"})


def biaya(trades):
    """Ringkas fee yang benar-benar tercatat di baris trades."""
    daftar = list(trades)
    tanpa_fee = sum(
        1 for t in daftar if abs(float(t.get("fee") or 0)) <= 1e-12)
    return {
        "jumlah_trade": len(daftar),
        "trade_tanpa_fee": tanpa_fee,
        "total_fee_tercatat": sum(float(t.get("fee") or 0) for t in daftar),
    }


def pnl_berpasangan(trades):
    """Hitung basis rata-rata, hasil jual, dan sisa posisi per pair.

    Fee beli menaikkan basis; fee jual mengurangi hasil. Jual tanpa beli
    sebelumnya dihitung sebagai `jual_tanpa_beli` dan tidak mengarang basis.
    """
    urut = sorted(enumerate(trades), key=lambda pas: (float(pas[1].get("ts") or 0), pas[0]))
    hasil = {}
    for _, t in urut:
        pair = t.get("pair")
        if not pair:
            continue
        s = hasil.setdefault(pair, {
            "qty": 0.0, "basis": 0.0, "basis_per_qty": 0.0,
            "realized_idr": 0.0, "jual_tanpa_beli": 0,
            "pendapatan_nol_basis": 0.0,
        })
        qty = float(t.get("qty") or 0)
        quote = float(t.get("quote") or 0)
        fee = float(t.get("fee") or 0)
        side = str(t.get("side") or "").lower()
        if side == "buy":
            if qty <= 0:
                continue
            s["qty"] += qty
            s["basis"] += quote + fee
        elif side == "sell":
            if s["qty"] <= 0:
                if pair in KOIN_FAUCET:
                    s["pendapatan_nol_basis"] += quote - fee
                else:
                    s["jual_tanpa_beli"] += 1
                continue
            basis_per_qty = s["basis"] / s["qty"]
            terpakai = min(qty, s["qty"])
            s["realized_idr"] += (quote - fee) - basis_per_qty * terpakai
            s["basis"] -= basis_per_qty * terpakai
            s["qty"] -= terpakai
    for s in hasil.values():
        s["basis_per_qty"] = s["basis"] / s["qty"] if s["qty"] > 0 else 0.0
    return hasil


def _qty_reward(trades):
    """Kuantitas reward staking yang sudah tercatat sebagai baris `reward`."""
    hasil = {}
    for t in trades:
        if str(t.get("side") or "").lower() != "reward":
            continue
        pair = t.get("pair")
        if pair:
            hasil[pair] = hasil.get(pair, 0.0) + float(t.get("qty") or 0)
    return hasil


def _breakdown(snapshot):
    if snapshot is None:
        return {}
    try:
        baris = json.loads(snapshot.get("breakdown_json") or "[]")
    except (TypeError, ValueError):
        return {}
    return {(b.get("pair") or b.get("coin")): b for b in baris if isinstance(b, dict)}


def _fee_pct_cache(conn):
    """Baca tarif fee dari cache metadata pair. Tidak menulis, tidak menaik."""
    try:
        rows = conn.execute(
            "SELECT pair, fee_pct, fetched_ts FROM pair_meta").fetchall()
    except sqlite3.OperationalError:
        return {}
    return {r[0]: {"fee_pct": float(r[1] or 0), "fetched_ts": float(r[2] or 0)}
            for r in rows}


def estimasi_fee(trades, fee_pct):
    """Estimasi fee untuk trade yang `fee`-nya nol, memakai tarif metadata."""
    total = 0.0
    per_pair = {}
    for t in trades:
        if abs(float(t.get("fee") or 0)) > 1e-12:
            continue
        meta = fee_pct.get(t.get("pair")) or {}
        tarif = float(meta.get("fee_pct") or 0)
        if tarif <= 0:
            continue
        nilai = float(t.get("quote") or 0) * tarif
        total += nilai
        per_pair[t.get("pair")] = per_pair.get(t.get("pair"), 0.0) + nilai
    return total, per_pair


def ringkasan_dari_data(trades, snapshots, fee_pct, deposits=None):
    """Rangkai laporan dari data yang sudah dibaca (murni, tanpa I/O)."""
    trades = list(trades)
    deposits = list(deposits or [])
    snaps = sorted(snapshots or [], key=lambda s: float(s.get("ts") or 0))
    snap = snaps[-1] if snaps else None
    bi = biaya(trades)
    per_pair = pnl_berpasangan(trades)
    est, est_per_pair = estimasi_fee(trades, fee_pct)

    nilai = _breakdown(snap)
    reward_tercatat = _qty_reward(trades)
    tidak_cocok = []
    reward_terinferensi = {}
    for pair, s in per_pair.items():
        b = nilai.get(pair)
        if b is None:
            continue
        qty_snap = float(b.get("qty") or 0)
        ekspektasi = s["qty"] + reward_tercatat.get(pair, 0.0)
        beda = abs(qty_snap - ekspektasi)
        if beda <= max(1e-8, abs(ekspektasi) * 1e-6):
            continue
        if qty_snap < ekspektasi:
            # Saldo lebih kecil dari order yang tercatat: ada penjualan di
            # luar bot atau baris historis. Jangan mengarang basisnya.
            tidak_cocok.append((pair, ekspektasi, qty_snap))
        else:
            # Saldo lebih besar: ini reward staking yang belum dicatat.
            # Sesuai `compute_holdings`, reward menambah qty tanpa biaya.
            reward_terinferensi[pair] = qty_snap - ekspektasi

    berjalan = None
    untuk_snapshot = {}
    if snap is not None and not tidak_cocok:
        berjalan = 0.0
        for pair, s in per_pair.items():
            b = nilai.get(pair)
            if b is None or s["qty"] <= 0:
                continue
            nilai_pasar = float(b.get("value_idr") or 0)
            selisih = nilai_pasar - s["basis"]
            untuk_snapshot[pair] = selisih
            berjalan += selisih

    total_deposit = sum(float(d.get("idr") or 0) for d in deposits)
    keluar = sum(
        float(t.get("quote") or 0) + float(t.get("fee") or 0)
        for t in trades if str(t.get("side") or "").lower() == "buy")
    masuk = sum(
        float(t.get("quote") or 0) - float(t.get("fee") or 0)
        for t in trades if str(t.get("side") or "").lower() == "sell")
    kas_tercatat = total_deposit - keluar + masuk
    kas_snapshot = sum(
        float(b.get("value_idr") or 0)
        for pair, b in nilai.items() if pair == "IDR")
    selisih_kas = kas_snapshot - kas_tercatat
    koin_tanpa_basis = sum(
        float(b.get("value_idr") or 0)
        for pair, b in nilai.items()
        if pair != "IDR" and pair not in per_pair)
    terwujud = sum(s["realized_idr"] for s in per_pair.values())
    pendapatan_nol = sum(
        s["pendapatan_nol_basis"] for s in per_pair.values())
    setoran_sampai = None
    market_tersimpan = float(snap["market_idr"]) if snap else None
    market = market_tersimpan
    if snap and deposits:
        setoran_sampai = sum(
            float(d.get("idr") or 0) for d in deposits
            if float(d.get("ts") or 0) <= float(snap["ts"]))
        market = float(snap["total_idr"]) - setoran_sampai
    hitungan = (terwujud + pendapatan_nol + (berjalan or 0.0)
                + koin_tanpa_basis + kas_snapshot - kas_tercatat)
    cocok = (snap is not None and berjalan is not None and market is not None
             and abs(hitungan - market) <= 0.01)
    rekonsiliasi = {
        "deposit": total_deposit,
        "kas_tercatat": kas_tercatat,
        "kas_snapshot": kas_snapshot,
        "selisih_kas": selisih_kas,
        "koin_tanpa_basis": koin_tanpa_basis,
        "hitung_market": hitungan,
        "market_tersimpan": market_tersimpan,
        "market_snapshot": market,
        "cocok": cocok,
    }

    peringatan = []
    if bi["trade_tanpa_fee"]:
        peringatan.append(
            f"{bi['trade_tanpa_fee']} trade belum tercatat fee-nya (fee = 0); "
            "P&L tanpa fee ini optimistis.")
    if est > 0:
        peringatan.append(
            f"Estimasi fee {est:,.0f} Rp berdasarkan fee_pct metadata — "
            "bukan fee aktual dari bursa.")
    if snap is None:
        peringatan.append("Tidak ada snapshot; P&L berjalan tidak dihitung.")
    for pair, q_trades, q_snap in tidak_cocok:
        peringatan.append(
            f"{pair}: qty snapshot {q_snap:.8g} tidak cocok dengan riwayat "
            f"trades {q_trades:.8g}; P&L berjalan tidak dihitung.")
    for pair, qty in reward_terinferensi.items():
        peringatan.append(
            f"{pair}: estimasi reward staking {qty:.8g} koin belum tercatat "
            "di trades; saldo bursa dipakai sebagai otoritas (biaya nol).")
    for pair, s in per_pair.items():
        if s["jual_tanpa_beli"]:
            peringatan.append(
                f"{pair}: {s['jual_tanpa_beli']} jual tanpa riwayat beli; "
                "basis tidak dikarang.")
    basi = [p for p, m in fee_pct.items()
            if time.time() - m.get("fetched_ts", 0) > MAX_UMUR_METADATA_S]
    if basi:
        peringatan.append(
            "Metadata pair basi untuk: " + ", ".join(sorted(basi)) +
            "; estimasi fee hanya indikatif.")

    if (market_tersimpan is not None and market is not None
            and abs(market_tersimpan - market) > 0.01):
        peringatan.append(
            f"market_idr snapshot ({market_tersimpan:,.0f}) basi terhadap "
            f"catatan setoran; dipakai hitungan ulang ({market:,.0f}).")

    if pendapatan_nol > 0:
        peringatan.append(
            f"Pendapatan dari koin faucet (biaya nol): Rp {pendapatan_nol:,.0f}; "
            "dilaporkan terpisah dari P&L strategi.")

    if abs(selisih_kas) > 0.01:
        peringatan.append(
            f"Kas snapshot {kas_snapshot:,.0f} tidak cocok dengan kas dari "
            f"setoran-order {kas_tercatat:,.0f}; selisih {selisih_kas:,.0f} Rp "
            "perlu penjelasan.")

    return {
        "waktu_snapshot": float(snap["ts"]) if snap else None,
        "total_idr": float(snap["total_idr"]) if snap else None,
        "contributions_idr": (
            setoran_sampai if setoran_sampai is not None
            else (float(snap["contributions_idr"]) if snap else None)),
        "market_idr": market,
        "biaya": bi,
        "per_pair": per_pair,
        "pnl_terwujud": terwujud,
        "pendapatan_nol_basis": pendapatan_nol,
        "pnl_berjalan": berjalan,
        "pnl_berjalan_per_pair": untuk_snapshot,
        "reward_terinferensi": reward_terinferensi,
        "rekonsiliasi": rekonsiliasi,
        "estimasi_fee": est,
        "estimasi_fee_per_pair": est_per_pair,
        "peringatan": peringatan,
    }


def ringkasan(conn):
    """Baca `portfolio.db` tanpa menulis apa pun."""
    return ringkasan_dari_data(
        portfolio_store.list_trades(conn),
        portfolio_store.list_snapshots(conn),
        _fee_pct_cache(conn),
        portfolio_store.list_deposits(conn),
    )


def format_laporan(r):
    """Buat laporan teks pendek untuk dibaca manusia."""
    baris = ["LAPORAN P&L BERSIH (read-only)"]
    if r["waktu_snapshot"] is not None:
        baris.append(
            f"Snapshot: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r['waktu_snapshot']))}")
        baris.append(f"Kontribusi: Rp {r['contributions_idr']:,.0f}")
        baris.append(f"Nilai portofolio: Rp {r['total_idr']:,.0f}")
        baris.append(f"Hasil pasar (snapshot): Rp {r['market_idr']:,.0f}")
    else:
        baris.append("Snapshot: tidak ada")
    baris.append(f"P&L terwujud (basis rata-rata): Rp {r['pnl_terwujud']:,.0f}")
    if r["pendapatan_nol_basis"]:
        baris.append(
            "Pendapatan koin faucet (di luar strategi): "
            f"Rp {r['pendapatan_nol_basis']:,.0f}")
    if r["pnl_berjalan"] is None:
        baris.append("P&L berjalan: tidak dihitung (lihat catatan).")
    else:
        baris.append(
            f"P&L berjalan (snapshot - basis): Rp {r['pnl_berjalan']:,.0f}")
    if r["reward_terinferensi"]:
        ringkas = ", ".join(
            f"{p}={q:.8g}" for p, q in sorted(r["reward_terinferensi"].items()))
        baris.append(f"Reward staking terinferensi (koin): {ringkas}")
    baris.append(
        f"Fee tercatat: Rp {r['biaya']['total_fee_tercatat']:,.0f} "
        f"({r['biaya']['trade_tanpa_fee']} dari "
        f"{r['biaya']['jumlah_trade']} trade belum tercatat)")
    if r["estimasi_fee"]:
        baris.append(f"Estimasi fee dari metadata: Rp {r['estimasi_fee']:,.0f}")
    rk = r["rekonsiliasi"]
    baris.append("Rekonsiliasi:")
    baris.append(f"- Setoran: Rp {rk['deposit']:,.0f}")
    baris.append(f"- Kas dari setoran-order: Rp {rk['kas_tercatat']:,.0f}")
    baris.append(f"- Kas di snapshot: Rp {rk['kas_snapshot']:,.0f}")
    baris.append(f"- Selisih kas: Rp {rk['selisih_kas']:,.0f}")
    baris.append(f"- Koin tanpa basis: Rp {rk['koin_tanpa_basis']:,.0f}")
    baris.append(
        f"- Identitas tertutup: {'ya' if rk['cocok'] else 'tidak'}")
    baris.append("Catatan:")
    for p in r["peringatan"]:
        baris.append(f"- {p}")
    return "\n".join(baris)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Laporan P&L portofolio (read-only).")
    ap.add_argument("--db", default="portfolio.db")
    args = ap.parse_args(argv)
    path = Path(args.db).resolve()
    if not path.exists():
        print(f"Database tidak ditemukan: {path}", file=sys.stderr)
        return 2
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        print(format_laporan(ringkasan(conn)))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
