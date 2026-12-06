"""Pruebas de Residuos (S06) y Emergencias. Autor: Peihao (QA).
Ejecutar desde la raíz del proyecto:  python -m unittest tests.test_residuos_emergencias -v"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # permite probar la vista sin abrir ventanas

from model.avisos_emergencia import AvisosEmergencia
from model.residuos import ContenedorResiduos, GestorResiduos
from controller.emergencias_controller import EmergenciasController


class TestResiduos(unittest.TestCase):
    def test_lectura_s06_estructura_y_rango(self):
        gestor = GestorResiduos()
        for _ in range(200):
            (lectura,) = gestor.leer()
            self.assertEqual(lectura["sensor_id"], "S06")
            self.assertTrue(0 <= lectura["valor"] <= 100)
            for campo in ("fecha", "hora", "contenedor"):
                self.assertIn(campo, lectura)

    def test_avisa_una_sola_vez_al_superar_el_umbral_y_registra_recogida(self):
        # sube 2 puntos por lectura desde 79: 81, 83 ... 99, 100 (recogida)
        c = ContenedorResiduos("C01", inicial=79, paso_min=2, paso_max=2)
        gestor = GestorResiduos([c], umbral_aviso=80)
        for _ in range(11):
            gestor.leer()
        tipos = [n["tipo"] for n in gestor.obtener_notificaciones()]
        self.assertEqual(tipos.count("llenado"), 1)
        self.assertEqual(tipos.count("recogida"), 1)
        self.assertEqual(c.nivel, 0.0)

    def test_no_avisa_por_debajo_del_umbral(self):
        c = ContenedorResiduos("C01", inicial=10, paso_min=0, paso_max=0)
        gestor = GestorResiduos([c], umbral_aviso=80)
        for _ in range(20):
            gestor.leer()
        self.assertEqual(gestor.obtener_notificaciones(), [])

    def test_avisa_otra_vez_tras_la_recogida(self):
        c = ContenedorResiduos("C01", inicial=79, paso_min=3, paso_max=3)
        gestor = GestorResiduos([c], umbral_aviso=80)
        for _ in range(60):
            gestor.leer()
        tipos = [n["tipo"] for n in gestor.notificaciones]
        self.assertGreaterEqual(tipos.count("llenado"), 2)


class TestAvisos(unittest.TestCase):
    def setUp(self):
        self.avisos = AvisosEmergencia()
        self.avisos.registrar_aviso("S02", "Humo detectado", "ambos")
        self.avisos.registrar_aviso("S01", "Aforo superado (63 / 60)", "comisaria")
        self.avisos.registrar_aviso("S03", "CO2 alto", "hospital")

    def test_destino_invalido(self):
        with self.assertRaises(ValueError):
            self.avisos.registrar_aviso("S02", "x", "bomberos")

    def test_filtro_por_organizacion(self):
        com = [a["sensor_id"] for a in self.avisos.avisos_para("Comisaría")]
        hos = [a["sensor_id"] for a in self.avisos.avisos_para("Hospital")]
        self.assertEqual(sorted(com), ["S01", "S02"])
        self.assertEqual(sorted(hos), ["S02", "S03"])

    def test_organizacion_vacia_ve_todos_y_orden_reciente_primero(self):
        todos = self.avisos.avisos_para("")
        self.assertEqual(len(todos), 3)
        self.assertEqual(todos[0]["sensor_id"], "S03")

    def test_atender_solo_una_vez(self):
        self.assertTrue(self.avisos.atender(1, "Marcos Ibáñez Prieto"))
        self.assertFalse(self.avisos.atender(1, "Otro"))
        self.assertFalse(self.avisos.atender(999, "Otro"))
        self.assertEqual(self.avisos.avisos[0]["estado"], "Atendido")
        self.assertEqual(self.avisos.avisos[0]["atendido_por"], "Marcos Ibáñez Prieto")


class TestVistaEmergencias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("PyQt6 no instalado")
        cls.app = QApplication.instance() or QApplication([])

    def test_la_vista_carga_y_pinta_solo_su_canal(self):
        from view.vista_emergencias import VentanaEmergencias
        avisos = AvisosEmergencia()
        avisos.registrar_aviso("S01", "Aforo superado", "comisaria")
        avisos.registrar_aviso("S03", "CO2 alto", "hospital")
        usuario = {"nombre": "Paula", "apellidos": "Navarro Diez", "organizacion": "Hospital"}
        w = VentanaEmergencias(EmergenciasController(avisos, usuario))
        self.assertEqual(w.tblAvisos.rowCount(), 1)
        self.assertEqual(w.tblAvisos.item(0, 1).text(), "S03")
        self.assertEqual(w.lblCanal.text(), "Canal: Hospital")

    def test_atender_desde_la_vista_y_conserva_seleccion(self):
        from view.vista_emergencias import VentanaEmergencias
        avisos = AvisosEmergencia()
        avisos.registrar_aviso("S02", "Humo detectado", "ambos")
        usuario = {"nombre": "Marcos", "apellidos": "Ibáñez Prieto", "organizacion": "Comisaría"}
        w = VentanaEmergencias(EmergenciasController(avisos, usuario))
        w.tblAvisos.selectRow(0)
        w.actualizar()
        self.assertEqual(w._aviso_seleccionado(), 1)   # la selección sobrevive al refresco
        w.btnAtender.click()
        self.assertEqual(w.tblAvisos.item(0, 4).text(), "Atendido")


if __name__ == "__main__":
    unittest.main()
