"""Pantalla de inicio: resumen nacional y accesos rápidos."""
import tkinter as tk

from modelo.datos import PERMISOS
from vista.estilos import *


class PInicio(Pantalla):
    titulo = "Panel principal"
    subtitulo = "Resumen nacional de proyectos y actividades"

    def construir(self):
        res = self.ctrl.inicio.resumen_estados()
        datos_tarjetas = [
            ("Proyectos registrados", len(self.ctrl.proyectos.lista()), TEXTO),
            ("Actividades en proceso", res["En proceso"], "#14477F"),
            ("Actividades completadas", res["Completada"], "#1E5C42"),
            ("Actividades retrasadas", res["Retrasada"], "#8A3F06"),
        ]
        fila = tk.Frame(self.cuerpo, bg=FONDO)
        fila.pack(fill="x")
        for i, (texto, valor, color) in enumerate(datos_tarjetas):
            fila.columnconfigure(i, weight=1, uniform="t")
            t = tarjeta(fila)
            t.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 7, 7 if i < 3 else 0))
            etiqueta(t, texto, True, GRIS, 9).pack(anchor="w", padx=14, pady=(12, 0))
            etiqueta(t, str(valor), True, color, 26).pack(anchor="w", padx=14, pady=(0, 10))

        medio = tk.Frame(self.cuerpo, bg=FONDO)
        medio.pack(fill="both", expand=True, pady=(14, 0))
        izq = tarjeta(medio)
        izq.pack(side="left", fill="both", expand=True)
        etiqueta(izq, "Actividades que requieren atención", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 6))
        marco, tabla = crear_tabla(izq, ("Actividad", "Departamento", "Fecha plan.", "Estado"),
                                   (230, 95, 80, 85), alto=8)
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        for a in self.ctrl.actividades.lista():
            if a["estado"] in ("Retrasada", "No iniciada"):
                tabla.insert("", "end", values=(a["descripcion"], a["departamento"], a["fecha"], a["estado"]),
                             tags=(a["estado"],))

        der = tarjeta(medio, width=240)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        etiqueta(der, "Accesos rápidos", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 8))
        accesos = [("Registrar actividad", "Actividades"), ("Actualizar avances", "Avances"),
                   ("Consultar seguimiento", "Seguimiento"), ("Ver reportes", "Reportes")]
        permitidas = PERMISOS[self.app.usuario["perfil"]]
        for texto, destino in accesos:
            if destino in permitidas:
                boton(der, texto, lambda d=destino: self.app.ir(d), False).pack(fill="x", padx=14, pady=4)
