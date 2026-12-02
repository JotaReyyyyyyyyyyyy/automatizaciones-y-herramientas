import unittest
from pathlib import Path
from consultas import cargar, responder


class PruebaConsultas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar(Path(__file__).with_name("base-ejemplo.json"))

    def test_texto_y_fuente(self):
        r = responder(self.base, "¿CUÁL es el HORARIO?")
        self.assertEqual((r["accion"], r["id"]), ("responder", "horario"))
        self.assertIn("fuente", r)

    def test_fallback(self):
        for pregunta in ("", "¿Cuánto cuesta un libro?", "horario encuadernación servicios"):
            with self.subTest(pregunta=pregunta):
                self.assertEqual(responder(self.base, pregunta)["accion"], "derivar")

    def test_dos_entradas_iguales(self):
        duplicado = {**self.base, "entradas": self.base["entradas"] * 2}
        self.assertEqual(responder(duplicado, "reservar visita")["accion"], "derivar")
