"""Pruebas de integración completa de todas las piezas del Sprint 3."""

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtWidgets import QApplication

from controller.auth_controller import AuthController
from controller.sistema_controller import SistemaBar
from model import usuario_model as um
from rutas import DATA_DIR


class TestIntegracionSprint3(unittest.TestCase):
    """Verifica el flujo completo entre usuarios, sensores, alertas, emergencias, ayuntamiento y vistas."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.ruta_config = self.base / "config.json"
        self.ruta_historial = self.base / "historial.json"
        self.ruta_alertas = self.base / "alertas.json"
        self.ruta_avisos_energia = self.base / "avisos_energeticos.json"
        self.ruta_informe = self.base / "informe_ayuntamiento.json"

        shutil.copy(DATA_DIR / "config.json", self.ruta_config)
        with open(self.ruta_historial, "w", encoding="utf-8") as f:
            json.dump({"simulado": True, "sensores": []}, f)
        with open(self.ruta_avisos_energia, "w", encoding="utf-8") as f:
            json.dump({"avisos": []}, f)

        self.sistema = SistemaBar(
            ruta_config=self.ruta_config,
            ruta_historial=self.ruta_historial,
            ruta_alertas=self.ruta_alertas,
            ruta_avisos_energia=self.ruta_avisos_energia,
            ruta_informe=self.ruta_informe,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_auth_login_demos_y_crud_temporal(self):
        auth = AuthController()
        for dni, pwd, rol_esperado in (
            ("11111111A", "admin123", "administrador"),
            ("22222222B", "gerente123", "gerente"),
            ("33333333C", "analista123", "analista"),
            ("44444444D", "policia123", "emergencias"),
            ("55555555E", "hospital123", "emergencias"),
        ):
            user = auth.login(dni, pwd)
            self.assertIsNotNone(user, f"Fallo de login para {dni}")
            self.assertEqual(user["rol"], rol_esperado)

        # CRUD aislado en fichero temporal
        orig_file = um.USUARIOS_FILE
        try:
            temp_users = self.base / "usuarios.json"
            shutil.copy(DATA_DIR / "usuarios.json", temp_users)
            um.USUARIOS_FILE = temp_users

            ok, _ = auth.registrar(
                "99999999Z", "Prueba", "Test", "600000000", "clave1", "gerente", "El Bar de Moe"
            )
            self.assertTrue(ok)
            self.assertIsNotNone(auth.login("99999999Z", "clave1"))

            um.cambiar_rol("99999999Z", "analista", "Ayuntamiento")
            self.assertEqual(um.buscar("99999999Z")["rol"], "analista")

            um.eliminar_usuario("99999999Z")
            self.assertIsNone(um.buscar("99999999Z"))
        finally:
            um.USUARIOS_FILE = orig_file

    def test_flujo_sistema_bar_completo(self):
        lecturas = self.sistema.procesar_paso()
        for sid in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10"):
            self.assertIn(sid, lecturas)

        # Historial persistido
        self.assertEqual(len(self.sistema.historial.consultar_sensor("S01", dias=3)), 1)

        # Analista envía restricción alta -> ControlEnergetico responde automáticamente
        aviso = self.sistema.enviar_aviso_energetico("Restricción alta")
        self.assertEqual(aviso.nivel_restriccion, "alto")
        estado = self.sistema.control_energetico.obtener_estado()
        self.assertTrue(estado["iluminacion"]["esencial"])
        self.assertFalse(estado["iluminacion"]["no_esencial"])
        self.assertEqual(estado["climatizacion"]["temperatura_objetivo"], 24.0)

        # Gerente cierra terraza S05 -> informe al Ayuntamiento refleja Cerrada
        self.sistema.set_terraza_abierta(False)
        informe = self.sistema.ultimo_resultado_ayuntamiento["informe"]
        self.assertEqual(informe["estado_terraza"], "Cerrada")

        # Gerente pulsa SOS S11 -> Comisaría y Hospital lo ven y lo atienden
        aviso_sos = self.sistema.activar_sos("Gerente")
        visibles_comisaria = self.sistema.avisos_emergencia.avisos_para("Comisaría")
        self.assertTrue(any(a["id"] == aviso_sos["id"] for a in visibles_comisaria))
        self.assertTrue(self.sistema.avisos_emergencia.atender(aviso_sos["id"], "Carlos Ruiz"))

    def test_todas_las_vistas_abren_e_interconectan(self):
        from main import VentanaLogin

        login = VentanaLogin(sistema=self.sistema)
        auth = AuthController()

        for dni, pwd in (
            ("11111111A", "admin123"),
            ("22222222B", "gerente123"),
            ("33333333C", "analista123"),
            ("44444444D", "policia123"),
        ):
            user = auth.login(dni, pwd)
            login.abrir_vista(user)
            self.assertIsNotNone(login.ventana)
            self.assertFalse(login.ventana.grab().isNull())
            if user["rol"] in ("gerente", "analista"):
                login.abrir_maqueta()
                self.assertIsNotNone(login.ventana_maqueta)
                self.assertFalse(login.ventana_maqueta.grab().isNull())
            login.cerrar_sesion()


if __name__ == "__main__":
    unittest.main()
