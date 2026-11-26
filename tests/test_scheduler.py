import json
from types import SimpleNamespace

import portfolio_store as ps
import scheduler


def test_take_snapshot_writes_row(tmp_conn, monkeypatch):
    monkeypatch.setattr(scheduler.portfolio, "refresh",
                        lambda conn, online=True: {"holdings": [],
                                                   "total_idr": 0, "actions": []})
    monkeypatch.setattr(scheduler.portfolio_store, "insert_snapshot",
                        lambda conn, snap: 99)
    out = scheduler.take_snapshot(tmp_conn)
    assert out["total_idr"] == 0


def test_main_survives_refresh_failure(tmp_conn, monkeypatch):
    monkeypatch.setattr(scheduler.portfolio_store, "connect",
                        lambda *a, **k: tmp_conn)
    monkeypatch.setattr(scheduler.portfolio_store, "init_db",
                        lambda conn: None)

    def boom(conn, online=True):
        raise RuntimeError("jaringan mati")

    monkeypatch.setattr(scheduler.portfolio, "refresh", boom)
    assert scheduler.main([]) == 1          # gagal rapi, bukan meledak


def test_summary_menampilkan_idr():
    """IDR (uang tunai) turun baris di ringkasan Telegram."""
    from types import SimpleNamespace

    out = {"holdings": [SimpleNamespace(coin="btc", value_idr=3135.0)],
           "total_idr": 503135.0, "actions": []}
    teks = scheduler._summary(out)

    assert "Snapshot portofolio: Rp 503.135" in teks
    assert "  IDR  Rp 500.000" in teks         # turunan total - aset
    assert "  BTC  Rp 3.135" in teks

    # kolom penjumlah tetap benar: IDR + aset == total
    angka = [float(l.split("Rp ")[1].replace(".", "")) for l in teks.splitlines()
             if l.startswith("  ") and "Rp" in l]
    assert sum(angka) == out["total_idr"]


def test_summary_menampilkan_pnl_bersih(tmp_conn):
    """Ringkasan harian menyertakan P&L bersih setelah fee."""
    ps.insert_deposit(tmp_conn, 1000, 1)
    ps.insert_trade(tmp_conn, dict(
        pair="btc_idr", side="buy", price=1000, qty=1, quote=900,
        fee=10, ts=2, source="manual", external_id=None))
    ps.insert_snapshot(tmp_conn, {
        "ts": 3, "total_idr": 1100, "contributions_idr": 1000,
        "market_idr": 100,
        "breakdown_json": json.dumps([
            {"coin": "IDR", "pair": None, "qty": 200, "value_idr": 200},
            {"coin": "btc", "pair": "btc_idr", "qty": 1,
             "price": 900, "value_idr": 900},
        ]),
    })
    out = {"holdings": [SimpleNamespace(coin="btc", value_idr=900.0)],
           "total_idr": 1100.0, "actions": []}

    teks = scheduler._summary(out, tmp_conn)

    assert "P&L bersih" in teks
    assert "Rp 100" in teks
    assert "terwujud Rp 0" in teks
    assert "fee Rp 10" in teks


def test_summary_tanpa_conn_tetap_aman():
    """Pemanggil lama yang tidak memberi conn tidak boleh gagal."""
    teks = scheduler._summary({"holdings": [], "total_idr": 0, "actions": []})
    assert "Snapshot portofolio" in teks
    assert "P&L" not in teks
