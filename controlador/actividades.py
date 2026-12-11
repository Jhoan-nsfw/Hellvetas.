"""Controlador de actividades: consultar, crear y actualizar estado y avance."""


class ControladorActividades:
    def __init__(self, datos):
        self.datos = datos

    def lista(self):
        return self.datos.actividades

    def de_proyecto(self, codigo):
        return self.datos.actividades_de(codigo)

    def responsables(self):
        return self.datos.personas()

    def guardar(self, codigo, descripcion, fecha, id_responsable):
        return self.datos.guardar_actividad(codigo, descripcion, fecha, id_responsable)

    def actualizar(self, id_actividad, estado, avance):
        return self.datos.actualizar_actividad(id_actividad, estado, avance)
