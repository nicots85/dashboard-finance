"""Pruebas de los huecos irrecuperables y de la clasificación de notas conocidas."""

import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.data.db_manager import DatabaseManager
from daily_run import clasificar
from register_source_gaps import register_known_gaps


class SourceGapTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.db = DatabaseManager(str(Path(self.tmp.name) / "test.db"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_gap_registrado_y_consultable(self):
        self.db.record_source_gap("GC=F", "1m", "2026-10-21 02:43", "2026-11-29 23:10",
                                  "irrecuperable por límite de la fuente")
        gaps = self.db.get_source_gaps()
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["asset"], "GC=F")
        self.assertEqual(gaps[0]["timeframe"], "1m")
        self.assertIn("irrecuperable", gaps[0]["reason"])

    def test_gap_repetido_no_duplica(self):
        for _ in range(3):
            self.db.record_source_gap("GC=F", "1m", "2026-10-21", "2026-11-29", "irrecuperable por límite de la fuente")
        self.assertEqual(len(self.db.get_source_gaps()), 1)

    def test_registro_retroactivo_solo_huecos_mayores_al_limite(self):
        base = pd.Timestamp("2026-10-20 12:00", tz="UTC")

        def velas(timestamps):
            return pd.DataFrame({
                "timestamp": timestamps,
                "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5, "volume": 10,
            })

        # Tramo viejo, hueco de 40 días y tramo nuevo: con 1m (7 días) se registra.
        viejo = velas([base, base + pd.Timedelta(minutes=1)])
        nuevo = velas([base + pd.Timedelta(days=40), base + pd.Timedelta(days=40, minutes=1)])
        self.db.save_candles(pd.concat([viejo, nuevo]), "GC=F", "1m", "yahoo")
        # En 5m (59 días) el mismo corte no es irrecuperable.
        self.db.save_candles(pd.concat([viejo, nuevo]), "GC=F", "5m", "yahoo")
        registrados = register_known_gaps(str(Path(self.tmp.name) / "test.db"))
        self.assertIn(("GC=F", "1m"), [(r[0], r[1]) for r in registrados])
        self.assertNotIn(("GC=F", "5m"), [(r[0], r[1]) for r in registrados])

    def test_nota_conocida_no_es_error(self):
        result = subprocess.CompletedProcess(
            args=["update_data.py"], returncode=0,
            stdout="PARCIAL\n • Nota conocida: 2 series con aviso de límite de la fuente (hueco irrecuperable registrado); no es un error.\n",
            stderr="",
        )
        error, nota = clasificar(result, "update_data")
        self.assertIsNone(error)
        self.assertIn("nota conocida", nota.lower())

    def test_error_real_sigue_siendo_error(self):
        result = subprocess.CompletedProcess(
            args=["update_data.py"], returncode=1,
            stdout="ERROR: Falló la descarga\n", stderr="",
        )
        error, nota = clasificar(result, "update_data")
        self.assertEqual(error, "update_data: código 1")
        self.assertIsNone(nota)


if __name__ == "__main__":
    unittest.main(verbosity=2)
