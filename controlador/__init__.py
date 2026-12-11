"""CONTROLADOR (la C de MVC).

Hace de puente entre las pantallas (vista) y la base de datos (modelo):
  - la vista le avisa lo que hizo el usuario (clic en «Guardar», «Buscar», «Bloquear»...),
  - el controlador pide al modelo que consulte o guarde, y
  - le devuelve a la vista el resultado o el mensaje de error.
Las pantallas nunca hablan directo con la base de datos.
"""
from modelo.datos import Datos, ErrorBD

from controlador.sesion import ControladorSesion
from controlador.inicio import ControladorInicio
from controlador.proyectos import ControladorProyectos
from controlador.actividades import ControladorActividades
from controlador.seguimientos import ControladorSeguimientos
from controlador.usuarios import ControladorUsuarios
from controlador.reportes import ControladorReportes
from controlador.bitacora import ControladorBitacora


class Controladores:
    """Junta todos los controladores. Crea el modelo (conexión a MySQL) una sola vez."""

    def __init__(self):
        datos = Datos()          # si MySQL no responde, lanza ErrorBD
        self.sesion = ControladorSesion(datos)
        self.inicio = ControladorInicio(datos)
        self.proyectos = ControladorProyectos(datos)
        self.actividades = ControladorActividades(datos)
        self.seguimientos = ControladorSeguimientos(datos)
        self.usuarios = ControladorUsuarios(datos)
        self.reportes = ControladorReportes(datos)
        self.bitacora = ControladorBitacora(datos)
