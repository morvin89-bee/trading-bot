"""Regresi untuk laporan P&L bersih yang bersifat read-only."""
import json
import sqlite3
import time

import portfolio_store as ps
import pnl


def _trade(pair, side, price, qty, quote, fee=0.0, ts=1, source="manual"):
    return dict(pair=pair, side=side, price=price, qty=qty, quote=quote,
                fee=fee, ts=ts, source=source, external_id=None)


def test_biaya_mendeteksi_trade_dengan_fee_nol():
    """Fee yang tercatat nol harus terhitung, bukan dianggap tidak ada biaya."""
    trades = [
        _trade("btc_idr", "buy", 100, 1, 100, fee=0),
        _trade("eth_idr", "buy", 100, 1, 100, fee=2000),
    ]
    hasil = pnl.biaya(trades)
    assert hasil["jumlah_trade"] == 2
    assert hasil["trade_tanpa_fee"] == 1
    assert hasil["total_fee_tercatat"] == 2000


def test_pnl_terwujud_memakai_basis_rata_rata_dan_fee():
    """Jual dihitung terhadap basis rata-rata, fee beli menaikkan basis."""
    trades = [
        _trade("eth_idr", "buy", 100, 2, 200, fee=10, ts=1),
        _trade("eth_idr", "sell", 150, 1, 150, fee=5, ts=2),
    ]
    hasil = pnl.pnl_berpasangan(trades)["eth_idr"]
    assert hasil["basis_per_qty"] == 105
    assert hasil["qty"] == 1
    assert hasil["realized_idr"] == 40          # (150-5) - 105
    assert hasil["jual_tanpa_beli"] == 0


def test_pnl_berjalan_memakai_nilai_snapshot_dikurangi_basis():
    """Keuntungan belum terealisasi = nilai pasar snapshot - sisa basis."""
    trades = [
        _trade("eth_idr", "buy", 100, 2, 200, fee=10, ts=1),
        _trade("eth_idr", "sell", 150, 1, 150, fee=5, ts=2),
    ]
    snap = {
        "ts": 3, "total_idr": 150, "contributions_idr": 200,
        "market_idr": -50,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 145, "value_idr": 145},
            {"coin": "eth", "pair": "eth_idr", "qty": 1,
             "price": 150, "value_idr": 150},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(trades, [snap], {})
    assert hasil["pnl_berjalan"] == 45          # 150 - 105
    assert hasil["pnl_terwujud"] == 40
    assert hasil["waktu_snapshot"] == 3


def test_estimasi_fee_memakai_fee_pct_metadata_bukan_angka_rekaan():
    """Fee aktual yang nol diisi estimasi dari tarif metadata, bukan rekaan."""
    trades = [_trade("btc_idr", "buy", 100, 1, 1_000_000, fee=0)]
    hasil = pnl.ringkasan_dari_data(
        trades, [], {"btc_idr": {"fee_pct": 0.002, "fetched_ts": time.time()}})
    assert hasil["estimasi_fee"] == 2000
    assert any("estimasi" in w.lower() for w in hasil["peringatan"])
    assert any("belum tercatat" in w.lower() for w in hasil["peringatan"])


def test_ringkasan_membaca_db_tanpa_menulis(tmp_path):
    """Fungsi ringkasan harus bisa dijalankan pada koneksi read-only."""
    path = tmp_path / "ro.db"
    kon = ps.connect(str(path))
    ps.init_db(kon)
    ps.insert_trade(kon, _trade("btc_idr", "buy", 100, 1, 100, fee=0))
    kon.close()

    ro = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    ro.row_factory = sqlite3.Row
    hasil = pnl.ringkasan(ro)
    ro.close()
    assert hasil["biaya"]["jumlah_trade"] == 1
    assert hasil["peringatan"]


def test_format_laporan_menampilkan_peringatan_fee():
    """Laporan teks harus menyebut bahwa fee belum tercatat."""
    trades = [_trade("btc_idr", "buy", 100, 1, 100, fee=0)]
    hasil = pnl.ringkasan_dari_data(trades, [], {})
    teks = pnl.format_laporan(hasil)
    assert "fee" in teks.lower()
    assert "belum tercatat" in teks.lower()


