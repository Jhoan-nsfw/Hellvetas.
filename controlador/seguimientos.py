"""Controlador de seguimientos: historial de cada proyecto y registro de un avance nuevo."""


class ControladorSeguimientos:
    def __init__(self, datos):
        self.datos = datos

    def de_proyecto(self, codigo):
        return self.datos.seguimientos_de(codigo)

    def consultar(self, proyecto, departamento, responsable, estado, desde):
        return self.datos.seguimiento(proyecto, departamento, responsable, estado, desde)

    def registrar(self, codigo, avance, observacion, estado, id_usuario):
        return self.datos.registrar_seguimiento(codigo, avance, observacion, estado, id_usuario)
