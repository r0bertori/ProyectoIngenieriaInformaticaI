"""Vista del Gerente del bar (PyQt). Autor: Rodrigo | Historia: [Vista - Gerente]"""

from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QTableWidgetItem, QWidget

from rutas import VIEWS_DIR

COLOR_OK = QColor(63, 182, 139)
COLOR_ALTA = QColor(220, 161, 53)
COLOR_CRITICA = QColor(229, 87, 79)


class VentanaGerente(QWidget):
    def __init__(self, aforo_maximo=60, umbral_co2=800):
        super().__init__()
        uic.loadUi(str(VIEWS_DIR / "gerente.ui"), self)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.aforo_maximo = aforo_maximo
        self.umbral_co2 = umbral_co2
        self.barAforo.setMaximum(aforo_maximo)
        self.lblCo2Umbral.setText(f"Umbral: {umbral_co2} ppm")

        # Barra de acciones del Sprint 3 (energía, terraza, SOS S11 y maqueta 2.5D).
        barra = QFrame()
        barra.setObjectName("panelAviso")
        h_barra = QHBoxLayout(barra)
        h_barra.setContentsMargins(14, 8, 14, 8)
        h_barra.setSpacing(10)

        self.lblEstadoEnergia = QLabel("Energía: Iluminación completa · Clima 22.0 °C")
        self.lblEstadoEnergia.setStyleSheet("color: #E8EDF5; font-weight: 600;")
        h_barra.addWidget(self.lblEstadoEnergia, stretch=1)

        self.btnTerraza = QPushButton("Terraza (S05): Abierta")
        h_barra.addWidget(self.btnTerraza)

        self.btnSOS = QPushButton("Emergencia SOS (S11)")
        self.btnSOS.setStyleSheet("background-color: #E5574F; color: #FFFFFF;")
        h_barra.addWidget(self.btnSOS)

        self.btnVerMaqueta = QPushButton("Ver Maqueta 2.5D")
        h_barra.addWidget(self.btnVerMaqueta)

        self.layoutPrincipal.insertWidget(1, barra)

    def set_usuario(self, nombre, rol):
        self.lblNombreUsuario.setText(nombre)
        self.lblRolUsuario.setText(rol)

    def actualizar(self, v, alertas=None, estado_energia=None, ultimo_aviso=None):
        """Rellena todas las tarjetas en tiempo real, alertas y estado energético."""
        aforo = int(v["S01"]["valor"])
        self.lblAforoValor.setText(f"{aforo} / {self.aforo_maximo}")
        self.barAforo.setValue(min(aforo, self.aforo_maximo))

        co2 = v["S03"]["valor"]
        self.lblCo2Valor.setText(f"{co2} ppm")
        self.lblCo2Valor.setStyleSheet(
            "color: #E5574F;" if co2 > self.umbral_co2 else "color: #dca135;"
        )

        humo = bool(v["S02"]["valor"])
        self.lblHumoValor.setText("Humo detectado" if humo else "Sin detección")
        self.lblHumoValor.setStyleSheet(
            "color: #E5574F;" if humo else "color: #3FB68B;"
        )

        if "S04" in v:
            self.lblRuidoValor.setText(f"{v['S04']['valor']} dB")

        if "S10" in v:
            temp = v["S10"]["valor"]
            hum = v["S10"].get("humedad", "--")
            self.lblTempHumValor.setText(f"{temp} °C / {hum} %")

        if "S07" in v:
            self.lblConsumoValor.setText(f"{v['S07']['valor']} kW")

        if "S05" in v:
            abierta = v["S05"]["valor"] == 1
            self.lblTerrazaValor.setText("Abierta" if abierta else "Cerrada")
            self.lblTerrazaValor.setStyleSheet(
                "color: #3FB68B;" if abierta else "color: #E5574F;"
            )
            self.btnTerraza.setText(f"Terraza (S05): {'Abierta' if abierta else 'Cerrada'}")

        self.lblAlcoholValor.setText(f"{v['S08']['valor']} consumiciones hoy")
        self.lblMaquinasValor.setText(f"Operativas, recaudación al {v['S09']['valor']} %")

        if estado_energia is not None:
            luz_no = "ON" if estado_energia["iluminacion"]["no_esencial"] else "OFF (restringida)"
            clima = estado_energia["climatizacion"]
            clima_txt = f"{clima['temperatura_objetivo']:.1f} °C" if clima["encendida"] else "OFF"
            nivel_txt = f" [{ultimo_aviso.nivel_restriccion.upper()}]" if ultimo_aviso else ""
            self.lblEstadoEnergia.setText(
                f"Control Energético{nivel_txt} · Luz no esencial: {luz_no} · Clima: {clima_txt}"
            )

        if alertas is not None:
            recientes = list(reversed(alertas[-15:]))
            self.tblAlertas.setRowCount(len(recientes))
            for fila, a in enumerate(recientes):
                self.tblAlertas.setItem(fila, 0, QTableWidgetItem(str(a.get("hora", ""))))
                self.tblAlertas.setItem(fila, 1, QTableWidgetItem(str(a.get("tipo", ""))))
                self.tblAlertas.setItem(fila, 2, QTableWidgetItem(str(a.get("mensaje", ""))))
                nivel = str(a.get("nivel", "Activa"))
                item_estado = QTableWidgetItem(nivel)
                color = COLOR_CRITICA if nivel == "Critica" else COLOR_ALTA
                item_estado.setForeground(QBrush(color))
                self.tblAlertas.setItem(fila, 3, item_estado)

    def actualizar_historial(self, sensor_id, registros):
        """Rellena la pestaña Historial con las lecturas guardadas de un sensor."""
        recientes = list(reversed(registros[-50:]))
        self.tblHistorial.setRowCount(len(recientes))
        unidades = {
            "S01": "personas",
            "S02": "",
            "S03": "ppm",
            "S04": "dB",
            "S07": "kW",
            "S10": "°C",
        }
        unidad = unidades.get(sensor_id, "")
        for fila, reg in enumerate(recientes):
            self.tblHistorial.setItem(fila, 0, QTableWidgetItem(str(reg.get("fecha", ""))))
            self.tblHistorial.setItem(fila, 1, QTableWidgetItem(str(reg.get("hora", ""))))
            val = reg.get("valor", "")
            if sensor_id == "S02":
                texto = "Humo detectado" if val == 1 else "Sin detección"
            elif sensor_id == "S10" and "humedad" in reg:
                texto = f"{val} °C / {reg['humedad']} %"
            else:
                texto = f"{val} {unidad}".strip()
            self.tblHistorial.setItem(fila, 2, QTableWidgetItem(texto))
