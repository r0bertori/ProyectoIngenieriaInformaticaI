"""Avisos de emergencia desde el bar hacia Comisaría (seguridad) y Hospital (asistencia médica).
Autor: Peihao  |  Historia: [Vista - Emergencias]
Los avisos se guardan en memoria (no se persisten, igual que las lecturas simuladas)."""
from datetime import datetime

DESTINOS = ("comisaria", "hospital", "ambos")
# organizacion de usuarios.json -> canal del que recibe avisos
ORGANIZACION_A_DESTINO = {"Comisaría": "comisaria", "Hospital": "hospital"}


class AvisosEmergencia:
    def __init__(self):
        self.avisos = []
        self._siguiente_id = 1

    def registrar_aviso(self, sensor_id, descripcion, destino="ambos"):
        """Crea un aviso pendiente. 'destino' por defecto = 'ambos' hasta que el grupo decida el reparto."""
        if destino not in DESTINOS:
            raise ValueError(f"Destino no válido: {destino}")
        aviso = {
            "id": self._siguiente_id,
            "momento": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "sensor_id": sensor_id,
            "descripcion": descripcion,
            "destino": destino,
            "estado": "Pendiente",
            "atendido_por": "",
        }
        self._siguiente_id += 1
        self.avisos.append(aviso)
        del self.avisos[:-200]  # solo nos quedamos con los últimos 200
        return aviso

    def avisos_para(self, organizacion):
        """Avisos del canal de la organización (más recientes primero).
        Si la organización no es Comisaría ni Hospital (p. ej. vacía), devuelve todos."""
        destino = ORGANIZACION_A_DESTINO.get(organizacion)
        if destino is None:
            visibles = list(self.avisos)
        else:
            visibles = [a for a in self.avisos if a["destino"] in (destino, "ambos")]
        return list(reversed(visibles))

    def atender(self, aviso_id, atendido_por):
        """Marca el aviso como atendido. Devuelve True si existía y estaba pendiente."""
        for a in self.avisos:
            if a["id"] == aviso_id and a["estado"] == "Pendiente":
                a["estado"] = "Atendido"
                a["atendido_por"] = atendido_por
                return True
        return False
