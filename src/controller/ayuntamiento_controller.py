"""Recepción de avisos energéticos enviados por el Ayuntamiento."""

from datetime import datetime
import json
from pathlib import Path

from model.aviso_energetico import AvisoEnergetico
from model.control_energetico import ControlEnergetico
from rutas import DATA_DIR


class AyuntamientoController:
    """Lee y procesa las consignas energéticas del Ayuntamiento."""

    TEMPERATURA_HABITUAL = 22.0

    def __init__(
        self,
        ruta_avisos=None,
        ruta_historial=None,
        ruta_informe=None,
        control_energetico=None,
    ):
        self.ruta_avisos = (
            Path(ruta_avisos)
            if ruta_avisos is not None
            else DATA_DIR / "avisos_energeticos.json"
        )

        self.ruta_historial = (
            Path(ruta_historial)
            if ruta_historial is not None
            else DATA_DIR / "historial.json"
        )

        self.ruta_informe = (
            Path(ruta_informe)
            if ruta_informe is not None
            else DATA_DIR / "informe_ayuntamiento.json"
        )

        self.control_energetico = (
            control_energetico
            if control_energetico is not None
            else ControlEnergetico()
        )

    def cargar_avisos(self):
        """Lee el JSON y devuelve una lista de objetos AvisoEnergetico."""

        with open(self.ruta_avisos, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        if not isinstance(datos, dict) or not isinstance(
            datos.get("avisos"), list
        ):
            raise ValueError(
                "El archivo debe contener una lista llamada 'avisos'."
            )

        avisos = []

        for indice, datos_aviso in enumerate(datos["avisos"]):
            try:
                aviso = AvisoEnergetico.from_dict(datos_aviso)
                avisos.append(aviso)
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(
                    f"Error en el aviso de la posición {indice}: {error}"
                ) from error

        return avisos

    def registrar_aviso(self, aviso):
        """Valida y guarda un nuevo aviso energético enviado por el Ayuntamiento."""

        if isinstance(aviso, AvisoEnergetico):
            aviso_valido = aviso
        else:
            aviso_valido = AvisoEnergetico.from_dict(aviso)

        avisos = self.cargar_avisos() if self.ruta_avisos.exists() else []
        avisos.append(aviso_valido)

        self.ruta_avisos.parent.mkdir(parents=True, exist_ok=True)
        with open(self.ruta_avisos, "w", encoding="utf-8") as archivo:
            json.dump(
                {"avisos": [item.to_dict() for item in avisos]},
                archivo,
                indent=4,
                ensure_ascii=False,
            )

        return aviso_valido

    def obtener_ultimo_aviso(self):
        """Devuelve el último aviso recibido o None si no hay avisos."""

        avisos = self.cargar_avisos()

        if not avisos:
            return None

        return avisos[-1]

    def aplicar_ultimo_aviso(self, control_energetico=None):
        """
        Lee el último aviso del Ayuntamiento y aplica
        las restricciones a los dispositivos del bar.
        """

        aviso = self.obtener_ultimo_aviso()

        # No hay restricciones pendientes
        if aviso is None:
            return None

        control = (
            control_energetico
            if control_energetico is not None
            else self.control_energetico
        )

        # Aplicar restricciones de iluminación manteniendo la esencial activa
        control.controlar_iluminacion(
            esencial=True,
            no_esencial=not aviso.apagar_iluminacion_no_esencial,
        )

        # Aplicar restricciones de climatización
        if aviso.limitar_climatizacion:
            if aviso.temperatura_objetivo is not None:
                control.controlar_climatizacion(
                    encendida=True,
                    temperatura=aviso.temperatura_objetivo,
                )
            else:
                control.controlar_climatizacion(encendida=False)
        else:
            # Recuperar la configuración habitual
            control.controlar_climatizacion(
                encendida=True,
                temperatura=self.TEMPERATURA_HABITUAL,
            )

        return control.obtener_estado()

    def generar_informe_estado_bar(self):
        """Genera un informe JSON con el aforo y el estado de la terraza."""

        with open(self.ruta_historial, "r", encoding="utf-8") as archivo:
            historial = json.load(archivo)

        valores = {}

        for sensor in historial.get("sensores", []):
            sensor_id = sensor.get("sensor_id")

            if sensor_id in ("S01", "S05"):
                lecturas = sensor.get("lecturas", [])
                valores[sensor_id] = lecturas[-1] if lecturas else None

        lectura_aforo = valores.get("S01")
        lectura_terraza = valores.get("S05")

        aforo = (
            lectura_aforo.get("valor")
            if isinstance(lectura_aforo, dict)
            else None
        )

        if not isinstance(lectura_terraza, dict):
            terraza = "Sin datos"
        elif lectura_terraza.get("valor") == 1:
            terraza = "Abierta"
        else:
            terraza = "Cerrada"

        informe = {
            "fecha_envio": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "aforo_actual": aforo,
            "estado_terraza": terraza,
        }

        self.ruta_informe.parent.mkdir(parents=True, exist_ok=True)
        with open(self.ruta_informe, "w", encoding="utf-8") as archivo:
            json.dump(informe, archivo, indent=4, ensure_ascii=False)

        return informe

    def ejecutar_ciclo(self, control_energetico=None):
        """
        Ejecuta el flujo completo: aplica el último aviso energético recibido
        y envía al Ayuntamiento el informe con aforo y estado de la terraza.
        """

        aviso = self.obtener_ultimo_aviso()
        estado_control = self.aplicar_ultimo_aviso(control_energetico)
        informe = self.generar_informe_estado_bar()

        return {
            "aviso": aviso.to_dict() if aviso else None,
            "estado_control": estado_control,
            "informe": informe,
        }