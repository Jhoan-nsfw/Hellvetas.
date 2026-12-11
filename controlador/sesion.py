"""Controlador de la sesión: ingresar, cerrar sesión y la foto del usuario que entró."""


class ControladorSesion:
    def __init__(self, datos):
        self.datos = datos

    def ingresar(self, usuario, clave):
        """Devuelve (usuario, mensaje). Si los datos son correctos, usuario trae nombre y perfil."""
        return self.datos.login(usuario, clave)

    def segundos_bloqueo(self, usuario):
        """Segundos que faltan para poder intentar de nuevo (después de 3 errores de contraseña)."""
        return self.datos.segundos_bloqueo(usuario)

    def cerrar_sesion(self, usuario):
        self.datos.registrar(usuario, "Cierre de sesión")

    def foto_de(self, usuario):
        return self.datos.foto_de(usuario)

    def cambiar_foto(self, usuario, foto, perfil, actor):
        """Devuelve un texto de error, o '' si se guardó."""
        return self.datos.cambiar_foto(usuario, foto, perfil, actor)
