"""Módulo de proyectos: consulta, registro y actualización (RF-01, RF-02, RF-03)."""
import tkinter as tk
from tkinter import ttk, messagebox

from modelo.datos import DEPARTAMENTOS, ESTADOS_PROYECTO, TAMANOS, puede_editar
from vista.estilos import *


def bolivianos(n):
    """480000 -> '480.000'"""
    return f"{int(n):,}".replace(",", ".")


class FormProyecto(tk.Toplevel):
    def __init__(self, padre, ctrl, proyecto, al_guardar):
        super().__init__(padre)
        self.ctrl = ctrl
        self.proyecto = proyecto  # None = proyecto nuevo
        self.al_guardar = al_guardar
        self.title("Actualizar proyecto" if proyecto else "Registrar proyecto")
        self.configure(bg="white", padx=24, pady=20)
        self.resizable(False, False)
        self.transient(padre)

        p = proyecto or {}
        self.municipios = {m["etiqueta"]: m["id"] for m in ctrl.proyectos.municipios()}
        self.personas = {x["etiqueta"]: x["id"] for x in ctrl.proyectos.responsables()}

        def etiqueta_de(mapa, id_valor):
            return next((k for k, v in mapa.items() if v == id_valor), "")

        self.v = {"nombre": tk.StringVar(value=p.get("nombre", "")),
                  "presupuesto": tk.StringVar(value=str(p.get("presupuesto", ""))),
                  "inicio": tk.StringVar(value=p.get("inicio", "")),
                  "fin": tk.StringVar(value=p.get("fin", "")),
                  "avance": tk.StringVar(value=str(p.get("avance", 0)))}

        etiqueta(self, "Los campos con * son obligatorios.", color=GRIS).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        def fila(r, texto, widget, col=0, span=1):
            etiqueta(self, texto, True).grid(row=r, column=col, columnspan=span, sticky="w",
                                             pady=(6, 0), padx=(0, 18))
            widget.grid(row=r + 1, column=col, columnspan=span, sticky="ew", padx=(0, 18), pady=(2, 0))
            return widget

        fila(1, "Nombre del proyecto *", ttk.Entry(self, textvariable=self.v["nombre"], width=70), 0, 2)
        self.c_tam = fila(3, "Tamaño *", combo(self, TAMANOS, p.get("tamano", TAMANOS[0]), 30))
        fila(3, "Presupuesto (Bs) *", ttk.Entry(self, textvariable=self.v["presupuesto"], width=34), 1)
        self.c_mun = fila(5, "Municipio *", combo(self, list(self.municipios), etiqueta_de(
            self.municipios, p.get("id_municipio")), 30))
        self.c_per = fila(5, "Responsable *", combo(self, list(self.personas), etiqueta_de(
            self.personas, p.get("id_usuario")), 32), 1)
        fila(7, "Fecha de inicio * (dd/mm/aaaa)", ttk.Entry(self, textvariable=self.v["inicio"], width=30))
        fila(7, "Fecha de fin * (dd/mm/aaaa)", ttk.Entry(self, textvariable=self.v["fin"], width=34), 1)
        fila(9, "Avance (%) *", ttk.Entry(self, textvariable=self.v["avance"], width=30))
        self.c_est = fila(9, "Estado *", combo(self, ESTADOS_PROYECTO,
                                               p.get("estado", "En ejecucion"), 32), 1)

        botones = tk.Frame(self, bg="white")
        botones.grid(row=12, column=0, columnspan=2, sticky="e", pady=(20, 0))
        boton(botones, "Cancelar", self.destroy, False).pack(side="left", padx=(0, 10))
        boton(botones, "Guardar proyecto", self.guardar).pack(side="left")
        self.grab_set()

    def guardar(self):
        d = {"nombre": self.v["nombre"].get(), "tamano": self.c_tam.get(),
             "presupuesto": self.v["presupuesto"].get(), "inicio": self.v["inicio"].get(),
             "fin": self.v["fin"].get(), "avance": self.v["avance"].get(),
             "estado": self.c_est.get(),
             "id_municipio": self.municipios.get(self.c_mun.get()),
             "id_usuario": self.personas.get(self.c_per.get())}
        error = self.ctrl.proyectos.guardar(d, self.proyecto["id"] if self.proyecto else None)
        if error:
            messagebox.showwarning("Revisa los datos", error, parent=self)
            return
        self.al_guardar()
        self.destroy()


