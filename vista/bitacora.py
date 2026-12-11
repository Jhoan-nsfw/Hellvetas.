"""Bitácora de accesos: solo la ve el super administrador."""
import tkinter as tk

from vista.estilos import *


class PBitacora(Pantalla):
    mostrar_leyenda = False
    titulo = "Bitácora de accesos"
    subtitulo = "Registro de ingresos, intentos fallidos y bloqueos (solo super administrador)"

    def construir(self):
        boton(self.zona_acciones, "Actualizar", self.refrescar).pack()
        caja = tarjeta(self.cuerpo)
        caja.pack(fill="both", expand=True)
        marco, self.tabla = crear_tabla(caja, ("Fecha y hora", "Usuario", "Evento"),
                                        (140, 110, 520))
        marco.pack(fill="both", expand=True, padx=1, pady=1)
        self.lbl_total = etiqueta(self.cuerpo, "", color=GRIS, tam=9)
        self.lbl_total.pack(anchor="w", pady=(8, 0))
        self.refrescar()

    def refrescar(self):
        self.tabla.delete(*self.tabla.get_children())
        filas = self.ctrl.bitacora.registros()
        for r in filas:
            self.tabla.insert("", "end", values=(r["fecha"], r["usuario"], r["evento"]))
        self.lbl_total.config(text=f"{len(filas)} eventos (los últimos 500 de la tabla auditoria)")
