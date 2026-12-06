"""Punto de entrada principal de El Bar de Moe (ZONEXIS).

Conecta login/registro, redirección por rol (Administrador, Gerente, Analista, Emergencias),
el coordinador central SistemaBar y la maqueta 2.5D interactiva.
Uso: python src/main.py [admin|gerente|analista|emergencias]
"""

from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

from controller.admin_controller import AdminController
from controller.analista_controller import AnalistaController
from controller.auth_controller import AuthController
from controller.emergencias_controller import EmergenciasController
from controller.gerente_controller import GerenteController
from controller.sistema_controller import SistemaBar
from model import usuario_model as um
from rutas import QSS_PATH, VIEWS_DIR
from view.admin_view import VentanaAdmin
from view.analista_view import VentanaAnalista
from view.gerente_view import VentanaGerente
from view.maqueta_bar_view import VentanaMaquetaBar
from view.vista_emergencias import VentanaEmergencias


class VentanaLogin(QWidget):
    def __init__(self, sistema=None):
        super().__init__()
        uic.loadUi(str(VIEWS_DIR / "login.ui"), self)
        self.auth = AuthController()
        self.sistema = sistema if sistema is not None else SistemaBar()
        self.ventana = None
        self.controlador = None
        self.ventana_maqueta = None

        # Limpiamos el mensaje de ejemplo del .ui al arrancar.
        self.lblErrorLogin.setText("")

        # Poblamos el combo de registro conservando solo roles auto-registrables (sin admin).
        self.cmbRegRol.clear()
        for texto, rol, organizacion in um.PERFILES[1:]:
            self.cmbRegRol.addItem(texto, (rol, organizacion))

        self.btnEntrar.clicked.connect(self.intentar_login)
        self.txtLoginPassword.returnPressed.connect(self.intentar_login)
        self.btnRegistrarse.clicked.connect(self.intentar_registro)

    def _mensaje_login(self, texto, ok=False):
        color = "#3FB68B" if ok else "#E5574F"
        self.lblErrorLogin.setStyleSheet(f"color: {color};")
        self.lblErrorLogin.setText(texto)

    def intentar_login(self):
        usuario = self.auth.login(
            self.txtLoginUsuario.text(),
            self.txtLoginPassword.text(),
        )
        if not usuario:
            return self._mensaje_login("DNI o contraseña incorrectos.", ok=False)
        self._mensaje_login("", ok=True)
        self.abrir_vista(usuario)

    def intentar_registro(self):
        datos_rol = self.cmbRegRol.currentData()
        rol, organizacion = datos_rol
        nombre_completo = self.txtRegNombre.text().strip()
        partes = nombre_completo.split(maxsplit=1)
        nombre = partes[0] if partes else ""
        apellidos = partes[1] if len(partes) > 1 else ""

        ok, texto = self.auth.registrar(
            self.txtRegDni.text(),
            nombre,
            apellidos,
            self.txtRegTelefono.text(),
            self.txtRegPassword.text(),
            rol,
            organizacion,
        )
        if ok:
            self.tabLogin.setCurrentIndex(0)
            self.txtLoginUsuario.setText(self.txtRegDni.text().strip().upper())
            self.txtLoginPassword.clear()
            for campo in (
                self.txtRegNombre,
                self.txtRegDni,
                self.txtRegTelefono,
                self.txtRegPassword,
            ):
                campo.clear()
            self._mensaje_login(texto, ok=True)
        else:
            QMessageBox.warning(self, "Error en el registro", texto)

    def abrir_maqueta(self):
        if self.ventana_maqueta is not None and self.ventana_maqueta.isVisible():
            self.ventana_maqueta.raise_()
            self.ventana_maqueta.activateWindow()
            return
        self.ventana_maqueta = VentanaMaquetaBar(sistema=self.sistema)
        self.ventana_maqueta.show()

    def abrir_vista(self, usuario):
        vista_ui = self.auth.vista_para_rol(usuario["rol"])
        nombre_rol = self.auth.nombre_rol(usuario["rol"])

        if vista_ui == "admin.ui":
            self.ventana = VentanaAdmin()
            self.controlador = AdminController(self.ventana, usuario, nombre_rol)
        elif vista_ui == "gerente.ui":
            self.ventana = VentanaGerente(
                aforo_maximo=self.sistema.aforo_maximo,
                umbral_co2=self.sistema.umbral_co2,
            )
            self.controlador = GerenteController(
                self.ventana,
                self.sistema,
                usuario,
                nombre_rol,
                abrir_maqueta_cb=self.abrir_maqueta,
            )
        elif vista_ui == "analista.ui":
            self.ventana = VentanaAnalista(aforo_maximo=self.sistema.aforo_maximo)
            self.controlador = AnalistaController(
                self.ventana,
                self.sistema,
                usuario,
                nombre_rol,
                abrir_maqueta_cb=self.abrir_maqueta,
            )
        elif vista_ui == "emergencias.ui":
            self.controlador = EmergenciasController(
                self.sistema.avisos_emergencia,
                usuario,
            )
            self.ventana = VentanaEmergencias(self.controlador)
            self.ventana.set_usuario(
                f"{usuario['nombre']} {usuario.get('apellidos', '')}".strip(),
                nombre_rol,
            )
        else:
            QMessageBox.information(
                self,
                "Rol no reconocido",
                f"No hay vista asociada para el rol '{usuario.get('rol')}'.",
            )
            return

        self.ventana.btnCerrarSesion.clicked.connect(self.cerrar_sesion)
        self.txtLoginPassword.clear()
        self.hide()
        self.ventana.show()

    def cerrar_sesion(self):
        if self.ventana_maqueta is not None:
            self.ventana_maqueta.close()
            self.ventana_maqueta = None
        if self.ventana is not None:
            self.ventana.close()
            self.ventana = None
            self.controlador = None
        self.show()


def main():
    app = QApplication(sys.argv)
    if QSS_PATH.exists():
        app.setStyleSheet(QSS_PATH.read_text(encoding="utf-8"))

    login = VentanaLogin()

    # Atajo opcional por línea de comandos: python src/main.py [admin|gerente|analista|emergencias]
    if len(sys.argv) > 1:
        rol_arg = sys.argv[1].strip().lower()
        rol_buscado = "administrador" if rol_arg == "admin" else rol_arg
        usuario_demo = next(
            (u for u in um.cargar_usuarios() if u.get("rol") == rol_buscado),
            None,
        )
        if usuario_demo is not None:
            login.abrir_vista(usuario_demo)
        else:
            login.show()
    else:
        login.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
