"""Pruebas de renderizado e interactividad para la maqueta 2.5D del bar."""

import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtWidgets import QApplication

from view.maqueta_bar_view import (
    EDIFICIOS_RELLENO,
    ELEMENTOS_MAQUETA,
    VentanaMaquetaBar,
)


class TestMaquetaBarView(unittest.TestCase):
    """Comprueba el dibujo 2.5D, hitboxes, hover y controles de la maqueta."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_render_y_hitboxes_completas(self):
        ventana = VentanaMaquetaBar()
        ventana.resize(1240, 720)
        pixmap = ventana.grab()
        self.assertFalse(pixmap.isNull())

        ids_detectados = {elem_id for elem_id, _ in ventana.maqueta._hitboxes}
        for clave_esperada in ELEMENTOS_MAQUETA:
            self.assertIn(clave_esperada, ids_detectados)

    def test_interacciones_controles_y_hover(self):
        ventana = VentanaMaquetaBar()
        ventana.grab()

        # Simula hover sobre uno de los elementos (ej. barra_alcohol)
        centro_barra = next(
            poly.boundingRect().center()
            for elem_id, poly in ventana.maqueta._hitboxes
            if elem_id == "barra_alcohol"
        )
        detectado = ventana.maqueta._detectar_elemento(centro_barra)
        self.assertIsNotNone(detectado)

        # Cambia nivel de aviso a critico y verifica estado reflejado
        ventana.maqueta.aplicar_nivel_aviso("critico")
        estado = ventana.maqueta.control.obtener_estado()
        self.assertTrue(estado["iluminacion"]["esencial"])
        self.assertFalse(estado["iluminacion"]["no_esencial"])
        self.assertFalse(estado["climatizacion"]["encendida"])

        # Cambia terraza, aforo y ángulo sin errores de repintado
        ventana.maqueta.set_terraza_abierta(False)
        ventana.maqueta.set_aforo(62)
        ventana.maqueta.set_angulo_camara(115)
        self.assertFalse(ventana.grab().isNull())

    def test_calle_con_vecinos_y_bar_cuadrado(self):
        ventana = VentanaMaquetaBar()
        ventana.grab()

        # Dos edificios en una acera y dos bares de relleno junto al Bar de Moe.
        tipos = [e["id"] for e in EDIFICIOS_RELLENO]
        self.assertEqual(tipos.count("edificio_relleno"), 2)
        self.assertEqual(tipos.count("bar_relleno"), 2)

        ids = {elem_id for elem_id, _ in ventana.maqueta._hitboxes}
        self.assertTrue({"maqueta_calle", "estructura_bar", "edificio_relleno", "bar_relleno"} <= ids)

        # El Bar de Moe dibuja su propia estructura dentro de la calle hexagonal.
        caras_suelo = [
            poly for elem_id, poly in ventana.maqueta._hitboxes if elem_id == "estructura_bar"
        ]
        self.assertTrue(caras_suelo)

    def test_zoom_y_enfoque_del_bar(self):
        ventana = VentanaMaquetaBar()
        ventana.maqueta.set_zoom(10.0)
        self.assertLessEqual(ventana.maqueta.zoom, 3.2)
        ventana.maqueta.set_enfocar_bar(True)
        for grados in (0, 90, 180, 270):
            ventana.maqueta.set_angulo_camara(grados)
            self.assertFalse(ventana.grab().isNull())
        ventana._restablecer_vista()
        self.assertFalse(ventana.maqueta.enfocar_bar)
        self.assertEqual(ventana.maqueta.zoom, 1.0)


if __name__ == "__main__":
    unittest.main()
