"""Evaluación de alertas a partir de lecturas y algunos datos de config.json.
Autor: Diego Enríquez  |  Historia: [Modelo / Alertas]"""
import json

from rutas import DATA_DIR


class GestorAlertas:
    def __init__(self, ruta_config=None, ruta_alertas=None):
        self.ruta_config = ruta_config if ruta_config is not None else DATA_DIR / "config.json"
        self.ruta_alertas = ruta_alertas if ruta_alertas is not None else DATA_DIR / "alertas.json"
        self.aforo_maximo, self.umbral_co2 = self.cargar_umbrales()
        self.alertas = self.cargar_alertas()

    def cargar_umbrales(self):
        with open(self.ruta_config, "r", encoding="utf-8") as f:
            parametros = json.load(f)["parametros_activos"]
        return parametros["aforo_maximo"], parametros["umbral_co2_ppm"]

    def cargar_alertas(self):
        if not self.ruta_alertas.exists():
            return []
        with open(self.ruta_alertas, "r", encoding="utf-8") as f:
            return json.load(f)

    def guardar_alertas(self):
        with open(self.ruta_alertas, "w", encoding="utf-8") as f:
            json.dump(self.alertas, f, indent=2, ensure_ascii=False)

    def evaluar_lectura(self, lectura):
        sensor_id = lectura["sensor_id"]
        valor = lectura["valor"]
        tipo = None
        nivel = None
        mensaje = None

        if sensor_id == "S01" and valor > self.aforo_maximo:
            tipo = "Aforo"
            nivel = "Alta"
            mensaje = f"Aforo superado: {valor} / {self.aforo_maximo} personas"
        elif sensor_id == "S02" and valor == 1:
            tipo = "Humo"
            nivel = "Critica"
            mensaje = "Humo detectado en el local"
        elif sensor_id == "S03" and valor > self.umbral_co2:
            tipo = "CO2"
            nivel = "Alta"
            mensaje = f"CO2 por encima del umbral: {valor} ppm (max {self.umbral_co2} ppm)"

        if tipo is None:
            return None

        return {
            "sensor_id": sensor_id,
            "fecha": lectura["fecha"],
            "hora": lectura["hora"],
            "tipo": tipo,
            "nivel": nivel,
            "valor": valor,
            "mensaje": mensaje,
        }

    def evaluar_lecturas(self, lista_lecturas, guardar=True):
        nuevas = []
        for lectura in lista_lecturas:
            alerta = self.evaluar_lectura(lectura)
            if alerta is not None:
                nuevas.append(alerta)
                self.alertas.append(alerta)

        if nuevas and guardar:
            self.guardar_alertas()
        return nuevas

    def obtener_alertas(self, limite=None):
        if limite is not None:
            return self.alertas[-limite:]
        return list(self.alertas)

    def limpiar_alertas(self):
        self.alertas = []
        self.guardar_alertas()


if __name__ == "__main__":
    from model.lectura import nueva_lectura

    gestor = GestorAlertas()
    lecturas_prueba = [
        nueva_lectura("S01", 63),
        nueva_lectura("S02", 1),
        nueva_lectura("S03", 850),
        nueva_lectura("S04", 70),
    ]

    nuevas = gestor.evaluar_lecturas(lecturas_prueba, guardar=False)
    print("Alertas detectadas:", len(nuevas))
    for a in nuevas:
        print(f"[{a['hora']}] {a['nivel']} - {a['tipo']} ({a['sensor_id']}): {a['mensaje']}")