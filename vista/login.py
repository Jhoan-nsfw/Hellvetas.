"""Pantalla de inicio de sesión: fondo rojo, logo de Helvetas al centro y bloqueo con cuenta regresiva."""
import tkinter as tk
from tkinter import ttk

from vista.estilos import *


class Login(tk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, bg=ROJO)
        self.app = app
        self.after_id = None
        self.usuario_bloqueado = ""

        # Bloque centrado: primero el logo, debajo el formulario
        centro = tk.Frame(self, bg=ROJO)
        centro.place(relx=0.5, rely=0.5, anchor="center")

        self.logo = cargar_logo("logo_login.png")
        if self.logo:
            tk.Label(centro, image=self.logo, bg=ROJO).pack(pady=(0, 18))
        else:  # si falta el archivo del logo, se muestra el nombre en texto
            tk.Label(centro, text="HELVETAS", bg=ROJO, fg="white",
                     font=("Helvetica", 34, "bold")).pack()
            tk.Label(centro, text="BOLIVIA", bg=ROJO, fg=ROSA,
                     font=("Helvetica", 12, "bold")).pack(pady=(0, 18))

        f = tk.Frame(centro, bg="white", padx=32, pady=24)
        f.pack()

        tk.Button(f, text="← Volver al sitio", command=app.mostrar_publico, bg="white", fg=ROJO,
                  activebackground="white", activeforeground=ROJO_OSCURO, relief="flat", bd=0,
                  font=FUENTE_B, cursor="hand2").pack(anchor="w", pady=(0, 8))
        tk.Label(f, text="Iniciar sesión", bg="white", fg=TEXTO,
                 font=("Helvetica", 15, "bold")).pack(anchor="w")
        tk.Label(f, text="Ingresa con tu usuario y contraseña.", bg="white", fg=GRIS,
                 font=FUENTE).pack(anchor="w", pady=(0, 8))

        self.error = tk.Label(f, text="", bg="white", fg=ERROR, font=FUENTE_B,
                              wraplength=290, justify="left", anchor="w")
        self.error.pack(anchor="w", fill="x")
        self.cuenta = tk.Label(f, text="", bg="white", fg=ROJO,
                               font=("Helvetica", 22, "bold"), anchor="w")
        self.cuenta.pack(anchor="w", fill="x")

        tk.Label(f, text="Usuario", bg="white", fg=TEXTO,
                 font=FUENTE_B).pack(anchor="w", pady=(4, 2))
        self.var_usuario = tk.StringVar()
        self.entrada_u = ttk.Entry(f, textvariable=self.var_usuario, width=34, font=FUENTE)
        self.entrada_u.pack(ipady=4)

        tk.Label(f, text="Contraseña", bg="white", fg=TEXTO,
                 font=FUENTE_B).pack(anchor="w", pady=(10, 2))
        self.var_clave = tk.StringVar()
        self.entrada_c = ttk.Entry(f, textvariable=self.var_clave, show="•", width=34, font=FUENTE)
        self.entrada_c.pack(ipady=4)

        self.var_ver = tk.BooleanVar(value=False)
        tk.Checkbutton(f, text="Mostrar contraseña", variable=self.var_ver, bg="white",
                       activebackground="white", font=FUENTE, fg=GRIS,
                       command=self.alternar_clave).pack(anchor="w", pady=(6, 12))

        self.boton = tk.Button(f, text="Ingresar", command=self.ingresar, bg=ROJO_OSCURO, fg="white",
                               activebackground="#5E1212", activeforeground="white", relief="flat",
                               disabledforeground="#E8C9C9",
                               font=("Helvetica", 11, "bold"), pady=8, cursor="hand2")
        self.boton.pack(fill="x")

        tk.Label(self, text="Sistema de seguimiento de proyectos · Prototipo académico · Unifranz",
                 bg=ROJO, fg=ROSA, font=("Helvetica", 9)).place(relx=0.5, rely=0.96, anchor="s")

        self.entrada_u.focus_set()
        self.entrada_u.bind("<Return>", lambda e: self.entrada_c.focus_set())
        self.entrada_c.bind("<Return>", lambda e: self.ingresar())
        self.bind("<Destroy>", self.al_cerrar)

    def alternar_clave(self):
        self.entrada_c.config(show="" if self.var_ver.get() else "•")

    def al_cerrar(self, evento):
        # al cambiar de pantalla se detiene el contador
        if evento.widget is self and self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None

    def ingresar(self):
        usuario, mensaje = self.app.ctrl.sesion.ingresar(self.var_usuario.get(), self.var_clave.get())
        if usuario:
            self.app.ingresar(usuario)
            return
        self.error.config(text=mensaje)
        self.var_clave.set("")
        if self.app.ctrl.sesion.segundos_bloqueo(self.var_usuario.get()) > 0:
            self.iniciar_cuenta(self.var_usuario.get())
        else:
            self.entrada_c.focus_set()

    # ---- bloqueo temporal con cuenta regresiva ----
    def iniciar_cuenta(self, usuario):
        self.usuario_bloqueado = usuario
        self.boton.config(state="disabled")
        self.entrada_u.config(state="disabled")
        self.entrada_c.config(state="disabled")
        self.actualizar_cuenta()

    def actualizar_cuenta(self):
        segundos = self.app.ctrl.sesion.segundos_bloqueo(self.usuario_bloqueado)
        if segundos > 0:
            minutos, seg = divmod(segundos, 60)
            self.error.config(text="Demasiados intentos fallidos. Podrás volver a ingresar en:")
            self.cuenta.config(text=f"{minutos:02d}:{seg:02d}")
            self.after_id = self.after(1000, self.actualizar_cuenta)
        else:
            self.after_id = None
            self.cuenta.config(text="")
            self.error.config(text="Ya puedes intentarlo de nuevo.")
            self.boton.config(state="normal")
            self.entrada_u.config(state="normal")
            self.entrada_c.config(state="normal")
            self.entrada_c.focus_set()
