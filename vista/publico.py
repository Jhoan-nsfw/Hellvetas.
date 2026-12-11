"""Sitio público: lo que ve cualquier persona antes de iniciar sesión.
Una página con scroll (proyectos, noticias, dónde trabajamos) y el botón «Iniciar sesión» en la esquina."""
import sys
import tkinter as tk
from tkinter import ttk

from modelo.datos import ESTADOS_PROYECTO, DEPARTAMENTOS
from vista.estilos import *
from vista.grafica import GraficaEvolucion

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
ETQ = {"En ejecucion": "En ejecución", "Al dia": "Al día", "pequeno": "Pequeño",
       "mediano": "Mediano", "grande": "Grande"}
FONDO_ALT = "#EFE7E7"
ANCHO_BARRA = 250


def bs(n):
    return f"{int(n):,}".replace(",", ".")


def pct(n):
    return f"{round(float(n), 1):g}".replace(".", ",") + "%"


def hacer_clic(widget, funcion):
    """Hace que un bloque completo (y todo lo que tiene dentro) responda al clic."""
    widget.bind("<Button-1>", lambda e: funcion())
    try:
        widget.config(cursor="hand2")
    except tk.TclError:
        pass
    for hijo in widget.winfo_children():
        hacer_clic(hijo, funcion)


def barra_avance(padre, avance, esperado=None, ancho=ANCHO_BARRA):
    c = tk.Canvas(padre, width=ancho, height=14, bg="white", highlightthickness=0)
    c.create_rectangle(0, 4, ancho, 12, fill=GRIS_CLARO, outline="")
    c.create_rectangle(0, 4, ancho * avance / 100, 12, fill=ROJO, outline="")
    if esperado is not None:  # marca: cuánto debería llevar según las fechas
        x = ancho * esperado / 100
        c.create_line(x, 0, x, 14, fill=TEXTO, width=2)
    return c


