"""Snapshot harian portofolio — untuk dijalankan Windows Task Scheduler.

Read-only: hanya membaca bursa (saldo & riwayat) dan menulis satu baris
snapshot ke `portfolio.db`. Tidak pernah mengirim order.

Contoh:
    python scheduler.py
    python scheduler.py --telegram
"""
import argparse
import os

import alerts
import indodax_api
import pnl
import portfolio
import portfolio_store


def _env(key):
    """Ambil dari environment atau .env (kunci tidak perlu hardcode)."""
    return os.getenv(key) or indodax_api._load_env().get(key, "")


def _rp(x):
    try:
        return "Rp " + f"{float(x):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp 0"


def take_snapshot(conn):
    """Ambil data terbaru dan tulis satu snapshot.

    `portfolio.refresh` yang menulis baris snapshot; fungsi ini hanya
    jembatan tipis supaya mudah dijadwalkan dan diuji.
    """
    return portfolio.refresh(conn)


def _summary(out, conn=None):
    """Teks ringkasan snapshot (dikirim ke Telegram bila `--telegram`).

    IDR diturunkan dari total - nilai aset, sama seperti tab Portofolio:
    `portfolio.compute_holdings` sengaja melewati IDR, jadi tanpa baris ini
    komposisi uang tunai tidak terlihat di Telegram.

    Bila `conn` diberikan, tambahkan P&L bersih dari `pnl.ringkasan` (read-only).
    Baris P&L sengaja tidak diawali dua spasi supaya tidak ikut dijumlahkan
    sebagai komposisi aset. Kegagalan membaca P&L tidak menggagalkan snapshot.
    """
    holdings = out.get("holdings", [])
    total = float(out.get("total_idr", 0) or 0)
    idr = total - sum(float(h.value_idr or 0) for h in holdings)
    lines = [f"Snapshot portofolio: {_rp(total)}"]
    if idr:
        lines.append(f"  {'IDR':<4} {_rp(idr)}")
    for h in holdings:
        lines.append(f"  {h.coin.upper():<4} {_rp(h.value_idr)}")
    for m in alerts.build_alerts(holdings, out.get("actions", [])):
        lines.append(f"  * {m}")
    if conn is not None:
        try:
            r = pnl.ringkasan(conn)
            berjalan = r["pnl_berjalan"]
            bersih = (r["pnl_terwujud"] + r["pendapatan_nol_basis"]
                      + (berjalan or 0.0))
            lines.append(f"P&L bersih (setelah fee): {_rp(bersih)}")
            teks_berjalan = (_rp(berjalan) if berjalan is not None
                             else "tidak dihitung")
            pasar = (_rp(r["market_idr"]) if r["market_idr"] is not None
                     else "tidak tersedia")
            lines.append(
                f"- pasar {pasar} | terwujud {_rp(r['pnl_terwujud'])} "
                f"| berjalan {teks_berjalan}")
            tambahan = ""
            if r["reward_terinferensi"]:
                ringkas = ", ".join(
                    f"{p}={q:.8g}"
                    for p, q in sorted(r["reward_terinferensi"].items()))
                tambahan += f" | reward {ringkas}"
            selisih = r["rekonsiliasi"]["selisih_kas"]
            if abs(selisih) > 0.01:
                tambahan += f" | kas {_rp(selisih)}"
            lines.append(
                f"- fee {_rp(r['biaya']['total_fee_tercatat'])}{tambahan}")
        except Exception as e:
            lines.append(f"P&L tidak tersedia: {e}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="scheduler",
        description="Snapshot harian portofolio Indodax (read-only).")
    parser.add_argument("--telegram", action="store_true",
                        help="kirim ringkasan ke Telegram bila token diset")
    args = parser.parse_args(argv)

    conn = portfolio_store.connect(portfolio_store.DB_FILE)
    portfolio_store.init_db(conn)
    try:
        try:
            out = take_snapshot(conn)
        except Exception as e:
            print(f"Gagal mengambil snapshot: {e}")
            return 1
        text = _summary(out, conn)
        print(text)

        if args.telegram:
            token = _env("TELEGRAM_TOKEN")
            chat = _env("TELEGRAM_CHAT_ID")
            if token and chat:
                ok = alerts.send_telegram(token, chat, text)
                print("Telegram terkirim." if ok else "Telegram gagal.")
            else:
                print("TELEGRAM_TOKEN/TELEGRAM_CHAT_ID belum diset; dilewati.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
