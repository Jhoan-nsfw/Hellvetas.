"""Consulta y seguimiento (RF-07, RF-08): filtros de actividades e historial de seguimientos de cada proyecto."""
import tkinter as tk
from tkinter import ttk, messagebox

from modelo.datos import DEPARTAMENTOS, ESTADOS, fecha_valida
from vista.estilos import *


class PSeguimiento(Pantalla):
    titulo = "Consulta y seguimiento"
    subtitulo = "Consulta las actividades y el historial de seguimiento de cada proyecto"

    def construir(self):
        self.lista_proy = self.ctrl.proyectos.lista()
        self.codigos = {f"{p['codigo']} · {p['nombre']}": p["codigo"] for p in self.lista_proy}
        nb = ttk.Notebook(self.cuerpo)
        nb.pack(fill="both", expand=True)
        t1 = tk.Frame(nb, bg=FONDO, pady=10)
        t2 = tk.Frame(nb, bg=FONDO, pady=10)
        nb.add(t1, text="  Actividades  ")
        nb.add(t2, text="  Seguimientos de proyectos  ")
        self.armar_actividades(t1)
        self.armar_seguimientos(t2)

    # ---------------------------------------------------------- pestaña 1
    def armar_actividades(self, padre):
        barra = tarjeta(padre)
        barra.pack(fill="x")
        f = tk.Frame(barra, bg="white")
        f.pack(fill="x", padx=14, pady=10)
        responsables = sorted({a["responsable"] for a in self.ctrl.actividades.lista()})
        campos = [("Proyecto", ["Todos"] + list(self.codigos), 24),
                  ("Departamento", ["Todos"] + DEPARTAMENTOS, 12),
                  ("Responsable", ["Todos"] + responsables, 14),
                  ("Estado", ["Todos"] + ESTADOS, 11)]
        self.filtros = []
        for i, (texto, valores, ancho) in enumerate(campos):
            etiqueta(f, texto, True, TEXTO, 9).grid(row=0, column=i, sticky="w")
            c = combo(f, valores, "Todos", ancho)
            c.grid(row=1, column=i, padx=(0, 8))
            self.filtros.append(c)
        etiqueta(f, "Desde (dd/mm/aaaa)", True, TEXTO, 9).grid(row=0, column=4, sticky="w")
        self.v_desde = tk.StringVar()
        ttk.Entry(f, textvariable=self.v_desde, width=12).grid(row=1, column=4, padx=(0, 8), ipady=3)
        boton(f, "Filtrar", self.filtrar).grid(row=1, column=5)
        boton(f, "Limpiar", self.limpiar, False).grid(row=1, column=6, padx=(6, 0))

        caja = tarjeta(padre)
        caja.pack(fill="both", expand=True, pady=(10, 0))
        cols = ("Proyecto", "Actividad", "Departamento", "Responsable", "Fecha plan.", "Avance", "Estado")
        marco, self.tabla = crear_tabla(caja, cols, (70, 220, 90, 110, 80, 50, 80))
        marco.pack(fill="both", expand=True, padx=1, pady=1)
        self.lbl_total = etiqueta(padre, "", color=GRIS, tam=9)
        self.lbl_total.pack(anchor="w", pady=(6, 0))
        self.filtrar()

    def limpiar(self):
        for c in self.filtros:
            c.set("Todos")
        self.v_desde.set("")
        self.filtrar()

    def filtrar(self):
        if self.v_desde.get().strip() and not fecha_valida(self.v_desde.get()):
            messagebox.showwarning("Fecha", "La fecha debe tener el formato dd/mm/aaaa.")
            return
        proy, dep, resp, est = (c.get() for c in self.filtros)
        codigo = self.codigos.get(proy, "Todos")
        filas = self.ctrl.seguimientos.consultar(codigo, dep, resp, est, self.v_desde.get())
        self.tabla.delete(*self.tabla.get_children())
        for a, p in filas:
            self.tabla.insert("", "end", values=(
                a["proyecto"], a["descripcion"], p["departamento"], a["responsable"],
                a["fecha"], f"{a['avance']}%", a["estado"]), tags=(a["estado"],))
        self.lbl_total.config(text=f"{len(filas)} actividades encontradas con los filtros aplicados")

    # ---------------------------------------------------------- pestaña 2
    def armar_seguimientos(self, padre):
        barra = tarjeta(padre)
        barra.pack(fill="x")
        f = tk.Frame(barra, bg="white")
        f.pack(fill="x", padx=14, pady=10)
        etiqueta(f, "Proyecto", True, TEXTO, 9).pack(anchor="w")
        nombres = list(self.codigos)
        self.c_proy = combo(f, nombres, nombres[0] if nombres else None, 70)
        self.c_proy.pack(anchor="w")
        self.c_proy.bind("<<ComboboxSelected>>", lambda e: self.cargar_seguimientos())

        caja = tarjeta(padre)
        caja.pack(fill="both", expand=True, pady=(10, 0))
        marco, self.tabla_seg = crear_tabla(caja, ("Fecha", "Avance", "Observación", "Registrado por"),
                                            (125, 60, 400, 120), alto=8)
        marco.pack(fill="both", expand=True, padx=1, pady=1)
        self.tabla_seg.bind("<<TreeviewSelect>>", self.mostrar_observacion)
        self.lbl_obs = etiqueta(padre, "", color=TEXTO, tam=9, wraplength=760, justify="left")
        self.lbl_obs.pack(anchor="w", pady=(6, 0))
        etiqueta(padre, "Para registrar un seguimiento nuevo usa la pantalla «Estado y avances».",
                 color=GRIS, tam=9).pack(anchor="w", pady=(4, 0))
        self.cargar_seguimientos()

    def cargar_seguimientos(self):
        self.tabla_seg.delete(*self.tabla_seg.get_children())
        self.lbl_obs.config(text="")
        codigo = self.codigos.get(self.c_proy.get())
        if not codigo:
            return
        for i, s in enumerate(self.ctrl.seguimientos.de_proyecto(codigo)):
            self.tabla_seg.insert("", "end", iid=str(i), values=(
                s["fecha"], f"{s['avance']}%", s["observacion"], s["usuario"]))

    def mostrar_observacion(self, _evento=None):
        sel = self.tabla_seg.selection()
        if sel:
            self.lbl_obs.config(text="Observación completa: " + self.tabla_seg.item(sel[0], "values")[2])
