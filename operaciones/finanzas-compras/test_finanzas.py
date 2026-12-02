import csv
import unittest
from pathlib import Path
from finanzas import abrir, boleta, importar, resumen


class PruebaFinanzas(unittest.TestCase):
    def setUp(self):
        self.db = abrir(":memory:")
        self.addCleanup(self.db.close)
        with Path(__file__).with_name("ejemplo.csv").open(encoding="utf8", newline="") as archivo:
            self.filas = list(csv.DictReader(archivo))

    def test_caja_y_reintento(self):
        self.assertEqual(importar(self.db, self.filas), {"nuevos": 4, "repetidos": 1})
        self.assertEqual(importar(self.db, self.filas)["nuevos"], 0)
        resultado = resumen(self.db, "2030-06-01", "2030-06-30")
        self.assertEqual(resultado["variacion_caja"], 104000)
        self.assertEqual(resultado["categorias"][0]["disponible"], 134000)

    def test_conflicto_atomico(self):
        importar(self.db, self.filas[:1])
        with self.assertRaises(ValueError):
            importar(self.db, [self.filas[1], {**self.filas[0], "monto": "111"}])
        self.assertEqual(self.db.execute("SELECT count(*) FROM movimientos").fetchone()[0], 1)

    def test_boleta(self):
        self.assertEqual(boleta(90000,"10")["bruto_estimado"], 100000)
        with self.assertRaises(ValueError):
            boleta(500, "100")
