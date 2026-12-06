"""Coordinador central del sistema del bar para interconectar todo el Sprint 3.

Conecta en un único flujo compartido:
- Generación de lecturas (S01-S10) y residuos (S06)
- Persistencia de historial (HistorialSensores)
- Evaluación de alertas (GestorAlertas) y canal de emergencias (AvisosEmergencia + S11)
- Consignas energéticas y envío de informe al Ayuntamiento (AyuntamientoController + ControlEnergetico)
"""

from controller.ayuntamiento_controller import AyuntamientoController
from controller.simulador_controller import GeneradorLecturas
from model.alertas import GestorAlertas
from model.avisos_emergencia import AvisosEmergencia
from model.control_energetico import ControlEnergetico
from model.historial import HistorialSensores
from model.lectura import nueva_lectura


DESTINO_POR_SENSOR = {
    "S01": "comisaria",
    "S02": "ambos",
    "S03": "hospital",
    "S11": "ambos",
}


class SistemaBar:
    """Mantiene el estado compartido entre las vistas de Gerente, Analista, Emergencias y Maqueta."""

    def __init__(
        self,
        ruta_config=None,
        ruta_historial=None,
        ruta_alertas=None,
        ruta_avisos_energia=None,
        ruta_informe=None,
    ):
        self.control_energetico = ControlEnergetico()
        self.generador = GeneradorLecturas(ruta_config=ruta_config)
        self.historial = HistorialSensores(ruta=ruta_historial)
        self.gestor_alertas = GestorAlertas(
            ruta_config=ruta_config,
            ruta_alertas=ruta_alertas,
        )
        self.avisos_emergencia = AvisosEmergencia()
        self.ayuntamiento = AyuntamientoController(
            ruta_avisos=ruta_avisos_energia,
            ruta_historial=ruta_historial,
            ruta_informe=ruta_informe,
            control_energetico=self.control_energetico,
        )

        self.ultimas_lecturas = {}
        self.ultimo_resultado_ayuntamiento = None
        self._sensores_en_alerta = set()

        # Aplicamos consigna inicial si existía en avisos_energeticos.json
        if self.ayuntamiento.ruta_avisos.exists():
            self.ayuntamiento.aplicar_ultimo_aviso(self.control_energetico)

    @property
    def aforo_maximo(self):
        return self.generador.aforo_maximo

    @property
    def umbral_co2(self):
        return self.generador.umbral_co2

    @property
    def terraza_abierta(self):
        return self.generador.sensor_terraza.abierta

    def set_terraza_abierta(self, abierta):
        self.generador.set_terraza_abierta(abierta)
        lectura_s05 = self.generador.sensor_terraza.leer()
        self.ultimas_lecturas["S05"] = lectura_s05
        self.historial.guardar_lectura(lectura_s05)
        self.ultimo_resultado_ayuntamiento = self.ayuntamiento.ejecutar_ciclo(
            self.control_energetico
        )
        return lectura_s05

    def enviar_aviso_energetico(self, nivel_ui):
        """Convierte la selección de la vista Analista en un AvisoEnergetico real y lo aplica."""
        mapa = {
            "Normal": {
                "nivel_restriccion": "normal",
                "apagar_iluminacion_no_esencial": False,
                "limitar_climatizacion": False,
                "temperatura_objetivo": None,
            },
            "Reducir consumo": {
                "nivel_restriccion": "moderado",
                "apagar_iluminacion_no_esencial": True,
                "limitar_climatizacion": True,
                "temperatura_objetivo": 23.5,
            },
            "Restricción alta": {
                "nivel_restriccion": "alto",
                "apagar_iluminacion_no_esencial": True,
                "limitar_climatizacion": True,
                "temperatura_objetivo": 24.0,
            },
            "Restricción crítica": {
                "nivel_restriccion": "critico",
                "apagar_iluminacion_no_esencial": True,
                "limitar_climatizacion": True,
                "temperatura_objetivo": None,
            },
        }
        config = mapa.get(nivel_ui, mapa["Normal"])
        aviso_existente = self.ayuntamiento.cargar_avisos() if self.ayuntamiento.ruta_avisos.exists() else []
        nuevo_id = f"AV{len(aviso_existente) + 1:03d}"
        from datetime import date

        aviso = self.ayuntamiento.registrar_aviso(
            {
                "id_aviso": nuevo_id,
                "fecha": date.today().isoformat(),
                **config,
            }
        )
        self.ultimo_resultado_ayuntamiento = self.ayuntamiento.ejecutar_ciclo(
            self.control_energetico
        )
        return aviso

    def activar_sos(self, origen="Gerente"):
        """Dispara el pulsador de emergencia S11 y lo envía a Comisaría y Hospital."""
        lectura_sos = nueva_lectura("S11", 1)
        self.ultimas_lecturas["S11"] = lectura_sos
        self.historial.guardar_lectura(lectura_sos)
        aviso = self.avisos_emergencia.registrar_aviso(
            "S11",
            f"Botón SOS activado desde el bar ({origen})",
            "ambos",
        )
        return aviso

    def procesar_paso(self):
        """Ejecuta un ciclo completo: sensores -> historial -> alertas -> emergencias -> ayuntamiento."""
        lecturas = self.generador.generar_paso(self.control_energetico)
        self.ultimas_lecturas = {l["sensor_id"]: l for l in lecturas}

        # 1. Persistir en historial.json
        self.historial.guardar_lecturas(lecturas)

        # 2. Evaluar alertas y propagar nuevas incidencias al canal de emergencias
        nuevas_alertas = self.gestor_alertas.evaluar_lecturas(lecturas, guardar=True)
        sensores_con_alerta_ahora = {a["sensor_id"] for a in nuevas_alertas}

        for alerta in nuevas_alertas:
            sid = alerta["sensor_id"]
            if sid not in self._sensores_en_alerta:
                destino = DESTINO_POR_SENSOR.get(sid, "ambos")
                self.avisos_emergencia.registrar_aviso(sid, alerta["mensaje"], destino)

        self._sensores_en_alerta = sensores_con_alerta_ahora

        # 3. Aplicar consignas del Ayuntamiento y enviar informe de aforo/terraza
        self.ultimo_resultado_ayuntamiento = self.ayuntamiento.ejecutar_ciclo(
            self.control_energetico
        )
        return self.ultimas_lecturas
