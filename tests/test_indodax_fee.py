"""Regresi untuk pembacaan fee aktual dari respons Indodax."""
import indodax_api
import portfolio as p
import portfolio_store as ps


def _v2(**lebihan):
    dasar = {
        "tradeId": "1", "price": "1000", "qty": "2", "quoteQty": "2000",
        "commission": "468", "commissionAsset": "IDR", "isBuyer": True,
        "time": 1_700_000_000_000,
    }
    dasar.update(lebihan)
    return dasar


def test_normalize_v2_menyimpan_commission_idr():
    """Fee aktual v2 harus ikut ke format baku, bukan dibuang."""
    hasil = indodax_api._normalize_v2([_v2()])
    assert hasil[0]["fee"] == 468


def test_normalize_v2_commission_non_idr_tidak_dianggap_idr():
    """Komisi USDT tidak boleh dicatat sebagai rupiah."""
    hasil = indodax_api._normalize_v2(
        [_v2(commission="0.001", commissionAsset="USDT")])
    assert hasil[0]["fee"] == 0


def test_normalize_v1_menyimpan_fee_untuk_pair_idr():
    """Jalur v1 lama tetap membaca field `fee` untuk pair IDR."""
    raw = [{
        "trade_id": "9", "type": "buy", "amount": "0.001",
        "price": "1000000000", "fee": "1049", "date": "2026-01-01 00:00:00",
    }]
    hasil = indodax_api._normalize_v1(raw, pair="btc_idr")
    assert hasil[0]["fee"] == 1049


def test_normalize_v1_pair_non_idr_tidak_mengira_fee_idr():
    """Fee pair non-IDR tidak dikonversi sembarangan ke rupiah."""
    raw = [{"trade_id": "9", "type": "buy", "amount": "1",
            "price": "0.01", "fee": "0.0001"}]
    hasil = indodax_api._normalize_v1(raw, pair="eth_btc")
    assert hasil[0]["fee"] == 0


def test_sync_trades_menyimpan_fee_dari_api(tmp_conn, monkeypatch):
    """Sinkronisasi harus meneruskan fee yang sudah dinormalisasi."""
    fake = [{"id": "7", "side": "buy", "price": 1e9, "qty": 0.001,
             "quote": 1e6, "fee": 2000, "time": 5}]
    monkeypatch.setattr(p.indodax_api, "my_trades", lambda pair: fake)
    assert p.sync_trades(tmp_conn, ["btc_idr"]) == 1
    baris = ps.list_trades(tmp_conn)[0]
    assert baris["fee"] == 2000


def test_sync_trades_fee_tidak_tersedia_tetap_nol(tmp_conn, monkeypatch):
    """Tanpa field fee, jangan mengarang angka."""
    fake = [{"id": "8", "side": "buy", "price": 1e9, "qty": 0.001,
             "quote": 1e6, "time": 5}]
    monkeypatch.setattr(p.indodax_api, "my_trades", lambda pair: fake)
    p.sync_trades(tmp_conn, ["btc_idr"])
    assert ps.list_trades(tmp_conn)[0]["fee"] == 0
