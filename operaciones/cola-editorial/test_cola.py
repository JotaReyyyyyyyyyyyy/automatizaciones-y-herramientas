import json
import unittest
from pathlib import Path
from cola import abrir, decidir, exportar, importar


class PruebaCola(unittest.TestCase):
    def setUp(self):
        self.db = abrir(":memory:")
        self.addCleanup(self.db.close)
        self.piezas = json.loads(Path(__file__).with_name("ejemplo.json").read_text(encoding="utf8"))
        importar(self.db, self.piezas)
        self.hasta = "2030-05-19T23:59:59-04:00"

    def test_aprobacion_y_revision(self):
        self.assertEqual(list(exportar(self.db, self.hasta)), [])
        decidir(self.db, "pieza-feria", 1, "aprobada", "editor")
        importar(self.db, self.piezas)
        salidas = list(exportar(self.db, self.hasta))
        self.assertEqual([s["canal"] for s in salidas], ["boletin", "mural"])
        self.assertEqual(list(exportar(self.db, "2030-05-18T12:59:59Z".replace("Z", "+00:00"))), [])
        self.piezas[0]["texto"] = "Nuevo horario"
        importar(self.db, self.piezas)
        self.assertEqual(list(exportar(self.db, self.hasta)), [])
        with self.assertRaises(ValueError):
            decidir(self.db, "pieza-feria", 1, "aprobada", "editor")

    def test_error_no_deja_importacion_parcial(self):
        self.piezas[0]["texto"] = "Cambio"
        self.piezas[1]["canales"] = []
        with self.assertRaises(ValueError):
            importar(self.db, self.piezas)
        self.assertEqual(self.db.execute("SELECT version FROM piezas WHERE id='pieza-feria'").fetchone()[0], 1)
