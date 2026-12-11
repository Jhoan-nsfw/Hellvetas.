"""Controlador de proyectos: consultar, buscar, crear y actualizar."""


class ControladorProyectos:
    def __init__(self, datos):
        self.datos = datos

    def lista(self):
        return self.datos.proyectos

    def obtener(self, codigo):
        return self.datos.proyecto(codigo)

    def buscar(self, texto, estado, departamento):
        return self.datos.buscar_proyectos(texto, estado, departamento)

    def municipios(self):
        return self.datos.municipios()

    def responsables(self):
        return self.datos.personas()

    def guardar(self, formulario, id_proyecto=None):
        """Crea un proyecto (id_proyecto=None) o actualiza uno. Devuelve '' o el mensaje de error."""
        return self.datos.guardar_proyecto(formulario, id_proyecto)
