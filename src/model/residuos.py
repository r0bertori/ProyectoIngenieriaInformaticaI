"""Contenedores inteligentes de residuos (S06) y notificación de llenado a la plataforma municipal.
Autor: Peihao  |  Historia: [Modelo / Residuos]
Datos simulados: el nivel de llenado sube poco a poco y baja a 0 cuando la flota recoge el contenedor.
Cada lectura usa la estructura de model/lectura.py."""
import random
from datetime import datetime

from model.lectura import nueva_lectura


class ContenedorResiduos:
    """S06. Porcentaje de llenado (0-100) de un contenedor."""

    def __init__(self, contenedor_id="C01", inicial=20.0, paso_min=0.0, paso_max=3.0):
        self.contenedor_id = contenedor_id
        self.nivel = float(inicial)
        self.paso_min, self.paso_max = paso_min, paso_max

    def leer(self):
        self.nivel = min(100.0, self.nivel + random.uniform(self.paso_min, self.paso_max))
        return nueva_lectura("S06", int(round(self.nivel)), contenedor=self.contenedor_id)

    def vaciar(self):
        self.nivel = 0.0


class GestorResiduos:
    """Gestiona los contenedores y genera las notificaciones hacia la plataforma municipal de servicios.

    OJO: GeneradorLecturas indexa las lecturas por sensor_id; con más de un contenedor
    todas serían 'S06' y se pisarían. Por eso el valor por defecto es un solo contenedor."""

    UMBRAL_AVISO = 80  # % de llenado a partir del cual se avisa. VALOR PROVISIONAL: confirmar con el grupo.

    def __init__(self, contenedores=None, umbral_aviso=UMBRAL_AVISO):
        self.contenedores = contenedores or [ContenedorResiduos("C01")]
        self.umbral_aviso = umbral_aviso
        self.notificaciones = []
        self._avisados = set()  # contenedores ya avisados desde su última recogida

    def _notificar(self, contenedor_id, nivel, tipo, detalle):
        self.notificaciones.append({
            "momento": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "contenedor": contenedor_id,
            "nivel": nivel,
            "tipo": tipo,
            "detalle": detalle,
        })
        del self.notificaciones[:-200]  # solo nos quedamos con las últimas 200

    def obtener_notificaciones(self, limite=20):
        return self.notificaciones[-limite:]

    def leer(self):
        """Devuelve una lista con una lectura S06 por contenedor."""
        lecturas = []
        for c in self.contenedores:
            lectura = c.leer()
            nivel = lectura["valor"]
            if nivel >= self.umbral_aviso and c.contenedor_id not in self._avisados:
                self._avisados.add(c.contenedor_id)
                self._notificar(c.contenedor_id, nivel, "llenado",
                                f"Contenedor {c.contenedor_id} al {nivel} %")
            if nivel >= 100:
                c.vaciar()
                self._avisados.discard(c.contenedor_id)
                self._notificar(c.contenedor_id, 0, "recogida",
                                f"Contenedor {c.contenedor_id} recogido por la flota")
            lecturas.append(lectura)
        return lecturas
