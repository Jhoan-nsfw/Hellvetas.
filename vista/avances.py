"""Estado y avances: actividades (RF-06) y seguimiento de proyectos (RF-07)."""
import tkinter as tk
from tkinter import ttk, messagebox

from modelo.datos import ESTADOS, ESTADOS_PROYECTO
from vista.estilos import *


class PAvances(Pantalla):
    titulo = "Estado y avances"
    subtitulo = "Actualiza las actividades y registra el seguimiento de cada proyecto"

    def construir(self):
        libro = ttk.Notebook(self.cuerpo)
        libro.pack(fill="both", expand=True)
        t1 = tk.Frame(libro, bg=FONDO, pady=12)
        t2 = tk.Frame(libro, bg=FONDO, pady=12)
        libro.add(t1, text="  Actividades  ")
        libro.add(t2, text="  Seguimiento de proyectos  ")
        self.pestana_actividades(t1)
        self.pestana_seguimiento(t2)

    # ------------------------------------------------ pestaña 1: actividades
    def pestana_actividades(self, tab):
        izq = tarjeta(tab)
        izq.pack(side="left", fill="both", expand=True)
        etiqueta(izq, "Actividades", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 6))
        marco, self.tabla = crear_tabla(izq, ("Actividad", "Proyecto", "Avance", "Estado"),
                                        (230, 70, 60, 90))
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.tabla.bind("<<TreeviewSelect>>", self.al_seleccionar)

        der = tarjeta(tab, width=340)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        f = tk.Frame(der, bg="white")
        f.pack(fill="both", expand=True, padx=18, pady=16)
        self.lbl_titulo = etiqueta(f, "Selecciona una actividad", True, TEXTO, 12, wraplength=300, justify="left")
        self.lbl_titulo.pack(anchor="w")
        self.lbl_sub = etiqueta(f, "", color=GRIS, tam=9, wraplength=300, justify="left")
        self.lbl_sub.pack(anchor="w", pady=(0, 6))
        etiqueta(f, "Estado *", True, TEXTO, 9).pack(anchor="w", pady=(6, 2))
        self.c_estado = combo(f, ESTADOS, None, 34)
        self.c_estado.pack(fill="x")
        self.v_avance = tk.StringVar()
        etiqueta(f, "Avance (%) *", True, TEXTO, 9).pack(anchor="w", pady=(8, 2))
        ttk.Entry(f, textvariable=self.v_avance).pack(fill="x", ipady=3)
        boton(f, "Guardar avance", self.guardar_actividad).pack(side="bottom", fill="x")
        self.actual = None
        self.acts = []
        self.refrescar_actividades()

    def refrescar_actividades(self, seleccionar=None):
        self.acts = self.ctrl.actividades.lista()
        self.tabla.delete(*self.tabla.get_children())
        for a in self.acts:
            self.tabla.insert("", "end", iid=str(a["id"]), values=(
                a["descripcion"], a["proyecto"], f"{a['avance']}%", a["estado"]), tags=(a["estado"],))
        if seleccionar and self.tabla.exists(seleccionar):
            self.tabla.selection_set(seleccionar)

    def al_seleccionar(self, _evento=None):
        sel = self.tabla.selection()
        if not sel:
            return
        a = next(x for x in self.acts if str(x["id"]) == sel[0])
        self.actual = a["id"]
        self.lbl_titulo.config(text=a["descripcion"])
        self.lbl_sub.config(text=f"{a['proyecto']} · {a['municipio']} · Responsable: {a['responsable']}")
        self.c_estado.set(a["estado"])
        self.v_avance.set(str(a["avance"]))

    def guardar_actividad(self):
        if self.actual is None:
            messagebox.showinfo("Avances", "Primero selecciona una actividad de la lista.")
            return
        error = self.ctrl.actividades.actualizar(self.actual, self.c_estado.get(), self.v_avance.get())
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        self.refrescar_actividades(str(self.actual))
        messagebox.showinfo("Avances", "Avance de la actividad guardado.")

    # ------------------------------------- pestaña 2: seguimiento de proyectos
    def pestana_seguimiento(self, tab):
        izq = tarjeta(tab)
        izq.pack(side="left", fill="both", expand=True)
        arriba = tk.Frame(izq, bg="white")
        arriba.pack(fill="x", padx=14, pady=(12, 6))
        etiqueta(arriba, "Proyecto", True, TEXTO, 9).pack(anchor="w")
        self.opciones = [f"{p['codigo']} · {p['nombre']}" for p in self.ctrl.proyectos.lista()]
        self.c_proy = combo(arriba, self.opciones, None, 60)
        self.c_proy.pack(fill="x")
        self.c_proy.bind("<<ComboboxSelected>>", lambda e: self.cargar_proyecto())
        etiqueta(izq, "Historial de seguimientos", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(8, 6))
        marco, self.tabla_hist = crear_tabla(izq, ("Fecha", "Registrado por", "Avance", "Observación"),
                                             (115, 120, 55, 260))
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        der = tarjeta(tab, width=340)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        f = tk.Frame(der, bg="white")
        f.pack(fill="both", expand=True, padx=18, pady=16)
        etiqueta(f, "Nuevo seguimiento", True, TEXTO, 12).pack(anchor="w", pady=(0, 6))
        self.v_av2 = tk.StringVar()
        etiqueta(f, "Avance registrado (%) *", True, TEXTO, 9).pack(anchor="w", pady=(6, 2))
        ttk.Entry(f, textvariable=self.v_av2).pack(fill="x", ipady=3)
        etiqueta(f, "Estado del proyecto *", True, TEXTO, 9).pack(anchor="w", pady=(8, 2))
        self.c_est2 = combo(f, ESTADOS_PROYECTO, "", 34)
        self.c_est2.pack(fill="x")
        etiqueta(f, "Observación *", True, TEXTO, 9).pack(anchor="w", pady=(8, 2))
        self.t_obs = tk.Text(f, height=6, font=FUENTE, relief="solid", bd=1)
        self.t_obs.pack(fill="x")
        etiqueta(f, "Al guardar, el avance y el estado también se actualizan en el proyecto.",
                 color=GRIS, tam=9, wraplength=300, justify="left").pack(anchor="w", pady=(8, 0))
        boton(f, "Guardar seguimiento", self.guardar_seguimiento).pack(side="bottom", fill="x")

    def codigo(self):
        v = self.c_proy.get()
        return v.split(" · ")[0] if v else ""

    def cargar_proyecto(self):
        cod = self.codigo()
        p = self.ctrl.proyectos.obtener(cod)
        if p:
            self.v_av2.set(str(p["avance"]))
            self.c_est2.set(p["estado"])
        self.refrescar_historial()

    def refrescar_historial(self):
        self.tabla_hist.delete(*self.tabla_hist.get_children())
        if not self.codigo():
            return
        for s in self.ctrl.seguimientos.de_proyecto(self.codigo()):
            self.tabla_hist.insert("", "end", values=(s["fecha"], s["usuario"], f"{s['avance']}%",
                                                      s["observacion"]))

    def guardar_seguimiento(self):
        error = self.ctrl.seguimientos.registrar(self.codigo(), self.v_av2.get(),
                                                 self.t_obs.get("1.0", "end"), self.c_est2.get(),
                                                 self.app.usuario["id"])
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        self.t_obs.delete("1.0", "end")
        self.refrescar_historial()
        messagebox.showinfo("Seguimiento", "Seguimiento guardado y proyecto actualizado.")