def test_qty_snapshot_tidak_cocok_membuat_pnl_berjalan_tidak_dihitung():
    """Qty snapshot lebih kecil dari riwayat trades -> jangan tampilkan angka palsu."""
    trades = [_trade("eth_idr", "buy", 100, 2, 200, fee=0)]
    snap = {
        "ts": 3, "total_idr": 100, "contributions_idr": 200,
        "market_idr": -100,
        "breakdown_json": json.dumps([
            {"coin": "eth", "pair": "eth_idr", "qty": 1,
             "price": 100, "value_idr": 100},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(trades, [snap], {})
    assert hasil["pnl_berjalan"] is None
    assert any("tidak cocok" in w.lower() for w in hasil["peringatan"])
    assert "tidak dihitung" in pnl.format_laporan(hasil).lower()


def test_reward_staking_dibaca_dari_saldo_bukan_ditolak():
    """Saldo bursa otoritatif: kelebihan qty adalah reward berbiaya nol."""
    trades = [_trade("eth_idr", "buy", 100, 2, 200, fee=0)]
    snap = {
        "ts": 3, "total_idr": 250, "contributions_idr": 200,
        "market_idr": 50,
        "breakdown_json": json.dumps([
            {"coin": "eth", "pair": "eth_idr", "qty": 2.5,
             "price": 100, "value_idr": 250},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(trades, [snap], {})
    assert hasil["pnl_berjalan"] == 50
    assert hasil["reward_terinferensi"]["eth_idr"] == 0.5
    assert any("reward" in w.lower() for w in hasil["peringatan"])


def test_rekonsiliasi_kas_cocok_tanpa_selisi():
    """Setoran dikurangi order harus sama dengan kas di snapshot."""
    trades = [_trade("btc_idr", "buy", 1000, 1, 900, fee=0, ts=1)]
    snap = {
        "ts": 3, "total_idr": 1000, "contributions_idr": 1000,
        "market_idr": 0,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 100, "value_idr": 100},
            {"coin": "btc", "pair": "btc_idr", "qty": 1,
             "price": 900, "value_idr": 900},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(
        trades, [snap], {}, deposits=[{"idr": 1000, "ts": 0}])
    r = hasil["rekonsiliasi"]
    assert r["kas_tercatat"] == 100
    assert r["kas_snapshot"] == 100
    assert r["selisih_kas"] == 0
    assert r["cocok"] is True


def test_rekonsiliasi_menutup_identitas_market():
    """market = terwujud + berjalan + koin tanpa basis + kas - kas tertarget."""
    trades = [_trade("btc_idr", "buy", 1000, 1, 900, fee=0, ts=1)]
    snap = {
        "ts": 3, "total_idr": 950, "contributions_idr": 1000,
        "market_idr": -50,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 50, "value_idr": 50},
            {"coin": "btc", "pair": "btc_idr", "qty": 1,
             "price": 900, "value_idr": 900},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(
        trades, [snap], {}, deposits=[{"idr": 1000, "ts": 0}])
    r = hasil["rekonsiliasi"]
    assert r["kas_tercatat"] == 100
    assert r["kas_snapshot"] == 50
    assert r["selisih_kas"] == -50
    assert r["cocok"] is True
    assert any("kas" in w.lower() for w in hasil["peringatan"])
    assert "Rekonsiliasi" in pnl.format_laporan(hasil)


def test_jual_faucet_tanpa_beli_dihitung_pendapatan():
    """BCH dari faucet berbiaya nol: hasil jual adalah pendapatan, bukan bug."""
    trades = [dict(pair="bch_idr", side="sell", price=3_606_000,
                   qty=0.000583, quote=2102, fee=6, ts=5,
                   source="manual", external_id=None)]
    hasil = pnl.pnl_berpasangan(trades)["bch_idr"]
    assert hasil["pendapatan_nol_basis"] == 2096
    assert hasil["jual_tanpa_beli"] == 0


def test_jual_pair_lain_tanpa_beli_tetap_ditolak():
    """Pair yang tidak dinyatakan faucet tidak boleh dianggap berbiaya nol."""
    trades = [_trade("btc_idr", "sell", 1000, 1, 1000, fee=0)]
    hasil = pnl.pnl_berpasangan(trades)["btc_idr"]
    assert hasil["jual_tanpa_beli"] == 1
    assert hasil["pendapatan_nol_basis"] == 0


def test_identitas_menyertakan_pendapatan_faucet():
    """Hasil jual faucet ikut menutup identitas rekonsiliasi."""
    trades = [
        _trade("btc_idr", "buy", 1000, 1, 900, fee=0, ts=1),
        dict(pair="bch_idr", side="sell", price=100, qty=1,
             quote=100, fee=0, ts=2, source="manual", external_id=None),
    ]
    snap = {
        "ts": 3, "total_idr": 1100, "contributions_idr": 1000,
        "market_idr": 100,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 200, "value_idr": 200},
            {"coin": "btc", "pair": "btc_idr", "qty": 1,
             "price": 900, "value_idr": 900},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(
        trades, [snap], {}, deposits=[{"idr": 1000, "ts": 0}])
    assert hasil["pendapatan_nol_basis"] == 100
    assert hasil["rekonsiliasi"]["cocok"] is True
    assert any("faucet" in w.lower() for w in hasil["peringatan"])


def test_market_dihitung_ulang_dari_deposits_bila_snapshot_basi():
    """Snapshot lama memakai setoran lama; laporan harus hitung ulang market."""
    trades = [_trade("btc_idr", "buy", 1000, 1, 900, fee=0, ts=1)]
    snap = {
        "ts": 3, "total_idr": 950, "contributions_idr": 1000,
        "market_idr": -50,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 50, "value_idr": 50},
            {"coin": "btc", "pair": "btc_idr", "qty": 1,
             "price": 900, "value_idr": 900},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(
        trades, [snap], {}, deposits=[{"idr": 900, "ts": 0}])
    r = hasil["rekonsiliasi"]
    assert r["market_tersimpan"] == -50
    assert r["market_snapshot"] == 50
    assert r["cocok"] is True
    assert any("basi" in w.lower() for w in hasil["peringatan"])


def test_reward_tercatat_mengurangi_estimasi_reward():
    """Baris reward yang sudah ada tidak boleh dihitung dua kali."""
    trades = [
        _trade("eth_idr", "buy", 100, 2, 200, fee=0),
        dict(pair="eth_idr", side="reward", price=0, qty=0.5,
             quote=0, fee=0, ts=2, source="manual", external_id=None),
    ]
    snap = {
        "ts": 3, "total_idr": 250, "contributions_idr": 200,
        "market_idr": 50,
        "breakdown_json": json.dumps([
            {"coin": "eth", "pair": "eth_idr", "qty": 2.5,
             "price": 100, "value_idr": 250},
        ]),
    }
    hasil = pnl.ringkasan_dari_data(trades, [snap], {})
    assert hasil["reward_terinferensi"].get("eth_idr", 0) == 0
    assert hasil["pnl_berjalan"] == 50
