"""Vista de Emergencias (PyQt). Autor: Peihao | Historia: [Vista - Emergencias]"""

from PyQt6 import uic
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import QMessageBox, QTableWidgetItem, QWidget

from rutas import VIEWS_DIR

TEXTO_DESTINO = {"comisaria": "Comisaría", "hospital": "Hospital", "ambos": "Comisaría y Hospital"}
COLOR_PENDIENTE = QColor(229, 87, 79)   # mismos colores que la tabla de alertas del Gerente
COLOR_ATENDIDO = QColor(63, 182, 139)


class VentanaEmergencias(QWidget):
    def __init__(self, controlador, intervalo_ms=2000):
        super().__init__()
        uic.loadUi(str(VIEWS_DIR / "emergencias.ui"), self)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.controlador = controlador
        self.btnAtender.clicked.connect(self._atender)
        self.actualizar()

        if intervalo_ms and intervalo_ms > 0:
            self._timer = QTimer(self)
            self._timer.timeout.connect(self.actualizar)
            self._timer.start(intervalo_ms)

    def set_usuario(self, nombre, rol):
        self.lblNombreUsuario.setText(nombre)
        self.lblRolUsuario.setText(rol)

    def _aviso_seleccionado(self):
        fila = self.tblAvisos.currentRow()
        item = self.tblAvisos.item(fila, 0) if fila >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def actualizar(self):
        """Vuelve a pintar la tabla con los avisos del canal del usuario, conservando la selección."""
        avisos = self.controlador.avisos_visibles()
        self.lblCanal.setText(self.controlador.canal())
        seleccionado = self._aviso_seleccionado()
        tabla = self.tblAvisos
        tabla.setRowCount(len(avisos))
        for fila, a in enumerate(avisos):
            celdas = [a["momento"][11:], a["sensor_id"], a["descripcion"],
                      TEXTO_DESTINO[a["destino"]], a["estado"]]
            for col, texto in enumerate(celdas):
                tabla.setItem(fila, col, QTableWidgetItem(texto))
            tabla.item(fila, 0).setData(Qt.ItemDataRole.UserRole, a["id"])
            color = COLOR_PENDIENTE if a["estado"] == "Pendiente" else COLOR_ATENDIDO
            tabla.item(fila, 4).setForeground(QBrush(color))
            if a["id"] == seleccionado:
                tabla.selectRow(fila)

    def _atender(self):
        aviso_id = self._aviso_seleccionado()
        if aviso_id is None:
            QMessageBox.information(self, "Avisos", "Selecciona un aviso de la tabla.")
            return
        self.controlador.atender(aviso_id)
        self.actualizar()
