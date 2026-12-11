"""Pantalla de reportes (RF-09): resumen por departamento, avance contra tiempo, actividades por estado y la gráfica."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from modelo.datos import ESTADOS
from modelo.datos import puede_editar
from vista.estilos import *
from vista.grafica import GraficaEvolucion, etiqueta_mes


def bolivianos(n):
    return f"{int(n):,}".replace(",", ".")


class PReportes(Pantalla):
    titulo = "Reportes"
    subtitulo = "Resumen de avance y cumplimiento de proyectos y actividades"

    def construir(self):
        boton(self.zona_acciones, "Exportar a CSV", self.exportar, False).pack(side="left", padx=(0, 8))
        boton(self.zona_acciones, "Actualizar", self.cargar).pack(side="left")

        libro = ttk.Notebook(self.cuerpo)
        libro.pack(fill="both", expand=True)
        t1 = tk.Frame(libro, bg=FONDO, pady=12)
        t2 = tk.Frame(libro, bg=FONDO, pady=12)
        t3 = tk.Frame(libro, bg=FONDO, pady=12)
        t4 = tk.Frame(libro, bg=FONDO, pady=12)
        libro.add(t1, text="  Por departamento  ")
        libro.add(t2, text="  Avance vs tiempo  ")
        libro.add(t3, text="  Actividades por estado  ")
        libro.add(t4, text="  Evolución mensual  ")

        # pestaña 1: barras por estado + tabla de la vista_reporte_departamentos
        izq = tarjeta(t1)
        izq.pack(side="left", fill="both", expand=True)
        etiqueta(izq, "Actividades por estado y departamento", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 0))
        self.lienzo = tk.Canvas(izq, bg="white", highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True, padx=14, pady=10)
        self.lienzo.bind("<Configure>", lambda e: self.dibujar_barras())
        der = tarjeta(t1, width=470)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        etiqueta(der, "Proyectos y presupuesto por departamento", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 6))
        marco, self.t_dep = crear_tabla(der, ("Departamento", "Proyectos", "Presupuesto (Bs)",
                                              "Avance simple", "Avance ponderado"),
                                        (90, 60, 105, 85, 100))
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        etiqueta(der, "El avance ponderado da más peso a los proyectos con mayor presupuesto.",
                 color=GRIS, tam=9, wraplength=430, justify="left").pack(anchor="w", padx=14, pady=(0, 12))

        # pestaña 2: vista_brecha_temporal
        caja = tarjeta(t2)
        caja.pack(fill="both", expand=True)
        etiqueta(caja, "Avance real frente al tiempo transcurrido de cada proyecto", True, TEXTO, 11).pack(
            anchor="w", padx=14, pady=(12, 6))
        marco, self.t_brecha = crear_tabla(caja, ("Proyecto", "Tamaño", "Estado", "Avance real",
                                                  "Esperado por tiempo", "Desviación"),
                                           (300, 70, 90, 80, 120, 80))
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        etiqueta(caja, "Desviación = avance real - avance esperado según las fechas. "
                       "Un número negativo significa que el proyecto va atrasado.",
                 color=GRIS, tam=9, wraplength=700, justify="left").pack(anchor="w", padx=14, pady=(0, 12))

        # pestaña 3: vista_eficiencia_actividades
        izq3 = tarjeta(t3, width=380)
        izq3.pack(side="left", fill="y")
        izq3.pack_propagate(False)
        etiqueta(izq3, "Porcentaje de actividades por estado", True, TEXTO, 11).pack(anchor="w", padx=14, pady=(12, 6))
        marco, self.t_efi = crear_tabla(izq3, ("Estado", "Cantidad", "Porcentaje"), (130, 80, 90), alto=6)
        marco.pack(fill="x", padx=14, pady=(0, 14))
        der3 = tarjeta(t3)
        der3.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.lienzo3 = tk.Canvas(der3, bg="white", highlightthickness=0)
        self.lienzo3.pack(fill="both", expand=True, padx=14, pady=14)
        self.lienzo3.bind("<Configure>", lambda e: self.dibujar_eficiencia())

        # pestaña 4: Gráfica 2B (interactiva; los administradores pueden cambiar sus datos)
        caja4 = tarjeta(t4)
        caja4.pack(side="left", fill="both", expand=True)
        self.grafica = GraficaEvolucion(caja4, self.ctrl.reportes)
        self.grafica.pack(fill="both", expand=True, padx=8, pady=8)
        if puede_editar(self.app.usuario["perfil"]):
            self.editor_grafica(t4)

        self.cargar()

    def cargar(self):
        self.filas_dep = self.ctrl.reportes.por_departamento()
        self.t_dep.delete(*self.t_dep.get_children())
        for r in self.filas_dep:
            self.t_dep.insert("", "end", values=(r["departamento"], r["total_proyectos"],
                                                 bolivianos(r["presupuesto_total"]),
                                                 f"{r['promedio_simple']}%", f"{r['promedio_ponderado']}%"))
        self.t_brecha.delete(*self.t_brecha.get_children())
        for r in self.ctrl.reportes.brecha_temporal():
            etiqueta_fila = "En riesgo" if r["desviacion_delta"] < 0 else "Al dia"
            self.t_brecha.insert("", "end", tags=(etiqueta_fila,), values=(
                r["nombre_proyecto"], r["tamano"], r["estado"], f"{r['avance_real']}%",
                f"{r['avance_esperado_tiempo']}%", f"{r['desviacion_delta']:+.2f}"))
        self.filas_efi = self.ctrl.reportes.eficiencia()
        self.t_efi.delete(*self.t_efi.get_children())
        for r in self.filas_efi:
            self.t_efi.insert("", "end", tags=(r["estado"],),
                              values=(r["estado"], r["cantidad"], f"{r['porcentaje']}%"))
        self.dibujar_barras()
        self.dibujar_eficiencia()

    def dibujar_barras(self):
        c = self.lienzo
        c.delete("all")
        ancho = max(c.winfo_width(), 300)
        x = 0
        for estado, color in COLOR_BARRA.items():  # leyenda
            c.create_rectangle(x, 6, x + 10, 16, fill=color, outline="")
            c.create_text(x + 15, 11, text=estado, anchor="w", font=("Helvetica", 9), fill=GRIS)
            x += 105
        y = 36
        x0, largo = 100, ancho - 120
        for dep, conteo, total in self.ctrl.reportes.resumen_departamentos():
            c.create_text(0, y + 9, text=dep, anchor="w", font=FUENTE, fill=TEXTO)
            pos = x0
            for estado in ("Completada", "En proceso", "Retrasada", "No iniciada"):
                w = largo * conteo[estado] / total
                if w > 0:
                    c.create_rectangle(pos, y, pos + w, y + 18, fill=COLOR_BARRA[estado], outline="")
                    pos += w
            y += 36

    def dibujar_eficiencia(self):
        c = self.lienzo3
        c.delete("all")
        ancho = max(c.winfo_width(), 300)
        y = 20
        for r in self.filas_efi:
            c.create_text(0, y + 9, text=r["estado"], anchor="w", font=FUENTE, fill=TEXTO)
            largo = (ancho - 190) * r["porcentaje"] / 100
            c.create_rectangle(100, y, 100 + largo, y + 18, fill=COLOR_BARRA.get(r["estado"], "#999999"), outline="")
            c.create_text(108 + largo, y + 9, text=f"{r['porcentaje']}%", anchor="w", font=FUENTE_B, fill=TEXTO)
            y += 36

    # ---------------------------------------- editar la gráfica (solo administradores)
    def editor_grafica(self, tab):
        der = tarjeta(tab, width=300)
        der.pack(side="left", fill="y", padx=(14, 0))
        der.pack_propagate(False)
        f = tk.Frame(der, bg="white")
        f.pack(fill="both", expand=True, padx=18, pady=14)
        etiqueta(f, "Actualizar la gráfica", True, TEXTO, 11).pack(anchor="w")
        etiqueta(f, "Cambia el avance de un proyecto en un mes. La página de entrada se actualiza sola.",
                 color=GRIS, tam=9, wraplength=260, justify="left").pack(anchor="w", pady=(2, 8))
        etiqueta(f, "Proyecto *", True, TEXTO, 9).pack(anchor="w", pady=(4, 1))
        self.c_serie = ttk.Combobox(f, width=30, font=FUENTE)
        self.c_serie.pack(fill="x")
        etiqueta(f, "Mes *", True, TEXTO, 9).pack(anchor="w", pady=(8, 1))
        self.c_mes_graf = ttk.Combobox(f, width=30, font=FUENTE, state="readonly")
        self.c_mes_graf.pack(fill="x")
        self.v_av_graf, self.v_inc_graf = tk.StringVar(), tk.StringVar()
        try:  # solo deja escribir números (y coma, punto o signo menos)
            vcmd = (self.register(lambda t: len(t) <= 6 and all(ch in "0123456789.,-" for ch in t)), "%P")
            kw = {"validate": "key", "validatecommand": vcmd}
        except Exception:
            kw = {}
        etiqueta(f, "Avance acumulado (%) *", True, TEXTO, 9).pack(anchor="w", pady=(8, 1))
        ttk.Entry(f, textvariable=self.v_av_graf, **kw).pack(fill="x", ipady=2)
        etiqueta(f, "Incremento del mes (puntos)", True, TEXTO, 9).pack(anchor="w", pady=(8, 1))
        ttk.Entry(f, textvariable=self.v_inc_graf, **kw).pack(fill="x", ipady=2)
        etiqueta(f, "Si lo dejas vacío se calcula solo: avance de este mes menos el del mes anterior.",
                 color=GRIS, tam=9, wraplength=260, justify="left").pack(anchor="w", pady=(6, 0))
        boton(f, "Guardar en la gráfica", self.guardar_grafica).pack(side="bottom", fill="x")
        self.c_serie.bind("<<ComboboxSelected>>", lambda e: self.precargar_grafica())
        self.c_mes_graf.bind("<<ComboboxSelected>>", lambda e: self.precargar_grafica())
        self.refrescar_editor()

    def refrescar_editor(self):
        info = self.ctrl.reportes.evolucion()
        meses = list(info["meses"])
        if meses:  # se puede agregar el mes que sigue al último
            a, m = meses[-1]
            meses.append((a + (m == 12), 1 if m == 12 else m + 1))
        self.meses_graf = {etiqueta_mes(m): m for m in meses}
        self.c_serie.configure(values=[s["nombre"] for s in info["series"]])
        self.c_mes_graf.configure(values=list(self.meses_graf))

    def precargar_grafica(self):
        info = self.ctrl.reportes.evolucion()
        mes = self.meses_graf.get(self.c_mes_graf.get())
        serie = next((s for s in info["series"] if s["nombre"] == self.c_serie.get().strip()), None)
        if serie is None or mes not in info["meses"]:
            return
        i = info["meses"].index(mes)
        if serie["avance"][i] is not None:
            self.v_av_graf.set(f"{serie['avance'][i]:g}")
            self.v_inc_graf.set(f"{serie['incremento'][i]:g}")

    def guardar_grafica(self):
        mes = self.meses_graf.get(self.c_mes_graf.get())
        error = self.ctrl.reportes.guardar_evolucion(self.c_serie.get(), mes, self.v_av_graf.get(),
                                             self.v_inc_graf.get(), self.app.usuario["perfil"])
        if error:
            messagebox.showwarning("Revisa los datos", error)
            return
        self.grafica.cargar(animar=True)
        self.refrescar_editor()
        messagebox.showinfo("Gráfica", "Gráfica actualizada. La página de entrada ya muestra los cambios.")

    def exportar(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="reporte_departamentos.csv",
                                            filetypes=[("CSV", "*.csv")])
        if not ruta:
            return
        self.ctrl.reportes.exportar_departamentos(ruta, self.filas_dep)
        messagebox.showinfo("Reportes", "Reporte exportado correctamente.")
