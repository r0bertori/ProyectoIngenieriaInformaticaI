"""Generador de lecturas simuladas para todos los sensores del bar (S01-S10).
Autor: Roberto  |  Historia: [Controlador / Simulación]
Entrega al resto de la aplicación la misma estructura que tendrían los datos reales."""

import json
import random

from model.consumo_bar import ConsumoBar
from model.lectura import nueva_lectura
from model.residuos import ContenedorResiduos, GestorResiduos
from model.sensores_bar import SensorAforo, SensorCO2, SensorHumo, SensorRuido
from rutas import DATA_DIR


class SensorTerraza:
    """S05. Estado binario de la terraza: 1 = Abierta, 0 = Cerrada."""

    def __init__(self, abierta=True):
        self.abierta = bool(abierta)

    def leer(self):
        return nueva_lectura("S05", 1 if self.abierta else 0)


class SensorTemperaturaHumedad:
    """S10. Temperatura en °C (valor) y humedad relativa (%) siguiendo sensores.json."""

    def __init__(self, temp_inicial=22.5, humedad_inicial=52):
        self.temperatura = float(temp_inicial)
        self.humedad = float(humedad_inicial)

    def leer(self, temperatura_objetivo=None, climatizacion_encendida=True):
        if climatizacion_encendida and temperatura_objetivo is not None:
            objetivo = float(temperatura_objetivo)
        else:
            objetivo = 25.5

        # Se aproxima gradualmente a la consigna térmica con pequeña variación realista.
        delta = (objetivo - self.temperatura) * 0.25 + random.uniform(-0.3, 0.3)
        self.temperatura = round(max(16.0, min(32.0, self.temperatura + delta)), 1)
        self.humedad = int(
            round(max(30.0, min(80.0, self.humedad + random.uniform(-1.5, 1.5))))
        )
        return nueva_lectura("S10", self.temperatura, humedad=self.humedad)


class GeneradorLecturas:
    def __init__(self, ruta_config=None):
        ruta_cfg = ruta_config if ruta_config is not None else DATA_DIR / "config.json"
        with open(ruta_cfg, encoding="utf-8") as f:
            parametros = json.load(f)["parametros_activos"]
        self.aforo_maximo = parametros["aforo_maximo"]
        self.umbral_co2 = parametros["umbral_co2_ppm"]

        # S01-S04: módulos de Peihao
        self.sensores = [
            SensorAforo(self.aforo_maximo),
            SensorHumo(),
            SensorCO2(self.umbral_co2),
            SensorRuido(),
        ]
        # S05 y S10: terraza y clima interior
        self.sensor_terraza = SensorTerraza(abierta=True)
        self.sensor_temp_hum = SensorTemperaturaHumedad()
        # S06: módulo de residuos (Peihao)
        self.residuos = GestorResiduos(
            [ContenedorResiduos("C01", inicial=35.0, paso_min=1.0, paso_max=4.0)]
        )
        # S07-S09: módulo de Diego
        self.consumo = ConsumoBar()

    def set_terraza_abierta(self, abierta):
        self.sensor_terraza.abierta = bool(abierta)

    def generar_paso(self, control_energetico=None):
        """Devuelve una lectura por sensor: S01..S10."""
        lecturas = [s.leer() for s in self.sensores]
        lecturas.append(self.sensor_terraza.leer())
        lecturas += self.residuos.leer()
        lecturas += self.consumo.leer()

        if control_energetico is not None:
            lectura_s10 = self.sensor_temp_hum.leer(
                temperatura_objetivo=control_energetico.temperatura_objetivo,
                climatizacion_encendida=control_energetico.climatizacion_encendida,
            )
        else:
            lectura_s10 = self.sensor_temp_hum.leer()
        lecturas.append(lectura_s10)

        return sorted(lecturas, key=lambda l: l["sensor_id"])
