"""Gestión de usuarios y auditoría de los JSON. Autor: Rodrigo | Historia: [Vista - Administrador]"""

import json
from datetime import datetime

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QTableWidgetItem,
)

from model import usuario_model as um
from rutas import DATA_DIR

CAMPOS = ("dni", "nombre", "apellidos", "telefono", "rol", "organizacion")


class _DialogoAltaUsuario(QDialog):
    """Diálogo auxiliar cuando admin.ui no incluye campos inline de alta."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Alta de usuario")
        self.setMinimumWidth(380)

        layout = QFormLayout(self)
        self.txtDni = QLineEdit()
        self.txtDni.setPlaceholderText("12345678Z")
        self.txtNombre = QLineEdit()
        self.txtApellidos = QLineEdit()
        self.txtTelefono = QLineEdit()
        self.txtTelefono.setPlaceholderText("600123456")
        self.txtPassword = QLineEdit()
        self.txtPassword.setEchoMode(QLineEdit.EchoMode.Password)
        self.cmbRol = QComboBox()
        for texto, rol, organizacion in um.PERFILES:
            self.cmbRol.addItem(texto, (rol, organizacion))

        layout.addRow("DNI:", self.txtDni)
        layout.addRow("Nombre:", self.txtNombre)
        layout.addRow("Apellidos:", self.txtApellidos)
        layout.addRow("Teléfono:", self.txtTelefono)
        layout.addRow("Contraseña:", self.txtPassword)
        layout.addRow("Rol:", self.cmbRol)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addRow(botones)


class AdminController:
    def __init__(self, vista, usuario, nombre_rol):
        self.vista = vista
        self.usuario = usuario
        vista.set_usuario(
            f"{usuario['nombre']} {usuario.get('apellidos', '')}".strip(),
            nombre_rol,
        )
        vista.cmbRol.clear()
        for texto, rol, organizacion in um.PERFILES:
            vista.cmbRol.addItem(texto, (rol, organizacion))
        vista.btnAltaUsuario.clicked.connect(self.alta)
        vista.btnBajaUsuario.clicked.connect(self.baja)
        vista.btnCambiarRol.clicked.connect(self.cambiar_rol)
        vista.btnActualizar.clicked.connect(self.refrescar)
        self.refrescar()

    # ---- utilidades ----
    def _mensaje(self, texto, ok=True):
        if hasattr(self.vista, "lblMensajeAdmin"):
            color = "#3FB68B" if ok else "#E5574F"
            self.vista.lblMensajeAdmin.setStyleSheet(f"color: {color};")
            self.vista.lblMensajeAdmin.setText(texto)
            return
        if ok:
            QMessageBox.information(self.vista, "Administrador", texto)
        else:
            QMessageBox.warning(self.vista, "Administrador", texto)

    def _dni_seleccionado(self):
        fila = self.vista.tblUsuarios.currentRow()
        if fila < 0:
            return None
        item = self.vista.tblUsuarios.item(fila, 0)
        return item.text() if item else None

    # ---- acciones ----
    def alta(self):
        v = self.vista
        if hasattr(v, "txtDni"):
            rol, organizacion = v.cmbRol.currentData()
            dni = v.txtDni.text()
            nombre = v.txtNombre.text()
            apellidos = v.txtApellidos.text()
            telefono = v.txtTelefono.text()
            password = v.txtPassword.text()
        else:
            dlg = _DialogoAltaUsuario(v)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            rol, organizacion = dlg.cmbRol.currentData()
            dni = dlg.txtDni.text()
            nombre = dlg.txtNombre.text()
            apellidos = dlg.txtApellidos.text()
            telefono = dlg.txtTelefono.text()
            password = dlg.txtPassword.text()

        try:
            um.crear_usuario(dni, nombre, apellidos, telefono, password, rol, organizacion)
        except ValueError as error:
            return self._mensaje(str(error), ok=False)

        if hasattr(v, "txtDni"):
            for campo in (v.txtDni, v.txtNombre, v.txtApellidos, v.txtTelefono, v.txtPassword):
                campo.clear()
        self.refrescar()
        self._mensaje("Usuario creado correctamente.")

    def baja(self):
        dni = self._dni_seleccionado()
        if not dni:
            return self._mensaje("Selecciona un usuario de la tabla.", ok=False)
        if dni == self.usuario["dni"]:
            return self._mensaje("No puedes darte de baja a ti mismo.", ok=False)
        try:
            um.eliminar_usuario(dni)
        except ValueError as error:
            return self._mensaje(str(error), ok=False)
        self.refrescar()
        self._mensaje("Usuario eliminado.")

    def cambiar_rol(self):
        dni = self._dni_seleccionado()
        if not dni:
            return self._mensaje("Selecciona un usuario de la tabla.", ok=False)
        if dni == self.usuario["dni"]:
            return self._mensaje("No puedes cambiar tu propio rol.", ok=False)
        rol, organizacion = self.vista.cmbRol.currentData()
        try:
            um.cambiar_rol(dni, rol, organizacion)
        except ValueError as error:
            return self._mensaje(str(error), ok=False)
        self.refrescar()
        self._mensaje("Rol actualizado.")

    # ---- datos en pantalla ----
    def refrescar(self):
        usuarios = um.cargar_usuarios()
        tabla = self.vista.tblUsuarios
        tabla.setRowCount(len(usuarios))
        columnas = tabla.columnCount()
        for fila, u in enumerate(usuarios):
            if columnas == 4:
                nombre_completo = f"{u.get('nombre', '')} {u.get('apellidos', '')}".strip()
                org = u.get("organizacion", "")
                rol_texto = f"{u.get('rol', '')} ({org})" if org else u.get("rol", "")
                valores = (u.get("dni", ""), nombre_completo, u.get("telefono", ""), rol_texto)
                for col, val in enumerate(valores):
                    tabla.setItem(fila, col, QTableWidgetItem(str(val)))
            else:
                for col, campo in enumerate(CAMPOS[:columnas]):
                    tabla.setItem(fila, col, QTableWidgetItem(str(u.get(campo, ""))))
        self.vista.txtAuditoria.setPlainText(self.auditar())

    def auditar(self):
        """Resumen de cada fichero de data/: tamaño, última modificación y si el JSON es válido."""
        lineas = []
        for ruta in sorted(DATA_DIR.glob("*.json")):
            try:
                with open(ruta, encoding="utf-8") as f:
                    json.load(f)
                estado = "válido"
            except (OSError, ValueError):
                estado = "ERROR: JSON no válido"
            modificado = datetime.fromtimestamp(ruta.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
            lineas.append(f"{ruta.name:<28} {ruta.stat().st_size:>7} B   {modificado}   {estado}")
        return "\n".join(lineas)
