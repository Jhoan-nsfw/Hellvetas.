"""Controlador de la bitácora: lee los registros de la tabla auditoria."""


class ControladorBitacora:
    def __init__(self, datos):
        self.datos = datos

    def registros(self):
        return self.datos.bitacora()
