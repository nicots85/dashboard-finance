#!/usr/bin/env python3
"""Registra los huecos ya existentes que la fuente no puede recuperar.

Recorre las series guardadas y anota en source_gaps todo corte mayor que la
retención de Yahoo para esa temporalidad (1m: 7 días; 5m/15m: 59; 1h/4h: 729).
Solo lee velas y escribe la tabla de huecos: no toca las velas ni las fotos.
"""
import argparse

import pandas as pd

from src.data.db_manager import DatabaseManager, DEFAULT_DB_PATH
from src.data.yahoo_adapter import YahooAdapter


def register_known_gaps(db_path=DEFAULT_DB_PATH):
    db = DatabaseManager(db_path)
    with db._get_connection() as conn:
        pairs = conn.execute("SELECT DISTINCT symbol, timeframe FROM candles ORDER BY symbol, timeframe").fetchall()
    registrados = []
    for symbol, timeframe in pairs:
        # Las criptos no dependen de la retención de Yahoo.
        if "/" in symbol or timeframe not in YahooAdapter.MAX_DAYS:
            continue
        max_days = YahooAdapter.MAX_DAYS[timeframe]
        if max_days >= 36500:
            continue
        with db._get_connection() as conn:
            rows = conn.execute(
                "SELECT timestamp FROM candles WHERE symbol=? AND timeframe=? ORDER BY timestamp",
                (symbol, timeframe),
            ).fetchall()
        if len(rows) < 2:
            continue
        ts = pd.Series(pd.to_datetime([r[0] for r in rows], utc=True, format="mixed"))
        diffs = ts.diff()
        for i in diffs[diffs > pd.Timedelta(days=max_days)].index:
            inicio, fin = ts[i - 1], ts[i]
            db.record_source_gap(symbol, timeframe, inicio, fin, "irrecuperable por límite de la fuente")
            registrados.append((symbol, timeframe, inicio, fin))
    return registrados


def main():
    parser = argparse.ArgumentParser(description="Registrar huecos irrecuperables de las series guardadas.")
    parser.add_argument("--db", default=DEFAULT_DB_PATH)
    args = parser.parse_args()
    registrados = register_known_gaps(args.db)
    for symbol, timeframe, inicio, fin in registrados:
        print(f"{symbol} {timeframe}: {inicio} → {fin}")
    print(f"Total: {len(registrados)} huecos registrados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
