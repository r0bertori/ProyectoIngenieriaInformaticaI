"""Controlador de la vista Analista Municipal (Ayuntamiento).

Conecta analista.ui con AyuntamientoController, GestorResiduos (S06) y Maqueta 2.5D.
"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox


class AnalistaController:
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
        self.abrir_maqueta_cb = abrir_maqueta_cb

        vista.set_usuario(
            f"{usuario['nombre']} {usuario.get('apellidos', '')}".strip(),
            nombre_rol,
        )
        vista.btnEnviarAviso.clicked.connect(self.enviar_aviso)
        if abrir_maqueta_cb is not None and hasattr(vista, "btnVerMaqueta"):
            vista.btnVerMaqueta.clicked.connect(abrir_maqueta_cb)

        self.timer = QTimer(vista)
        self.timer.timeout.connect(self.refrescar)
        self.timer.start(intervalo_ms)
        self.refrescar()

    def enviar_aviso(self):
        nivel_ui = self.vista.cmbNivelAviso.currentText()
        aviso = self.sistema.enviar_aviso_energetico(nivel_ui)
        self.vista.mostrar_ultimo_aviso(aviso)
        self.refrescar()
        QMessageBox.information(
            self.vista,
            "Aviso energético enviado",
            f"Consigna '{aviso.nivel_restriccion}' ({aviso.id_aviso}) enviada al bar y aplicada.",
        )

    def refrescar(self):
        # Si aún no hay lecturas en este arranque, generamos un paso inicial.
        if not self.sistema.ultimas_lecturas:
            self.sistema.procesar_paso()

        resultado = self.sistema.ultimo_resultado_ayuntamiento
        informe = resultado.get("informe") if resultado else None
        if informe is None:
            informe = self.sistema.ayuntamiento.generar_informe_estado_bar()

        lectura_s06 = self.sistema.ultimas_lecturas.get("S06")
        notifs = self.sistema.generador.residuos.obtener_notificaciones(limite=5)
        self.vista.actualizar_estado_bar(
            informe.get("aforo_actual"),
            informe.get("estado_terraza"),
            lectura_residuo=lectura_s06,
            notificaciones=notifs,
        )

        ultimo = self.sistema.ayuntamiento.obtener_ultimo_aviso() if self.sistema.ayuntamiento.ruta_avisos.exists() else None
        self.vista.mostrar_ultimo_aviso(ultimo)
