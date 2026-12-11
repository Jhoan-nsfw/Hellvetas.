"""Controlador del Inicio y del sitio público: cifras generales y noticias."""


class ControladorInicio:
    def __init__(self, datos):
        self.datos = datos

    def resumen_estados(self):
        return self.datos.resumen_estados()

    def resumen_departamentos(self):
        return self.datos.resumen_departamentos()

    def noticias(self):
        return self.datos.noticias()
