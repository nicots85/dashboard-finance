"""
test_yahoo_range.py — Pruebas del rango incremental de Yahoo en la ventana nocturna.

Reproduce la corrida de las 00:15 UTC (21:15 de Buenos Aires) con GC=F y NQ=F
en 1m y 1h: la última vela guardada es del día anterior y Yahoo debe recibir un
rango válido (inicio < fin) que incluya la vela nueva. Antes del arreglo, el
fin implícito de Yahoo quedaba antes del inicio y la descarga se perdía.
"""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pandas as pd

from src.data.yahoo_adapter import YahooAdapter


def _make_candle_df(ts_utc: str) -> pd.DataFrame:
    """DataFrame con una única vela en el timestamp dado."""
    ts = pd.Timestamp(ts_utc, tz="UTC")
    return pd.DataFrame(
        [
            {
                "Datetime": ts,
                "Open": 100.0,
                "High": 101.0,
                "Low": 99.0,
                "Close": 100.5,
                "Volume": 1000,
            }
        ]
    ).set_index("Datetime")


class TestYahooEndRange(unittest.TestCase):
    """El pedido nocturno debe ser válido y devolver la vela nueva."""

    def _run_fetch(self, symbol, timeframe, last_ts_utc, new_ts_utc, fake_now,
                   max_retries=1):
        """Ejecuta fetch_ohlcv simulando la respuesta de Yahoo.

        El doble de history() falla con el error real de Yahoo si el rango
        queda invertido y, si el rango es válido, devuelve la vela nueva.
        """
        last_ts = pd.Timestamp(last_ts_utc, tz="UTC")
        candle_df = _make_candle_df(new_ts_utc)
        captured = {}

        def fake_history(**kwargs):
            captured.update(kwargs)
            start = datetime.strptime(kwargs["start"], "%Y-%m-%d")
            end = datetime.strptime(kwargs["end"], "%Y-%m-%d")
            if start >= end:
                raise Exception("Invalid input - start date cannot be after end date")
            return candle_df

        with patch("src.data.yahoo_adapter.datetime") as mock_dt, patch(
            "yfinance.Ticker"
        ) as mock_ticker:
            mock_dt.now.return_value = fake_now
            mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
            instance = MagicMock()
            instance.history.side_effect = fake_history
            mock_ticker.return_value = instance

            adapter = YahooAdapter(max_retries=max_retries, retry_delay=0)
            result = adapter.fetch_ohlcv(symbol, timeframe=timeframe, since=last_ts)

        return captured, result

    def test_0015_utc_keeps_new_candle_for_futures(self):
        """GC=F y NQ=F en 1m y 1h avanzan a la vela de las 00:15 UTC."""
        fake_now = datetime(2026, 10, 23, 0, 15, tzinfo=timezone.utc)
        cases = [
            ("GC=F", "1m", "2026-10-22 23:59:00+00:00", "2026-10-23 00:14:00+00:00"),
            ("GC=F", "1h", "2026-10-22 23:00:00+00:00", "2026-10-23 00:00:00+00:00"),
            ("NQ=F", "1m", "2026-10-22 23:59:00+00:00", "2026-10-23 00:14:00+00:00"),
            ("NQ=F", "1h", "2026-10-22 23:00:00+00:00", "2026-10-23 00:00:00+00:00"),
        ]
        for symbol, timeframe, last_ts, new_ts in cases:
            with self.subTest(symbol=symbol, timeframe=timeframe):
                captured, result = self._run_fetch(
                    symbol, timeframe, last_ts, new_ts, fake_now
                )
                self.assertIn("end", captured)
                start = datetime.strptime(captured["start"], "%Y-%m-%d")
                end = datetime.strptime(captured["end"], "%Y-%m-%d")
                self.assertLess(start, end, "El rango enviado a Yahoo no puede estar invertido.")
                self.assertGreaterEqual(
                    end.date(),
                    fake_now.date() + timedelta(days=1),
                    "El fin debe tener al menos un día de margen en UTC.",
                )
                self.assertEqual(len(result), 1, "La vela nueva debe conservarse.")
                self.assertEqual(
                    result["timestamp"].iloc[0], pd.Timestamp(new_ts, tz="UTC")
                )

    def test_real_yahoo_error_is_not_swallowed(self):
        """Un error real de Yahoo se propaga; no se disfraza de «sin datos»."""
        fake_now = datetime(2026, 10, 23, 0, 15, tzinfo=timezone.utc)
        with patch("src.data.yahoo_adapter.datetime") as mock_dt, patch(
            "yfinance.Ticker"
        ) as mock_ticker:
            mock_dt.now.return_value = fake_now
            mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
            instance = MagicMock()
            instance.history.side_effect = Exception(
                "Invalid input - start date cannot be after end date"
            )
            mock_ticker.return_value = instance
            adapter = YahooAdapter(max_retries=1, retry_delay=0)
            with self.assertRaises(Exception) as ctx:
                adapter.fetch_ohlcv(
                    "GC=F", timeframe="1m",
                    since=pd.Timestamp("2026-10-22 23:59:00+00:00"),
                )
            self.assertIn("start date cannot be after end date", str(ctx.exception))

    def test_stale_since_is_clamped_to_yahoo_retention(self):
        """Una serie vieja vuelve a pedir solo los últimos días disponibles.

        Caso real: NQ=F 1m guardado en octubre. El pedido no puede empezar en
        octubre porque Yahoo ya no conserva ese 1m; debe empezar en el límite
        de retención (1m: 7 días; 5m/15m: 59; 1h/4h: 729) y guardar lo reciente.
        """
        fake_now = datetime(2026, 12, 5, 20, 0, tzinfo=timezone.utc)
        limits = {"1m": 7, "5m": 59, "15m": 59, "1h": 729, "4h": 729}
        for timeframe, days in limits.items():
            with self.subTest(timeframe=timeframe):
                stale = pd.Timestamp(fake_now) - pd.Timedelta(days=days + 30)
                captured, result = self._run_fetch(
                    "NQ=F", timeframe, stale.isoformat(),
                    "2026-12-05 19:59:00+00:00", fake_now,
                )
                expected = (fake_now - timedelta(days=days)).strftime("%Y-%m-%d")
                self.assertEqual(
                    captured["start"], expected,
                    f"El pedido de {timeframe} debe empezar en el límite de Yahoo.",
                )
                self.assertFalse(
                    result.empty, f"Las velas recientes de {timeframe} deben conservarse."
                )

    def test_no_request_when_last_ts_after_now(self):
        """Si last_ts >= now_utc el adapter retorna vacío sin llamar a Yahoo."""
        fake_now = datetime(2026, 10, 23, 0, 15, tzinfo=timezone.utc)
        last_ts = "2026-10-24 00:00:00+00:00"

        with patch("src.data.yahoo_adapter.datetime") as mock_dt, patch(
            "yfinance.Ticker"
        ) as mock_ticker:
            mock_dt.now.return_value = fake_now
            mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
            instance = MagicMock()
            mock_ticker.return_value = instance
            adapter = YahooAdapter(max_retries=1, retry_delay=0)
            result = adapter.fetch_ohlcv("GC=F", timeframe="1m",
                                         since=pd.Timestamp(last_ts))

        self.assertTrue(result.empty, "Debe retornar vacío si last_ts >= now_utc.")
        instance.history.assert_not_called()

    def test_no_end_in_period_max_call(self):
        """Cuando no hay since, se usa period='max' (sin start ni end explícito)."""
        fake_now = datetime(2026, 10, 23, 0, 15, tzinfo=timezone.utc)
        captured = {}

        def fake_history(**kwargs):
            captured.update(kwargs)
            return _make_candle_df("2026-10-22 21:00:00+00:00")

        with patch("src.data.yahoo_adapter.datetime") as mock_dt, patch(
            "yfinance.Ticker"
        ) as mock_ticker:
            mock_dt.now.return_value = fake_now
            mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
            instance = MagicMock()
            instance.history.side_effect = fake_history
            mock_ticker.return_value = instance
            adapter = YahooAdapter(max_retries=1, retry_delay=0)
            adapter.fetch_ohlcv("GC=F", timeframe="1D", since=None)

        self.assertEqual(captured.get("period"), "max")
        self.assertNotIn("end", captured, "period=max no debe llevar end=.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
