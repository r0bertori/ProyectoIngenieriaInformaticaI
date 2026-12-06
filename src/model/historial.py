"""Lectura y guardado del historial de sensores en JSON (ultimos 3 dias).
Autor: Diego Enríquez  |  Historia: [Modelo / Historial]"""
import json
from datetime import date, timedelta

from rutas import DATA_DIR


class HistorialSensores:
    #Se va a encargar de la gestion de medidas y su guardado en src/data/historial.json

    def __init__(self, ruta=None):
        self.ruta = ruta if ruta is not None else DATA_DIR / "historial.json"
        self.datos = self.cargar()

    def cargar(self):
        if not self.ruta.exists():
            return {"simulado": True, "sensores": []}
        with open(self.ruta, "r", encoding="utf-8") as f:
            return json.load(f)

    def guardar(self):
        with open(self.ruta, "w", encoding="utf-8") as f:
            json.dump(self.datos, f, indent=2, ensure_ascii=False)

    def _buscar_o_crear_sensor(self, sensor_id):
        for sensor in self.datos["sensores"]:
            if sensor["sensor_id"] == sensor_id:
                return sensor
        nuevo = {"sensor_id": sensor_id, "lecturas": []}
        self.datos["sensores"].append(nuevo)
        return nuevo

    def guardar_lectura(self, lectura, escribir=True):
        sensor_id = lectura["sensor_id"]
        sensor = self._buscar_o_crear_sensor(sensor_id)

    # Guardamos fecha, hora, valor y campos extra sin repetir sensor_id dentro
        registro = dict(lectura)
        registro.pop("sensor_id", None)
        sensor["lecturas"].append(registro)

        if escribir:
            self.guardar()

    def guardar_lecturas(self, lista_lecturas):
        for lectura in lista_lecturas:
            self.guardar_lectura(lectura, escribir=False)
        self.guardar()

    def consultar_sensor(self, sensor_id, dias=3):
        fecha_limite = date.today() - timedelta(days=dias - 1)
        resultado = []

        for sensor in self.datos["sensores"]:
            if sensor["sensor_id"] == sensor_id:
                for lectura in sensor["lecturas"]:
                    fecha_lectura = date.fromisoformat(lectura["fecha"])
                    if fecha_lectura >= fecha_limite:
                        resultado.append(lectura)
                return resultado

        return resultado

    def consultar_todos(self, dias=3):
        resumen = {}
        for sensor in self.datos["sensores"]:
            sid = sensor["sensor_id"]
            resumen[sid] = self.consultar_sensor(sid, dias)
        return resumen

    def limpiar_antiguas(self, dias=3):
        fecha_limite = date.today() - timedelta(days=dias - 1)
        for sensor in self.datos["sensores"]:
            recientes = []
            for lectura in sensor["lecturas"]:
                if date.fromisoformat(lectura["fecha"]) >= fecha_limite:
                    recientes.append(lectura)
            sensor["lecturas"] = recientes
        self.guardar()


if __name__ == "__main__":
    from controller.simulador_controller import GeneradorLecturas

    historial = HistorialSensores()
    generador = GeneradorLecturas()

    lecturas = generador.generar_paso()
    historial.guardar_lecturas(lecturas)

    print("Lecturas guardadas para S01 (últimos 3 dias):")
    print(historial.consultar_sensor("S01", dias=3))