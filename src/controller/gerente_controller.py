"""Conecta el sistema del bar con la vista del Gerente (tiempo real, historial, alertas y SOS).
Autor: Rodrigo | Historia: [Vista - Gerente]"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox

SENSOR_POR_COMBO = {
    "Aforo": "S01",
    "CO2": "S03",
    "Humo": "S02",
    "Ruido": "S04",
    "Temperatura y humedad": "S10",
    "Consumo": "S07",
}


class GerenteController:
    def __init__(
        self,
        vista,
        sistema,
        usuario,
        nombre_rol,
        abrir_maqueta_cb=None,
        intervalo_ms=2000,
    ):
        self.vista = vista
        self.sistema = sistema
        vista.set_usuario(
            f"{usuario['nombre']} {usuario.get('apellidos', '')}".strip(),
            nombre_rol,
        )

        vista.btnTerraza.clicked.connect(self.alternar_terraza)
        vista.btnSOS.clicked.connect(self.enviar_sos)
        if abrir_maqueta_cb is not None:
            vista.btnVerMaqueta.clicked.connect(abrir_maqueta_cb)
        vista.cmbSensor.currentTextChanged.connect(self.refrescar_historial)

        self.timer = QTimer(vista)
        self.timer.timeout.connect(self.actualizar)
        self.timer.start(intervalo_ms)
        self.actualizar()

    def alternar_terraza(self):
        nuevo_estado = not self.sistema.terraza_abierta
        self.sistema.set_terraza_abierta(nuevo_estado)
        self._pintar_estado()

    def enviar_sos(self):
        aviso = self.sistema.activar_sos(origen="Gerente")
        QMessageBox.warning(
            self.vista,
            "Aviso de emergencia enviado",
            f"Se ha enviado la alerta SOS #{aviso['id']} a Comisaría y Hospital.",
        )

    def refrescar_historial(self):
        nombre_sensor = self.vista.cmbSensor.currentText()
        sensor_id = SENSOR_POR_COMBO.get(nombre_sensor, "S01")
        registros = self.sistema.historial.consultar_sensor(sensor_id, dias=3)
        self.vista.actualizar_historial(sensor_id, registros)

    def _pintar_estado(self):
        lecturas = self.sistema.ultimas_lecturas
        alertas = self.sistema.gestor_alertas.obtener_alertas(limite=20)
        estado_energia = self.sistema.control_energetico.obtener_estado()
        ultimo_aviso = (
            self.sistema.ayuntamiento.obtener_ultimo_aviso()
            if self.sistema.ayuntamiento.ruta_avisos.exists()
            else None
        )
        self.vista.actualizar(lecturas, alertas, estado_energia, ultimo_aviso)
        self.refrescar_historial()

    def actualizar(self):
        self.sistema.procesar_paso()
        self._pintar_estado()
