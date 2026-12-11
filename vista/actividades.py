"""Módulo de actividades: registro y asignación de responsables (RF-04, RF-05)."""
import tkinter as tk
from tkinter import ttk, messagebox

from vista.estilos import *


class PActividades(Pantalla):
    titulo = "Actividades"
    subtitulo = "Registra actividades de un proyecto y asígnales un responsable"

    def construir(self):
        izq = tarjeta(self.cuerpo, width=340)
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        f = tk.Frame(izq, bg="white")
        f.pack(fill="both", expand=True, padx=18, pady=16)
        etiqueta(f, "Nueva actividad", True, TEXTO, 11).pack(anchor="w", pady=(0, 6))

        self.opciones = [f"{p['codigo']} · {p['nombre']}" for p in self.ctrl.proyectos.lista()]
        etiqueta(f, "Proyecto *", True, TEXTO, 9).pack(anchor="w", pady=(6, 2))
        self.c_proy = combo(f, self.opciones, None, 36)
        self.c_proy.pack(fill="x")
        self.c_proy.bind("<<ComboboxSelected>>", lambda e: self.refrescar())

        self.v_desc, self.v_fecha = tk.StringVar(), tk.StringVar()
        for texto, var in (("Descripción *", self.v_desc),
                           ("Fecha planificada * (dd/mm/aaaa)", self.v_fecha)):
            etiqueta(f, texto, True, TEXTO, 9).pack(anchor="w", pady=(8, 2))
            ttk.Entry(f, textvariable=var).pack(fill="x", ipady=3)
        etiqueta(f, "Responsable *", True, TEXTO, 9).pack(anchor="w", pady=(8, 2))
        self.personas = {x["etiqueta"]: x["id"] for x in self.ctrl.actividades.responsables()}
        self.c_resp = combo(f, list(self.personas), "", 36)
        self.c_resp.pack(fill="x")

        botones = tk.Frame(f, bg="white")
        botones.pack(side="bottom", fill="x")
        boton(botones, "Limpiar", self.limpiar, False).pack(side="left")
        boton(botones, "Guardar", self.guardar).pack(side="right")

        der = tarjeta(self.cuerpo)
        der.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.lbl_lista = etiqueta(der, "", True, TEXTO, 11)
        self.lbl_lista.pack(anchor="w", padx=14, pady=(12, 6))
        cols = ("Actividad", "Fecha plan.", "Avance", "Responsable", "Estado")
        marco, self.tabla = crear_tabla(der, cols, (210, 85, 60, 130, 90))
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.refrescar()

    def codigo(self):
        v = self.c_proy.get()
        return v.split(" · ")[0] if v else ""

    def refrescar(self):
        self.tabla.delete(*self.tabla.get_children())
        cod = self.codigo()
        self.lbl_lista.config(text=f"Actividades de {cod}" if cod else "Actividades")
        if not cod:
            return
        for a in self.ctrl.actividades.de_proyecto(cod):
            self.tabla.insert("", "end", values=(a["descripcion"], a["fecha"], f"{a['avance']}%",
                                                 a["responsable"], a["estado"]), tags=(a["estado"],))

    def limpiar(self):
        self.v_desc.set("")
        self.v_fecha.set("")
        self.c_resp.set("")

    def guardar(self):
        error = self.ctrl.actividades.guardar(self.codigo(), self.v_desc.get(), self.v_fecha.get(),
                                             self.personas.get(self.c_resp.get()))
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        self.limpiar()
        self.refrescar()
        messagebox.showinfo("Actividades", "Actividad guardada y asignada.")