class PProyectos(Pantalla):
    titulo = "Proyectos"
    subtitulo = "Consulta de proyectos registrados"

    def construir(self):
        self.es_admin = puede_editar(self.app.usuario["perfil"])  # el nivel Usuario solo consulta
        if self.es_admin:
            boton(self.zona_acciones, "Nuevo proyecto", self.nuevo).pack()

        barra = tarjeta(self.cuerpo)
        barra.pack(fill="x")
        inner = tk.Frame(barra, bg="white")
        inner.pack(fill="x", padx=14, pady=12)
        self.v_texto = tk.StringVar()
        etiqueta(inner, "Buscar por código o nombre", True, TEXTO, 9).grid(row=0, column=0, sticky="w")
        e = ttk.Entry(inner, textvariable=self.v_texto, width=30)
        e.grid(row=1, column=0, padx=(0, 12), ipady=3)
        e.bind("<Return>", lambda ev: self.buscar())
        etiqueta(inner, "Estado", True, TEXTO, 9).grid(row=0, column=1, sticky="w")
        self.c_est = combo(inner, ["Todos"] + ESTADOS_PROYECTO, "Todos", 16)
        self.c_est.grid(row=1, column=1, padx=(0, 12))
        etiqueta(inner, "Departamento", True, TEXTO, 9).grid(row=0, column=2, sticky="w")
        self.c_dep = combo(inner, ["Todos"] + DEPARTAMENTOS, "Todos", 16)
        self.c_dep.grid(row=1, column=2, padx=(0, 12))
        boton(inner, "Buscar", self.buscar).grid(row=1, column=3)

        caja = tarjeta(self.cuerpo)
        caja.pack(fill="both", expand=True, pady=(12, 0))
        cols = ("Código", "Nombre", "Municipio", "Departamento", "Presupuesto (Bs)", "Fin", "Avance", "Estado")
        marco, self.tabla = crear_tabla(caja, cols, (70, 190, 90, 90, 100, 80, 55, 85))
        marco.pack(fill="both", expand=True, padx=1, pady=1)
        if self.es_admin:
            self.tabla.bind("<Double-1>", lambda ev: self.editar())
        pie = tk.Frame(self.cuerpo, bg=FONDO)
        pie.pack(fill="x", pady=(8, 0))
        self.lbl_total = etiqueta(pie, "", color=GRIS, tam=9)
        self.lbl_total.pack(side="left")
        if self.es_admin:
            boton(pie, "Editar seleccionado", self.editar, False).pack(side="right")
        self.buscar()

    def buscar(self):
        self.tabla.delete(*self.tabla.get_children())
        lista = self.ctrl.proyectos.buscar(self.v_texto.get(), self.c_est.get(), self.c_dep.get())
        for p in lista:
            self.tabla.insert("", "end", iid=p["codigo"], tags=(p["estado"],), values=(
                p["codigo"], p["nombre"], p["municipio"], p["departamento"],
                bolivianos(p["presupuesto"]), p["fin"], f"{p['avance']}%", p["estado"]))
        self.lbl_total.config(text=f"Mostrando {len(lista)} de {len(self.ctrl.proyectos.lista())} proyectos")

    def nuevo(self):
        FormProyecto(self, self.ctrl, None, self.buscar)

    def editar(self):
        sel = self.tabla.selection()
        if not sel:
            messagebox.showinfo("Editar proyecto", "Selecciona un proyecto de la lista.")
            return
        FormProyecto(self, self.ctrl, self.ctrl.proyectos.obtener(sel[0]), self.buscar)
