import json
import unittest
from pathlib import Path
from evaluar import evaluar


class PruebaComercio(unittest.TestCase):
    def setUp(self):
        self.datos = json.loads(Path(__file__).with_name("ejemplo.json").read_text(encoding="utf8"))

    def test_escenario_base(self):
        r = evaluar(self.datos)
        self.assertEqual(r["costo_entregado"], "14420.00")
        self.assertEqual(r["esperado_por_intento"], "7852.00")
        self.assertEqual(r["exceso_o_faltante_de_caja"], "-5000.00")
        self.assertFalse(r["caja_suficiente"])

    def test_pendiente_y_tasa(self):
        self.assertEqual(evaluar({**self.datos, "cargo_rechazo": None})["faltantes"], ["cargo_rechazo"])
        with self.assertRaises(ValueError):
            evaluar({**self.datos, "rechazo_pct": 110})

    def test_rechazo_total(self):
        r = evaluar({**self.datos, "rechazo_pct": 100})
        self.assertEqual(r["esperado_por_intento"], "-7700.00")
