"""Módulo de administración de usuarios y roles de acceso (RF-10)."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from modelo.datos import puede_gestionar
from vista.estilos import *


class PUsuarios(Pantalla):
    mostrar_leyenda = False
    titulo = "Administración de usuarios"
    subtitulo = "Crea usuarios y asígnales un rol de acceso"

    def construir(self):
        izq = tarjeta(self.cuerpo)
        izq.pack(side="left", fill="both", expand=True)
        etiqueta(izq, "Usuarios registrados", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 6))
        marco, self.tabla = crear_tabla(izq, ("Usuario", "Nombre", "CI", "Rol", "Estado"),
                                        (80, 130, 75, 150, 75))
        marco.pack(fill="both", expand=True, padx=14)
        # primera columna con la foto de cada usuario
        self.tabla.configure(show="tree headings")
        self.tabla.column("#0", width=48, stretch=False, anchor="center")
        self.tabla.heading("#0", text="Foto")
        self.fotos = {}
        self.vacia = foto_vacia(24)
        self.foto_nueva = None
        acciones = tk.Frame(izq, bg="white")
        acciones.pack(fill="x", padx=14, pady=12)
        boton(acciones, "Bloquear", self.bloquear, False).pack(side="left")
        boton(acciones, "Desbloquear", self.desbloquear, False).pack(side="left", padx=8)
        boton(acciones, "Restablecer contraseña", self.restablecer, False).pack(side="left")
        boton(acciones, "Cambiar foto", self.cambiar_foto, False).pack(side="left")

        der = tarjeta(self.cuerpo, width=340)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        f = tk.Frame(der, bg="white")
        f.pack(fill="both", expand=True, padx=18, pady=14)
        etiqueta(f, "Nuevo usuario", True, TEXTO, 11).pack(anchor="w", pady=(0, 2))
        self.vars = {k: tk.StringVar() for k in ("nombre", "ci", "usuario", "correo", "clave")}
        for texto, clave, oculto in (("Nombre completo *", "nombre", False), ("CI *", "ci", False),
                                     ("Usuario *", "usuario", False), ("Correo *", "correo", False),
                                     ("Contraseña * (mínimo 6 caracteres)", "clave", True)):
            etiqueta(f, texto, True, TEXTO, 9).pack(anchor="w", pady=(6, 1))
            ttk.Entry(f, textvariable=self.vars[clave], show="•" if oculto else "").pack(fill="x", ipady=2)
        etiqueta(f, "Rol de acceso *", True, TEXTO, 9).pack(anchor="w", pady=(6, 1))
        self.c_rol = combo(f, self.ctrl.usuarios.roles_creables(self.nivel()), "", 34)
        self.c_rol.pack(fill="x")
        etiqueta(f, "Foto (opcional)", True, TEXTO, 9).pack(anchor="w", pady=(6, 1))
        fila = tk.Frame(f, bg="white")
        fila.pack(fill="x")
        boton(fila, "Elegir foto…", self.elegir_foto_nueva, False).pack(side="left")
        self.lbl_foto = etiqueta(fila, "Sin foto", color=GRIS, tam=9)
        self.lbl_foto.pack(side="left", padx=8)
        boton(f, "Crear usuario", self.crear).pack(side="bottom", fill="x")
        self.refrescar()

    def nivel(self):
        return self.app.usuario["perfil"]

    def refrescar(self):
        self.tabla.delete(*self.tabla.get_children())
        for u in self.ctrl.usuarios.lista():
            # el administrador solo ve y gestiona usuarios comunes; el super administrador, a todos
            if not puede_gestionar(self.nivel(), u["rol"]):
                continue
            estado = "Bloqueado" if (self.ctrl.usuarios.esta_bloqueado(u["usuario"]) or not u["activo"]) else "Activo"
            img = cargar_foto(u["foto"], 24) or self.vacia
            self.fotos[u["usuario"]] = img  # hay que guardar la imagen o Tkinter la borra
            self.tabla.insert("", "end", iid=u["usuario"], image=img,
                              values=(u["usuario"], u["nombre"], u["ci"], u["rol"], estado))

    def seleccionado(self):
        sel = self.tabla.selection()
        if not sel:
            messagebox.showinfo("Usuarios", "Selecciona un usuario de la lista.")
            return None
        return sel[0]

    def desbloquear(self):
        usuario = self.seleccionado()
        if not usuario:
            return
        error = self.ctrl.usuarios.desbloquear(usuario, self.app.usuario["usuario"])
        if error:
            messagebox.showwarning("Usuarios", error)
            return
        self.refrescar()

    def bloquear(self):
        usuario = self.seleccionado()
        if not usuario:
            return
        if not messagebox.askyesno("Bloquear usuario", f"¿Bloquear a «{usuario}»? No podrá entrar hasta que lo desbloquees."):
            return
        error = self.ctrl.usuarios.bloquear(usuario, self.nivel(), self.app.usuario["usuario"])
        if error:
            messagebox.showwarning("Usuarios", error)
            return
        self.refrescar()
        messagebox.showinfo("Usuarios", f"El usuario {usuario} quedó bloqueado.")

    def cambiar_foto(self):
        usuario = self.seleccionado()
        if not usuario:
            return
        foto, error = elegir_foto()
        if error:
            messagebox.showwarning("Foto", error)
            return
        if foto is None:
            return
        error = self.ctrl.usuarios.cambiar_foto(usuario, foto, self.nivel(), self.app.usuario["usuario"])
        if error:
            messagebox.showwarning("Foto", error)
            return
        self.refrescar()
        if usuario == self.app.usuario["usuario"]:  # cambió su propia foto: se actualiza la esquina
            self.app.barra.destroy()
            self.app.linea_barra.destroy()
            self.app.barra_usuario(self.app.contenido.master, self.app.usuario, antes=self.app.contenido)

    def elegir_foto_nueva(self):
        foto, error = elegir_foto()
        if error:
            messagebox.showwarning("Foto", error)
        elif foto:
            self.foto_nueva = foto
            self.lbl_foto.config(text="Foto lista")

    def restablecer(self):
        usuario = self.seleccionado()
        if not usuario:
            return
        nueva = simpledialog.askstring("Restablecer contraseña", f"Nueva contraseña para {usuario}:",
                                       show="•", parent=self)
        if nueva is None:
            return
        error = self.ctrl.usuarios.restablecer(usuario, nueva, self.nivel())
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        self.refrescar()
        messagebox.showinfo("Usuarios", "Contraseña restablecida.")

    def crear(self):
        v = self.vars
        error = self.ctrl.usuarios.crear(v["nombre"].get(), v["ci"].get(), v["usuario"].get(),
                                         v["correo"].get(), v["clave"].get(), self.c_rol.get(),
                                         self.nivel(), self.foto_nueva)
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        for var in v.values():
            var.set("")
        self.foto_nueva = None
        self.lbl_foto.config(text="Sin foto")
        self.refrescar()
        messagebox.showinfo("Usuarios", "Usuario creado.")
