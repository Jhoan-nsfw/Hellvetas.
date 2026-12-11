"""Controlador de usuarios: crear, bloquear, desbloquear, restablecer contraseña y cambiar foto."""


class ControladorUsuarios:
    def __init__(self, datos):
        self.datos = datos

    def lista(self):
        return self.datos.lista_usuarios()

    def roles_creables(self, perfil):
        return self.datos.roles_creables(perfil)

    def esta_bloqueado(self, usuario):
        return self.datos.esta_bloqueado(usuario)

    def crear(self, nombre, ci, usuario, correo, clave, rol, perfil_creador, foto=None):
        return self.datos.crear_usuario(nombre, ci, usuario, correo, clave, rol, perfil_creador, foto)

    def bloquear(self, usuario, perfil_actor, actor):
        return self.datos.bloquear(usuario, perfil_actor, actor)

    def desbloquear(self, usuario, actor):
        """Quita el bloqueo y lo anota en la bitácora. Devuelve '' o el mensaje de error."""
        error = self.datos.desbloquear(usuario)
        if not error:
            self.datos.registrar(usuario, "Usuario desbloqueado por " + actor)
        return error

    def restablecer(self, usuario, nueva_clave, perfil_actor):
        return self.datos.restablecer_clave(usuario, nueva_clave, perfil_actor)

    def cambiar_foto(self, usuario, foto, perfil_actor, actor):
        return self.datos.cambiar_foto(usuario, foto, perfil_actor, actor)