class Publico(tk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, bg=FONDO)
        self.app = app
        self.ctrl = app.ctrl
        self.proyectos = self.ctrl.proyectos.lista()
        self.actividades = self.ctrl.actividades.lista()
        self.noticias = self.ctrl.inicio.noticias()
        self.esperado = {r["id_proyecto"]: r["avance_esperado_tiempo"] for r in self.ctrl.reportes.brecha_temporal()}
        self.filtro = "Todos"

        self.barra_superior()
        self.crear_scroll()
        self.hero()
        self.sec_proyectos()
        self.sec_noticias()
        self.sec_donde()
        self.sec_grafica()
        self.sec_acerca()
        self.pie()

    # ------------------------------------------------------------ estructura
    def barra_superior(self):
        barra = tk.Frame(self, bg=ROJO, height=62)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        self.logo = cargar_logo("logo_menu.png")
        if self.logo:
            tk.Label(barra, image=self.logo, bg=ROJO).pack(side="left", padx=(16, 8))
        else:
            tk.Label(barra, text="HELVETAS", bg=ROJO, fg="white",
                     font=("Helvetica", 14, "bold")).pack(side="left", padx=16)
        # esquina derecha: iniciar sesión (o volver al panel si ya había entrado)
        texto = "Mi panel" if self.app.usuario else "Iniciar sesión"
        tk.Button(barra, text=texto, command=self.app.ir_acceso, bg="white", fg=ROJO,
                  activebackground=ROSA, activeforeground=ROJO, relief="flat", bd=0,
                  font=FUENTE_B, padx=16, pady=7, cursor="hand2").pack(side="right", padx=16)
        for texto, destino in (("Acerca de este sitio", "s_acerca"), ("Dónde trabajamos", "s_donde"),
                               ("Noticias", "s_noticias"), ("Proyectos", "s_proy")):
            tk.Button(barra, text=texto, command=lambda d=destino: self.ir_a(d), bg=ROJO, fg="white",
                      activebackground=MENU_HOVER, activeforeground="white", relief="flat", bd=0,
                      font=FUENTE, padx=10, pady=6, cursor="hand2").pack(side="right")

    def crear_scroll(self):
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="both", expand=True)
        self.lienzo = tk.Canvas(marco, bg=FONDO, highlightthickness=0)
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.lienzo.yview)
        self.lienzo.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.lienzo.pack(side="left", fill="both", expand=True)
        self.pagina = tk.Frame(self.lienzo, bg=FONDO)
        self.ventana = self.lienzo.create_window((0, 0), window=self.pagina, anchor="nw")
        self.pagina.bind("<Configure>", lambda e: self.lienzo.configure(scrollregion=self.lienzo.bbox("all")))
        self.lienzo.bind("<Configure>", lambda e: self.lienzo.itemconfigure(self.ventana, width=e.width))
        self.bind_all("<MouseWheel>", self.rueda)
        self.bind_all("<Button-4>", self.rueda)
        self.bind_all("<Button-5>", self.rueda)
        self.bind("<Destroy>", self.al_cerrar)

    def rueda(self, e):
        try:
            if e.widget.winfo_toplevel() is not self.winfo_toplevel():
                return  # la rueda dentro de una ventana de detalle no mueve la página de atrás
        except (AttributeError, KeyError, tk.TclError):
            pass
        if e.num == 4:
            paso = -2
        elif e.num == 5:
            paso = 2
        elif sys.platform == "darwin":
            paso = -e.delta
        else:
            paso = -int(e.delta / 120) * 2
        self.lienzo.yview_scroll(paso, "units")

    def al_cerrar(self, evento):
        if evento.widget is self:
            for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.unbind_all(ev)

    def ir_a(self, nombre):
        seccion = getattr(self, nombre, None)
        if seccion is None:
            return
        self.update_idletasks()
        self.lienzo.yview_moveto(seccion.winfo_y() / max(self.pagina.winfo_height(), 1))

    def seccion(self, titulo, texto, fondo):
        marco = tk.Frame(self.pagina, bg=fondo)
        marco.pack(fill="x")
        dentro = tk.Frame(marco, bg=fondo)
        dentro.pack(fill="x", padx=44, pady=(36, 36))
        etiqueta(dentro, titulo, True, TEXTO, 20).pack(anchor="w")
        etiqueta(dentro, texto, color=GRIS, wraplength=700, justify="left").pack(anchor="w", pady=(2, 16))
        return marco, dentro

    # ------------------------------------------------------------------ hero
    def hero(self):
        h = tk.Frame(self.pagina, bg=ROJO)
        h.pack(fill="x")
        d = tk.Frame(h, bg=ROJO)
        d.pack(fill="x", padx=44, pady=(46, 34))
        tk.Label(d, text="HELVETAS BOLIVIA", bg=ROJO, fg=ROSA, font=("Helvetica", 9, "bold")).pack(anchor="w")
        tk.Label(d, text="Así van los proyectos en Bolivia", bg=ROJO, fg="white", justify="left",
                 wraplength=640, font=("Helvetica", 30, "bold")).pack(anchor="w", pady=(8, 10))
        tk.Label(d, text="Mira, sin iniciar sesión, cómo avanzan los proyectos, qué actividades tienen y cuáles "
                         "son las últimas novedades. El personal entra desde «Iniciar sesión», arriba a la derecha.",
                 bg=ROJO, fg="white", justify="left", wraplength=620, font=("Helvetica", 12)).pack(anchor="w")
        botones = tk.Frame(d, bg=ROJO)
        botones.pack(anchor="w", pady=(20, 0))
        tk.Button(botones, text="Ver los proyectos", command=lambda: self.ir_a("s_proy"), bg="white", fg=ROJO,
                  activebackground=ROSA, relief="flat", font=FUENTE_B, padx=16, pady=8,
                  cursor="hand2").pack(side="left")
        tk.Button(botones, text="Últimas noticias", command=lambda: self.ir_a("s_noticias"), bg=ROJO, fg="white",
                  activebackground=MENU_HOVER, activeforeground="white", relief="solid", bd=1,
                  font=FUENTE_B, padx=16, pady=7, cursor="hand2").pack(side="left", padx=(12, 0))
        tk.Frame(d, bg="#C98080", height=1).pack(fill="x", pady=(30, 0))

        total = sum(p["presupuesto"] for p in self.proyectos)
        pond = sum(p["presupuesto"] * p["avance"] for p in self.proyectos) / total if total else 0
        deps = {p["departamento"] for p in self.proyectos}
        cifras = [(str(len(self.proyectos)), "proyectos registrados"),
                  (str(len(deps)), "departamentos con presencia"),
                  ("Bs " + bs(total), "presupuesto total"),
                  (pct(pond), "avance ponderado por presupuesto")]
        fila = tk.Frame(d, bg=ROJO)
        fila.pack(fill="x", pady=(14, 0))
        for i, (valor, texto) in enumerate(cifras):
            fila.columnconfigure(i, weight=1, uniform="c")
            col = tk.Frame(fila, bg=ROJO)
            col.grid(row=0, column=i, sticky="w")
            tk.Label(col, text=valor, bg=ROJO, fg="white", font=("Helvetica", 20, "bold")).pack(anchor="w")
            tk.Label(col, text=texto, bg=ROJO, fg=ROSA, font=("Helvetica", 9)).pack(anchor="w")

    # -------------------------------------------------------------- proyectos
    def sec_proyectos(self):
        self.s_proy, d = self.seccion(
            "Proyectos", "Toca un proyecto para ver sus actividades y novedades. "
                         "La marca negra de cada barra indica cuánto debería llevar según las fechas.", FONDO)
        fila = tk.Frame(d, bg=FONDO)
        fila.pack(anchor="w", pady=(0, 10))
        self.botones_filtro = {}
        for est in ["Todos"] + ESTADOS_PROYECTO:
            b = tk.Button(fila, text=ETQ.get(est, est), command=lambda e=est: self.filtrar(e), relief="solid",
                          bd=1, font=FUENTE, padx=12, pady=3, cursor="hand2")
            b.pack(side="left", padx=(0, 6))
            self.botones_filtro[est] = b
        leyenda_estados(d, FONDO).pack(anchor="w", pady=(0, 10))
        self.rejilla = tk.Frame(d, bg=FONDO)
        self.rejilla.pack(fill="x")
        for c in range(3):
            self.rejilla.columnconfigure(c, weight=1, uniform="p")
        self.filtrar("Todos")

    def filtrar(self, estado):
        self.filtro = estado
        for est, b in self.botones_filtro.items():
            activo = est == estado
            b.config(bg=ROJO if activo else "white", fg="white" if activo else TEXTO,
                     activebackground=ROJO if activo else GRIS_CLARO)
        for w in self.rejilla.winfo_children():
            w.destroy()
        lista = [p for p in self.proyectos if estado == "Todos" or p["estado"] == estado]
        if not lista:
            etiqueta(self.rejilla, "No hay proyectos con ese estado.", color=GRIS).grid(row=0, column=0)
        for i, p in enumerate(lista):
            self.tarjeta_proyecto(p).grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)

    def chip(self, padre, estado):
        bg, fg = COLOR_ESTADO.get(estado, ("#E6EAE8", "#3F4C46"))
        return tk.Label(padre, text=ETQ.get(estado, estado), bg=bg, fg=fg, font=("Helvetica", 8, "bold"), padx=8, pady=1)

    def tarjeta_proyecto(self, p):
        t = tarjeta(self.rejilla)
        d = tk.Frame(t, bg="white")
        d.pack(fill="both", expand=True, padx=14, pady=12)
        arriba = tk.Frame(d, bg="white")
        arriba.pack(fill="x")
        etiqueta(arriba, p["codigo"], color=GRIS, tam=9).pack(side="left")
        self.chip(arriba, p["estado"]).pack(side="right")
        etiqueta(d, p["nombre"], True, TEXTO, 11, wraplength=250, justify="left").pack(anchor="w", pady=(4, 0))
        etiqueta(d, f"{p['municipio']}, {p['departamento']}", color=GRIS, tam=9).pack(anchor="w")
        esp = self.esperado.get(p["id"])
        barra_avance(d, p["avance"], esp).pack(anchor="w", pady=(8, 2))
        txt = f"{pct(p['avance'])} de avance"
        if esp is not None:
            txt += f" · esperado por tiempo {pct(esp)}"
        etiqueta(d, txt, color=TEXTO, tam=9).pack(anchor="w")
        etiqueta(d, f"{p['inicio']} al {p['fin']}", color=GRIS, tam=9).pack(anchor="w")
        hacer_clic(t, lambda p=p: self.detalle(p))
        return t

    def detalle(self, p):
        v = tk.Toplevel(self)
        v.title(p["nombre"])
        v.configure(bg="white", padx=22, pady=18)
        v.geometry("780x580")
        v.transient(self.winfo_toplevel())
        arriba = tk.Frame(v, bg="white")
        arriba.pack(fill="x")
        etiqueta(arriba, f"{p['codigo']} · {ETQ.get(p['tamano'], p['tamano'])}", color=GRIS, tam=9).pack(side="left")
        self.chip(arriba, p["estado"]).pack(side="right")
        etiqueta(v, p["nombre"], True, TEXTO, 15, wraplength=720, justify="left").pack(anchor="w", pady=(4, 0))
        etiqueta(v, f"{p['municipio']}, {p['departamento']} · {p['inicio']} al {p['fin']} · Bs {bs(p['presupuesto'])}",
                 color=GRIS).pack(anchor="w")
        esp = self.esperado.get(p["id"])
        barra_avance(v, p["avance"], esp, 420).pack(anchor="w", pady=(10, 2))
        etiqueta(v, f"{pct(p['avance'])} de avance" + (f" · esperado por tiempo {pct(esp)}" if esp is not None else ""),
                 tam=9).pack(anchor="w")
        etiqueta(v, "Actividades", True, TEXTO, 11).pack(anchor="w", pady=(14, 4))
        marco, tabla = crear_tabla(v, ("Actividad", "Fecha", "Avance", "Estado"), (360, 80, 60, 90), alto=5)
        marco.pack(fill="x")
        for a in self.ctrl.actividades.de_proyecto(p["codigo"]):
            tabla.insert("", "end", values=(a["descripcion"], a["fecha"], f"{a['avance']}%", a["estado"]),
                         tags=(a["estado"],))
        novedades = self.ctrl.seguimientos.de_proyecto(p["codigo"])
        if novedades:
            etiqueta(v, "Novedades", True, TEXTO, 11).pack(anchor="w", pady=(14, 4))
            for s in novedades[:3]:
                etiqueta(v, f"{s['fecha'][:10]} — {s['observacion']}", tam=9, wraplength=720,
                         justify="left").pack(anchor="w", pady=1)
        boton(v, "Cerrar", v.destroy).pack(anchor="e", pady=(14, 0))

    # --------------------------------------------------------------- noticias
    def sec_noticias(self):
        self.s_noticias, d = self.seccion("Noticias", "Las novedades más recientes que registró el equipo de seguimiento.",
                                          FONDO_ALT)
        for n in self.noticias:
            tk.Frame(d, bg=BORDE, height=1).pack(fill="x")
            fila = tk.Frame(d, bg=FONDO_ALT)
            fila.pack(fill="x", pady=10)
            dia, mes, anio = n["fecha"].split("/")
            f = tk.Frame(fila, bg=FONDO_ALT, width=90)
            f.pack(side="left", anchor="n")
            f.pack_propagate(False)
            etiqueta(f, f"{int(dia)} {MESES[int(mes) - 1]}", True, ROJO, 12).pack(anchor="w")
            etiqueta(f, anio, color=GRIS, tam=9).pack(anchor="w")
            cuerpo = tk.Frame(fila, bg=FONDO_ALT)
            cuerpo.pack(side="left", fill="x", expand=True)
            etiqueta(cuerpo, n["proyecto"], True, TEXTO, 11, wraplength=640, justify="left").pack(anchor="w")
            etiqueta(cuerpo, n["observacion"], wraplength=640, justify="left").pack(anchor="w")
            etiqueta(cuerpo, f"{n['municipio']}, {n['departamento']} · avance registrado {pct(n['avance'])}",
                     color=GRIS, tam=9).pack(anchor="w", pady=(2, 0))
        tk.Frame(d, bg=BORDE, height=1).pack(fill="x")

    # ---------------------------------------------------------------- gráfica
    def sec_grafica(self):
        self.s_grafica, d = self.seccion(
            "Evolución mensual", "Avance físico acumulado y ritmo de ejecución de los proyectos. "
                                 "Pasa el mouse sobre la gráfica para ver los valores de cada mes, "
                                 "o pulsa un proyecto de la leyenda para ocultarlo o mostrarlo.", FONDO_ALT)
        self.grafica = GraficaEvolucion(d, self.ctrl.reportes, alto=560)
        self.grafica.pack(fill="x")

    # ----------------------------------------------------------------- dónde
    def sec_donde(self):
        deps = [d for d in DEPARTAMENTOS if any(p["departamento"] == d for p in self.proyectos)]
        self.s_donde, d = self.seccion(
            "Dónde trabajamos", f"Presencia en {len(deps)} de los 9 departamentos. "
                                "La barra muestra el estado de las actividades de cada uno.", FONDO)
        leyenda = tk.Frame(d, bg=FONDO)
        leyenda.pack(anchor="w", pady=(0, 10))
        for est, color in COLOR_BARRA.items():
            tk.Frame(leyenda, bg=color, width=10, height=10).pack(side="left")
            etiqueta(leyenda, est, color=GRIS, tam=9).pack(side="left", padx=(4, 14))
        resumen = {dep: (conteo, total) for dep, conteo, total in self.ctrl.inicio.resumen_departamentos()}
        rejilla = tk.Frame(d, bg=FONDO)
        rejilla.pack(fill="x")
        for c in range(3):
            rejilla.columnconfigure(c, weight=1, uniform="d")
        for i, dep in enumerate(deps):
            ps = [p for p in self.proyectos if p["departamento"] == dep]
            t = tarjeta(rejilla)
            t.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
            f = tk.Frame(t, bg="white")
            f.pack(fill="both", expand=True, padx=14, pady=12)
            etiqueta(f, dep, True, TEXTO, 12).pack(anchor="w")
            etiqueta(f, ", ".join(sorted({p["municipio"] for p in ps})), color=GRIS, tam=9).pack(anchor="w")
            prom = sum(p["avance"] for p in ps) / len(ps)
            etiqueta(f, f"{len(ps)} {'proyecto' if len(ps) == 1 else 'proyectos'} · avance {pct(prom)}",
                     tam=9).pack(anchor="w", pady=(6, 4))
            if dep in resumen:
                conteo, total = resumen[dep]
                c = tk.Canvas(f, width=ANCHO_BARRA, height=14, bg="white", highlightthickness=0)
                c.pack(anchor="w")
                x = 0
                for est in ("Completada", "En proceso", "Retrasada", "No iniciada"):
                    w = ANCHO_BARRA * conteo[est] / total
                    if w > 0:
                        c.create_rectangle(x, 0, x + w, 14, fill=COLOR_BARRA[est], outline="")
                        x += w
                etiqueta(f, f"{total} actividades", color=GRIS, tam=9).pack(anchor="w", pady=(2, 0))

    # ----------------------------------------------------------------- acerca
    def sec_acerca(self):
        self.s_acerca, _ = self.seccion(
            "Acerca de este sitio",
            "Es un prototipo académico del Proyecto Integrador I (Ingeniería de Sistemas, Unifranz La Paz). "
            "Los proyectos, cifras y noticias son datos de ejemplo y no representan información real de la organización.",
            FONDO_ALT)

    def pie(self):
        p = tk.Frame(self.pagina, bg=MENU_ACTIVO)
        p.pack(fill="x")
        tk.Label(p, text="Prototipo académico · Sistema de registro y seguimiento de proyectos · Datos de ejemplo.",
                 bg=MENU_ACTIVO, fg=ROSA, font=("Helvetica", 9)).pack(side="left", padx=44, pady=16)
        tk.Button(p, text="Acceso del personal", command=self.app.ir_acceso, bg=MENU_ACTIVO, fg="white",
                  activebackground=MENU_ACTIVO, activeforeground="white", relief="flat", bd=0,
                  font=("Helvetica", 9, "underline"), cursor="hand2").pack(side="right", padx=44)
