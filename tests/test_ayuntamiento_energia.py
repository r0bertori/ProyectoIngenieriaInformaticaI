"""Pruebas unitarias y de integración para los avisos energéticos del Ayuntamiento."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

# Añadimos src/ al path para importar los módulos con la estructura del proyecto.
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from controller.ayuntamiento_controller import AyuntamientoController
from model.aviso_energetico import AvisoEnergetico
from model.control_energetico import ControlEnergetico


class TestAvisoEnergetico(unittest.TestCase):
    """Pruebas del modelo AvisoEnergetico."""

    def test_creacion_y_serializacion_round_trip(self):
        aviso = AvisoEnergetico(
            id_aviso="AV010",
            fecha="2026-11-30",
            nivel_restriccion="alto",
            apagar_iluminacion_no_esencial=True,
            limitar_climatizacion=True,
            temperatura_objetivo=25.0,
        )
        datos = aviso.to_dict()
        reconstruido = AvisoEnergetico.from_dict(datos)
        self.assertEqual(reconstruido.to_dict(), datos)

    def test_validaciones_aviso(self):
        with self.assertRaises(ValueError):
            AvisoEnergetico("", "2026-11-30", "alto")
        with self.assertRaises(ValueError):
            AvisoEnergetico("AV001", "", "alto")
        with self.assertRaises(ValueError):
            AvisoEnergetico("AV001", "2026-11-30", "extremo")
        with self.assertRaises(ValueError):
            AvisoEnergetico(
                "AV001",
                "2026-11-30",
                "alto",
                temperatura_objetivo="24",
            )
        with self.assertRaises(ValueError):
            AvisoEnergetico(
                "AV001",
                "2026-11-30",
                "alto",
                temperatura_objetivo=True,
            )
        with self.assertRaises(TypeError):
            AvisoEnergetico.from_dict(["no", "es", "dict"])


class TestControlEnergetico(unittest.TestCase):
    """Pruebas del modelo ControlEnergetico."""

    def test_estado_inicial_y_cambios(self):
        control = ControlEnergetico()
        self.assertEqual(
            control.obtener_estado(),
            {
                "iluminacion": {"esencial": True, "no_esencial": True},
                "climatizacion": {
                    "encendida": True,
                    "temperatura_objetivo": 22.0,
                },
            },
        )

        control.controlar_iluminacion(no_esencial=False)
        control.controlar_climatizacion(encendida=True, temperatura=24)
        self.assertEqual(
            control.obtener_estado(),
            {
                "iluminacion": {"esencial": True, "no_esencial": False},
                "climatizacion": {
                    "encendida": True,
                    "temperatura_objetivo": 24.0,
                },
            },
        )

    def test_temperatura_invalida(self):
        control = ControlEnergetico()
        with self.assertRaises(ValueError):
            control.controlar_climatizacion(temperatura="caliente")
        with self.assertRaises(ValueError):
            control.controlar_climatizacion(temperatura=False)


class TestAyuntamientoController(unittest.TestCase):
    """Pruebas unitarias y de integración completa de AyuntamientoController."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.ruta_avisos = self.base / "avisos_energeticos.json"
        self.ruta_historial = self.base / "historial.json"
        self.ruta_informe = self.base / "informe_ayuntamiento.json"

        self._escribir_json(self.ruta_avisos, {"avisos": []})
        self._escribir_json(
            self.ruta_historial,
            {
                "simulado": True,
                "sensores": [
                    {"sensor_id": "S01", "lecturas": []},
                    {"sensor_id": "S05", "lecturas": []},
                ],
            },
        )
        self.controller = AyuntamientoController(
            ruta_avisos=self.ruta_avisos,
            ruta_historial=self.ruta_historial,
            ruta_informe=self.ruta_informe,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def _escribir_json(ruta, datos):
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=4, ensure_ascii=False)

    def test_sin_avisos_devuelve_none(self):
        self.assertIsNone(self.controller.obtener_ultimo_aviso())
        self.assertIsNone(self.controller.aplicar_ultimo_aviso())

    def test_cargar_avisos_invalidos_lanza_error(self):
        self._escribir_json(self.ruta_avisos, {"otro": []})
        with self.assertRaises(ValueError):
            self.controller.cargar_avisos()

        self._escribir_json(
            self.ruta_avisos,
            {
                "avisos": [
                    {
                        "id_aviso": "AV999",
                        "fecha": "2026-11-30",
                        "nivel_restriccion": "invalido",
                    }
                ]
            },
        )
        with self.assertRaises(ValueError):
            self.controller.cargar_avisos()

    def test_registrar_y_aplicar_restricciones_progresivas(self):
        # 1. Aviso de restricción alta: apaga luz no esencial y sube consigna a 24 °C
        self.controller.registrar_aviso(
            {
                "id_aviso": "AV001",
                "fecha": "2026-11-30",
                "nivel_restriccion": "alto",
                "apagar_iluminacion_no_esencial": True,
                "limitar_climatizacion": True,
                "temperatura_objetivo": 24,
            }
        )
        estado_alto = self.controller.aplicar_ultimo_aviso()
        self.assertEqual(
            estado_alto,
            {
                "iluminacion": {"esencial": True, "no_esencial": False},
                "climatizacion": {
                    "encendida": True,
                    "temperatura_objetivo": 24.0,
                },
            },
        )

        # 2. Aviso crítico sin temperatura objetivo: apaga climatización y luz no esencial
        self.controller.registrar_aviso(
            AvisoEnergetico(
                id_aviso="AV002",
                fecha="2026-11-30",
                nivel_restriccion="critico",
                apagar_iluminacion_no_esencial=True,
                limitar_climatizacion=True,
                temperatura_objetivo=None,
            )
        )
        estado_critico = self.controller.aplicar_ultimo_aviso()
        self.assertFalse(estado_critico["iluminacion"]["no_esencial"])
        self.assertTrue(estado_critico["iluminacion"]["esencial"])
        self.assertFalse(estado_critico["climatizacion"]["encendida"])

        # 3. Retorno a normalidad: recupera luz no esencial y climatización habitual (22 °C)
        self.controller.registrar_aviso(
            {
                "id_aviso": "AV003",
                "fecha": "2026-11-30",
                "nivel_restriccion": "normal",
                "apagar_iluminacion_no_esencial": False,
                "limitar_climatizacion": False,
                "temperatura_objetivo": None,
            }
        )
        estado_normal = self.controller.aplicar_ultimo_aviso()
        self.assertEqual(
            estado_normal,
            {
                "iluminacion": {"esencial": True, "no_esencial": True},
                "climatizacion": {
                    "encendida": True,
                    "temperatura_objetivo": 22.0,
                },
            },
        )

    def test_generar_informe_estado_bar_casos(self):
        # Caso sin lecturas
        informe_vacio = self.controller.generar_informe_estado_bar()
        self.assertIsNone(informe_vacio["aforo_actual"])
        self.assertEqual(informe_vacio["estado_terraza"], "Sin datos")

        # Caso terraza abierta (valor 1) y aforo 42
        self._escribir_json(
            self.ruta_historial,
            {
                "simulado": True,
                "sensores": [
                    {
                        "sensor_id": "S01",
                        "lecturas": [{"valor": 20}, {"valor": 42}],
                    },
                    {
                        "sensor_id": "S05",
                        "lecturas": [{"valor": 0}, {"valor": 1}],
                    },
                ],
            },
        )
        informe_abierta = self.controller.generar_informe_estado_bar()
        self.assertEqual(informe_abierta["aforo_actual"], 42)
        self.assertEqual(informe_abierta["estado_terraza"], "Abierta")

        # Caso terraza cerrada (valor 0) y aforo 15
        self._escribir_json(
            self.ruta_historial,
            {
                "simulado": True,
                "sensores": [
                    {"sensor_id": "S01", "lecturas": [{"valor": 15}]},
                    {"sensor_id": "S05", "lecturas": [{"valor": 0}]},
                ],
            },
        )
        informe_cerrada = self.controller.generar_informe_estado_bar()
        self.assertEqual(informe_cerrada["aforo_actual"], 15)
        self.assertEqual(informe_cerrada["estado_terraza"], "Cerrada")

    def test_flujo_completo_ejecutar_ciclo(self):
        self._escribir_json(
            self.ruta_historial,
            {
                "simulado": True,
                "sensores": [
                    {
                        "sensor_id": "S01",
                        "lecturas": [
                            {"fecha": "2026-11-30", "hora": "21:00", "valor": 54}
                        ],
                    },
                    {
                        "sensor_id": "S05",
                        "lecturas": [
                            {"fecha": "2026-11-30", "hora": "21:00", "valor": 1}
                        ],
                    },
                ],
            },
        )

        self.controller.registrar_aviso(
            {
                "id_aviso": "AV100",
                "fecha": "2026-11-30",
                "nivel_restriccion": "moderado",
                "apagar_iluminacion_no_esencial": True,
                "limitar_climatizacion": True,
                "temperatura_objetivo": 23.5,
            }
        )

        resultado = self.controller.ejecutar_ciclo()

        self.assertEqual(resultado["aviso"]["id_aviso"], "AV100")
        self.assertEqual(
            resultado["estado_control"],
            {
                "iluminacion": {"esencial": True, "no_esencial": False},
                "climatizacion": {
                    "encendida": True,
                    "temperatura_objetivo": 23.5,
                },
            },
        )
        self.assertEqual(resultado["informe"]["aforo_actual"], 54)
        self.assertEqual(resultado["informe"]["estado_terraza"], "Abierta")

        # Verifica que el informe se haya persistido correctamente en JSON
        with open(self.ruta_informe, "r", encoding="utf-8") as archivo:
            informe_guardado = json.load(archivo)
        self.assertEqual(informe_guardado, resultado["informe"])

    def test_datos_reales_proyecto_son_validos(self):
        controlador_real = AyuntamientoController(
            ruta_informe=self.ruta_informe
        )
        avisos = controlador_real.cargar_avisos()
        self.assertGreaterEqual(len(avisos), 1)

        resultado = controlador_real.ejecutar_ciclo()
        self.assertIsNotNone(resultado["aviso"])
        self.assertIsNotNone(resultado["estado_control"])
        self.assertIn("aforo_actual", resultado["informe"])
        self.assertIn("estado_terraza", resultado["informe"])


if __name__ == "__main__":
    unittest.main()
