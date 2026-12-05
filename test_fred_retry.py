"""
test_fred_retry.py — Pruebas de los reintentos de FRED ante respuestas inválidas.

El 21/10/2026 las 7 series fallaron con «syntax error: line 1, column 0»:
FRED devolvió un cuerpo que no era XML (el error exacto de un cuerpo "null").
Estas pruebas fijan el comportamiento: reintentar con espera ante ese cuerpo
transitorio, no reintentar errores permanentes de clave o serie, y fallar como
error real si la respuesta inválida persiste.
"""

import unittest
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock

import pandas as pd

from src.data.fred_adapter import FredAdapter


def _adapter(max_retries=3):
    adapter = FredAdapter(api_key="clave-de-prueba", max_retries=max_retries,
                          retry_delay=0)
    adapter.fred = MagicMock()
    return adapter


class TestFredRetry(unittest.TestCase):
    def test_invalid_body_is_retried_then_succeeds(self):
        adapter = _adapter()
        serie = pd.Series([1.0], index=pd.to_datetime(["2026-10-23"]))
        adapter.fred.get_series.side_effect = [
            ET.ParseError("syntax error: line 1, column 0"),
            ET.ParseError("syntax error: line 1, column 0"),
            serie,
        ]
        df = adapter.fetch_series("DGS10")
        self.assertEqual(len(df), 1)
        self.assertEqual(adapter.fred.get_series.call_count, 3)

    def test_invalid_body_persisting_fails_as_real_error(self):
        adapter = _adapter()
        adapter.fred.get_series.side_effect = ET.ParseError(
            "syntax error: line 1, column 0"
        )
        with self.assertRaises(RuntimeError) as ctx:
            adapter.fetch_series("DGS10")
        self.assertIn("respuesta vacía o no válida", str(ctx.exception))
        self.assertIn("DGS10", str(ctx.exception))
        self.assertEqual(adapter.fred.get_series.call_count, 3)

    def test_api_key_error_is_not_retried(self):
        adapter = _adapter()
        adapter.fred.get_series.side_effect = ValueError(
            "Bad Request. The value for variable api_key is not registered."
        )
        with self.assertRaises(ValueError):
            adapter.fetch_series("DGS10")
        self.assertEqual(adapter.fred.get_series.call_count, 1)

    def test_unknown_series_is_not_retried(self):
        adapter = _adapter()
        adapter.fred.get_series.side_effect = ValueError(
            "Bad Request. The series does not exist."
        )
        with self.assertRaises(ValueError):
            adapter.fetch_series("NOPE123")
        self.assertEqual(adapter.fred.get_series.call_count, 1)

    def test_network_error_is_retried(self):
        adapter = _adapter()
        serie = pd.Series([1.0], index=pd.to_datetime(["2026-10-23"]))
        adapter.fred.get_series.side_effect = [
            ConnectionError("connection reset"),
            serie,
        ]
        df = adapter.fetch_series("DGS10")
        self.assertEqual(len(df), 1)
        self.assertEqual(adapter.fred.get_series.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
