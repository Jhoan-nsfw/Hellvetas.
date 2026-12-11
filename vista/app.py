"""VISTA - ventana principal del programa (menú lateral y barra de usuario).

Se ejecuta desde la carpeta de arriba:  python main.py
Esta ventana no habla con la base de datos: le pide todo al controlador (self.ctrl).
"""
import tkinter as tk
from tkinter import messagebox

from controlador import Controladores, ErrorBD
from modelo.datos import PERMISOS
from vista import estilos
from vista.estilos import *
from vista.publico import Publico
from vista.login import Login
from vista.inicio import PInicio
from vista.proyectos import PProyectos
from vista.actividades import PActividades
from vista.avances import PAvances
from vista.seguimiento import PSeguimiento
from vista.reportes import PReportes
from vista.usuarios import PUsuarios
from vista.bitacora import PBitacora


PANTALLAS = {"Inicio": PInicio, "Proyectos": PProyectos, "Actividades": PActividades,
             "Avances": PAvances, "Seguimiento": PSeguimiento, "Reportes": PReportes,
             "Usuarios": PUsuarios, "Bitácora": PBitacora}
ETIQUETAS = {"Avances": "Estado y avances", "Seguimiento": "Consulta y seguimiento",
             "Bitácora": "Bitácora de accesos"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Seguimiento de Proyectos – HELVETAS Bolivia")
        self.geometry("1100x680")
        self.minsize(980, 600)
        self.configure(bg=FONDO)
        self.withdraw()  # la ventana se muestra solo si la base de datos responde
        try:
            self.ctrl = Controladores()   # crea el modelo y se conecta a MySQL
        except ErrorBD as e:
            messagebox.showerror("No se pudo abrir el sistema", str(e))
            self.destroy()
            raise SystemExit(1)
        self.deiconify()
        self.usuario = None
        self.mostrar_publico()

    def report_callback_exception(self, tipo, valor, rastro):
        # cualquier error inesperado se muestra en una ventana en vez de cerrar el programa
        messagebox.showerror("Ocurrió un error", f"{tipo.__name__}: {valor}")

    def limpiar(self):
        for w in self.winfo_children():
            w.destroy()

    def usar_tema(self, nivel):
        estilos.set_tema(nivel)
        aplicar_estilos(self)

    # ------------------------------------------------------------ pantallas
    def mostrar_publico(self):
        self.usar_tema("Usuario")
        self.limpiar()
        Publico(self, self).pack(fill="both", expand=True)

    def mostrar_login(self):
        self.usar_tema("Usuario")
        self.limpiar()
        Login(self, self).pack(fill="both", expand=True)

    def ir_acceso(self):
        """Botón «Iniciar sesión» del sitio público: si ya había entrado, vuelve a su panel."""
        if self.usuario:
            self.ingresar(self.usuario)
        else:
            self.mostrar_login()

    def cerrar_sesion(self):
        self.ctrl.sesion.cerrar_sesion(self.usuario["usuario"])
        self.usuario = None
        self.mostrar_publico()

    def ingresar(self, usuario):
        self.usuario = usuario
        self.usar_tema(usuario["perfil"])  # el color cambia según el tipo de usuario
        T = estilos.TEMA
        self.limpiar()
        menu = tk.Frame(self, bg=T["color"], width=220)
        menu.pack(side="left", fill="y")
        menu.pack_propagate(False)

        # Logo de Helvetas arriba del menú (del mismo color que el menú)
        self.logo_menu = cargar_logo(T["logo"])
        if self.logo_menu:
            tk.Label(menu, image=self.logo_menu, bg=T["color"]).pack(pady=(18, 14))
        else:
            tk.Label(menu, text="HELVETAS", bg=T["color"], fg="white",
                     font=("Helvetica", 14, "bold")).pack(anchor="w", padx=20, pady=(18, 14))

        self.botones = {}
        for nombre in PERMISOS[usuario["perfil"]]:
            b = tk.Button(menu, text=ETIQUETAS.get(nombre, nombre), anchor="w", relief="flat",
                          bg=T["color"], fg="#FBEAEA", activebackground=T["hover"],
                          activeforeground="white", font=FUENTE, padx=20, pady=9, bd=0,
                          cursor="hand2", command=lambda n=nombre: self.ir(n))
            b.pack(fill="x")
            self.botones[nombre] = b
        pie = tk.Frame(menu, bg=T["color"])
        pie.pack(side="bottom", fill="x", padx=20, pady=16)
        tk.Label(pie, text=f"Entraste como\n{usuario['perfil'] if usuario['perfil'] != 'Usuario' else 'Solo consulta'}",
                 bg=T["color"], fg=T["suave"], font=("Helvetica", 9), justify="left").pack(anchor="w")

        derecha = tk.Frame(self, bg=FONDO)
        derecha.pack(side="left", fill="both", expand=True)
        self.barra_usuario(derecha, usuario)
        self.contenido = tk.Frame(derecha, bg=FONDO)
        self.contenido.pack(fill="both", expand=True)
        self.ir("Inicio")

    def barra_usuario(self, padre, usuario, antes=None):
        """Barra de arriba: sitio público a la izquierda y, en la esquina, el usuario con su rol."""
        T = estilos.TEMA
        self.barra = tk.Frame(padre, bg="white")
        barra = self.barra
        barra.pack(fill="x", **({"before": antes} if antes else {}))
        self.linea_barra = tk.Frame(padre, bg=T["dorado"], height=3)
        self.linea_barra.pack(fill="x", **({"before": antes} if antes else {}))
        tk.Button(barra, text="← Ver sitio público", command=self.mostrar_publico, bg="white", fg=T["color"],
                  activebackground="white", activeforeground=T["oscuro"], relief="flat", bd=0,
                  font=FUENTE_B, cursor="hand2").pack(side="left", padx=18, pady=10)
        tk.Button(barra, text="Cerrar sesión", command=self.cerrar_sesion, bg="white", fg=T["color"],
                  relief="solid", bd=1, font=FUENTE_B, padx=10, pady=3,
                  cursor="hand2").pack(side="right", padx=18)
        rol = "Solo consulta" if usuario["perfil"] == "Usuario" else usuario["perfil"]
        quien = tk.Frame(barra, bg="white")
        quien.pack(side="right", padx=(0, 14))
        tk.Label(quien, text=usuario["nombre"], bg="white", fg=TEXTO, font=FUENTE_B).pack(anchor="e")
        tk.Label(quien, text=rol.upper(), bg=T["color"], fg=T["dorado"] if T["dorado"] != T["color"] else "white",
                 font=("Helvetica", 7, "bold"), padx=6).pack(anchor="e")
        cambiar = tk.Label(quien, text="Cambiar foto", bg="white", fg=T["color"], cursor="hand2",
                           font=("Helvetica", 8, "underline"))
        cambiar.pack(anchor="e")
        cambiar.bind("<Button-1>", lambda e: self.cambiar_mi_foto())
        self.foto_barra = cargar_foto(self.ctrl.sesion.foto_de(usuario["usuario"]), 32)
        if self.foto_barra:  # si tiene foto se muestra; si no, un círculo con sus iniciales
            avatar = tk.Label(barra, image=self.foto_barra, bg="white", cursor="hand2")
        else:
            iniciales = "".join(p[0] for p in usuario["nombre"].split()[:2]).upper()
            avatar = tk.Canvas(barra, width=34, height=34, bg="white", highlightthickness=0, cursor="hand2")
            avatar.create_oval(1, 1, 33, 33, fill=T["color"], outline="")
            avatar.create_text(17, 17, text=iniciales, fill=T["dorado"] if T["dorado"] != T["color"] else "white",
                               font=("Helvetica", 10, "bold"))
        avatar.pack(side="right", padx=(0, 8))
        avatar.bind("<Button-1>", lambda e: self.cambiar_mi_foto())

    def cambiar_mi_foto(self):
        foto, error = elegir_foto()
        if error:
            messagebox.showwarning("Foto", error)
            return
        if foto is None:
            return
        error = self.ctrl.sesion.cambiar_foto(self.usuario["usuario"], foto, self.usuario["perfil"],
                                        self.usuario["usuario"])
        if error:
            messagebox.showwarning("Foto", error)
            return
        self.barra.destroy()
        self.linea_barra.destroy()
        self.barra_usuario(self.contenido.master, self.usuario, antes=self.contenido)

    def ir(self, nombre):
        T = estilos.TEMA
        for n, b in self.botones.items():
            b.config(bg=T["activo"] if n == nombre else T["color"],
                     fg="white" if n == nombre else "#FBEAEA")
        for w in self.contenido.winfo_children():
            w.destroy()
        PANTALLAS[nombre](self.contenido, self).pack(fill="both", expand=True)
