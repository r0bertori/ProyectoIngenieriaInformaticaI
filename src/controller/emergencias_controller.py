"""Controlador de la vista Emergencias. Autor: Peihao | Historia: [Vista - Emergencias]"""


class EmergenciasController:
    def __init__(self, avisos, usuario):
        self.avisos = avisos      # instancia de AvisosEmergencia (compartida con el resto de la app)
        self.usuario = usuario    # dict de usuarios.json

    def avisos_visibles(self):
        return self.avisos.avisos_para(self.usuario.get("organizacion", ""))

    def canal(self):
        org = self.usuario.get("organizacion", "")
        return f"Canal: {org}" if org else "Canal: todos"

    def atender(self, aviso_id):
        quien = f'{self.usuario.get("nombre", "")} {self.usuario.get("apellidos", "")}'.strip()
        return self.avisos.atender(aviso_id, quien)
