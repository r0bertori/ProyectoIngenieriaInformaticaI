"""Vista del Analista Municipal (PyQt). Autor: Roberto | Historia: [Vista - Analista Municipal]"""

from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import QPushButton, QTableWidgetItem, QWidget

from rutas import VIEWS_DIR

COLOR_OK = QColor(63, 182, 139)
COLOR_AVISO = QColor(220, 161, 53)
COLOR_CRITICO = QColor(229, 87, 79)


class VentanaAnalista(QWidget):
    def __init__(self, aforo_maximo=60):
        super().__init__()
        uic.loadUi(str(VIEWS_DIR / "analista.ui"), self)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.aforo_maximo = aforo_maximo
        self.barAforo.setMaximum(aforo_maximo)

        # Añadimos opción crítica y botón para inspeccionar la maqueta 2.5D en tiempo real.
        if self.cmbNivelAviso.findText("Restricción crítica") < 0:
            self.cmbNivelAviso.addItem("Restricción crítica")
        self.btnVerMaqueta = QPushButton("Ver Maqueta 2.5D")
        self.layoutEnviarAviso.addWidget(self.btnVerMaqueta)

    def set_usuario(self, nombre, rol):
        self.lblNombreUsuario.setText(nombre)
        self.lblRolUsuario.setText(rol)

    def actualizar_estado_bar(self, aforo, estado_terraza, lectura_residuo=None, notificaciones=None):
        """Actualiza las tarjetas de aforo, terraza y la tabla de contenedores S06."""
        if aforo is None:
            self.lblAforoValor.setText(f"-- / {self.aforo_maximo}")
            self.barAforo.setValue(0)
        else:
            valor = int(aforo)
            self.lblAforoValor.setText(f"{valor} / {self.aforo_maximo}")
            self.barAforo.setValue(min(valor, self.aforo_maximo))

        self.lblTerrazaValor.setText(str(estado_terraza or "Sin datos"))
        if estado_terraza == "Abierta":
            self.lblTerrazaValor.setStyleSheet("color: #3FB68B;")
        elif estado_terraza == "Cerrada":
            self.lblTerrazaValor.setStyleSheet("color: #E5574F;")
        else:
            self.lblTerrazaValor.setStyleSheet("color: #dca135;")

        filas = []
        if lectura_residuo is not None:
            nivel = int(lectura_residuo.get("valor", 0))
            cid = lectura_residuo.get("contenedor", "C01")
            if nivel >= 95:
                estado, color = "Lleno", COLOR_CRITICO
            elif nivel >= 80:
                estado, color = "Casi lleno (aviso flota)", COLOR_AVISO
            else:
                estado, color = "Normal", COLOR_OK
            filas.append((f"Contenedor {cid} (S06)", f"{nivel} %", estado, color))

        for notif in reversed((notificaciones or [])[-3:]):
            filas.append((
                f"Evento {notif.get('contenedor', 'C01')}",
                f"{notif.get('nivel', 0)} %",
                notif.get("detalle", ""),
                COLOR_AVISO if notif.get("tipo") == "llenado" else COLOR_OK,
            ))

        self.tblContenedores.setRowCount(len(filas))
        for fila, (nombre_c, llenado, estado, color) in enumerate(filas):
            self.tblContenedores.setItem(fila, 0, QTableWidgetItem(nombre_c))
            self.tblContenedores.setItem(fila, 1, QTableWidgetItem(llenado))
            item_estado = QTableWidgetItem(estado)
            item_estado.setForeground(QBrush(color))
            self.tblContenedores.setItem(fila, 2, item_estado)

    def mostrar_ultimo_aviso(self, aviso):
        if aviso is None:
            self.lblUltimoAviso.setText("Último aviso enviado: Ninguno")
            return
        self.lblUltimoAviso.setText(
            f"Último aviso enviado: {aviso.id_aviso} · nivel {aviso.nivel_restriccion.upper()} "
            f"({aviso.fecha})"
        )
