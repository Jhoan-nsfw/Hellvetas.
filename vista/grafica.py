"""Gráfica 2B interactiva: avance acumulado y ritmo mensual de los proyectos."""
import math
import tkinter as tk

from vista.estilos import *

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MESES_LARGO = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"]

# color y trazo de cada serie (se reconocen por la primera palabra del nombre)
ESTILOS_SERIE = {
    "PBCC": ("#0B7A4B", None),
    "PADER": ("#14B87E", (6, 3)),
    "GIA": ("#2563EB", None),
    "Mercados": ("#1E88C8", (8, 3, 2, 3)),
    "FTP": ("#D97706", None),
    "PRRD": ("#DC2626", None),
}
PALETA_EXTRA = ["#7C3AED", "#DB2777", "#0891B2", "#65A30D", "#B45309"]
MESES_LLUVIA = (1, 2)        # desaceleración: época de lluvias / cierre fiscal
MESES_ACELERACION = (4, 5, 6)  # ejecución plena en campo
FONDO_PANEL = "#F8FAFD"
BORDE = "#CFD8E6"
REJILLA = "#DDE4EE"


def etiqueta_mes(m, corta=True):
    """(2026, 1) -> 'Ene 2026'."""
    return f"{MESES[m[1] - 1]} {m[0]}"


def nombre_corto(nombre):
    return nombre.split(" (")[0]


class GraficaEvolucion(tk.Canvas):
    """Dos paneles: arriba el avance acumulado y abajo cuánto subió cada mes.
    Se anima al aparecer, muestra los valores al pasar el mouse y cada serie se oculta
    o se muestra pulsando su nombre en la leyenda."""

    def __init__(self, padre, fuente, alto=560):
        super().__init__(padre, bg="white", height=alto, highlightthickness=1, highlightbackground=BORDE)
        self.fuente = fuente   # el controlador que entrega los datos de la gráfica
        self.info = {"meses": [], "series": []}
        self.ocultas = set()
        self.progreso = 1.0
        self.version = 0
        self.caja_leyenda = (0, 0, 0, 0)
        self.bind("<Configure>", lambda e: self.dibujar())
        self.bind("<Motion>", self.al_mover)
        self.bind("<Leave>", lambda e: self.delete("hover"))
        self.cargar(animar=True)

    # ------------------------------------------------------------ datos y animación
    def cargar(self, animar=False):
        self.info = self.fuente.evolucion()
        if animar:
            self.animar()
        else:
            self.progreso = 1.0
            self.dibujar()

    def animar(self):
        self.version += 1
        self.progreso = 0.0
        self.paso(self.version)

    def paso(self, version):
        try:
            if version != self.version or not self.winfo_exists():
                return
            self.progreso = min(1.0, self.progreso + 0.07)
            self.dibujar()
            if self.progreso < 1.0:
                self.after(28, lambda: self.paso(version))
        except tk.TclError:
            pass  # la ventana se cerró a mitad de la animación

    def estilo(self, k):
        nombre = self.info["series"][k]["nombre"]
        base = nombre.split(" ")[0].strip("(),.")
        if base in ESTILOS_SERIE:
            return ESTILOS_SERIE[base]
        return PALETA_EXTRA[k % len(PALETA_EXTRA)], None

    # ------------------------------------------------------------------ geometría
    def geometria(self):
        self.W = max(self.winfo_width(), 700)
        self.H = max(self.winfo_height(), 480)
        self.izq, self.der = 64, self.W - 20
        arriba0 = 34
        total = self.H - arriba0 - 58
        self.arriba = (arriba0, arriba0 + int(total * 0.52))
        self.abajo = (self.arriba[1] + 14, self.H - 58)

    def x_de(self, i):
        n = max(len(self.info["meses"]), 2)
        return self.izq + 30 + (self.der - self.izq - 60) * i / (n - 1)

    def escalas(self):
        vals_a = [v for s in self.info["series"] for v in s["avance"] if v is not None]
        vals_i = [v for s in self.info["series"] for v in s["incremento"] if v is not None]
        lo = max(0, math.floor((min(vals_a) - 5) / 10) * 10)
        self.rango_a = (lo - 5, 108)
        self.ticks_a = list(range(int(math.ceil(lo / 20.0) * 20), 101, 20))
        vmin = -0.2 if min(vals_i) >= 0 else math.floor(min(vals_i)) - 0.4
        vmax = max(vals_i) + 0.8
        self.rango_i = (vmin, vmax)
        self.ticks_i = list(range(int(math.ceil(vmin)), int(math.floor(vmax)) + 1))

    def y_de(self, panel, v):
        y0, y1 = self.arriba if panel == "a" else self.abajo
        lo, hi = self.rango_a if panel == "a" else self.rango_i
        return y1 - (y1 - y0) * (v - lo) / (hi - lo)

    # -------------------------------------------------------------------- dibujo
    def dibujar(self):
        self.delete("all")
        self.geometria()
        c = self
        meses = self.info["meses"]
        if not meses or not any(v is not None for s in self.info["series"] for v in s["avance"] + s["incremento"]):
            c.create_text(self.W / 2, self.H / 2, text="Todavía no hay datos de evolución mensual.",
                          font=FUENTE, fill=GRIS)
            return
        self.escalas()
        n = len(meses)
        c.create_text(self.W / 2, 14, font=FUENTE_B, fill=TEXTO,
                      text=f"Gráfica 2B: Evolución Mensual del Avance Físico y Ritmo de Ejecución "
                           f"({n} Meses: {etiqueta_mes(meses[0])} – {etiqueta_mes(meses[-1])})")
        for panel, caja in (("a", self.arriba), ("i", self.abajo)):
            self.panel(panel, caja)
        for i, m in enumerate(meses):  # nombres de los meses
            c.create_text(self.x_de(i), self.abajo[1] + 17, text=f"{MESES[m[1] - 1]}\n{m[0]}",
                          font=("Helvetica", 9), fill=TEXTO, justify="center")
        c.create_text((self.izq + self.der) / 2, self.H - 8, font=("Helvetica", 9), fill=GRIS,
                      text=f"Periodo Mensual Evaluado ({MESES_LARGO[meses[0][1] - 1].capitalize()} {meses[0][0]} – "
                           f"{MESES_LARGO[meses[-1][1] - 1].capitalize()} {meses[-1][0]})")
        self.series_en_paneles()
        self.leyenda()
        if self.progreso >= 1.0:
            self.notas()

    def panel(self, panel, caja):
        c = self
        y0, y1 = caja
        c.create_rectangle(self.izq, y0, self.der, y1, fill=FONDO_PANEL, outline=BORDE)
        meses = self.info["meses"]
        for numeros, x_ini, x_fin, color in ((MESES_LLUVIA, -0.3, 0.4, "#FBE9E7"),
                                             (MESES_ACELERACION, -0.3, 0.3, "#E6F6EA")):
            idx = [i for i, m in enumerate(meses) if m[1] in numeros]
            grupo = []
            for i in idx:  # tramos de meses seguidos
                if grupo and i == grupo[-1] + 1:
                    grupo.append(i)
                else:
                    if grupo:
                        self.franja(y0, y1, grupo, x_ini, x_fin, color)
                    grupo = [i]
            if grupo:
                self.franja(y0, y1, grupo, x_ini, x_fin, color)
        ticks = self.ticks_a if panel == "a" else self.ticks_i
        for v in ticks:
            y = self.y_de(panel, v)
            c.create_line(self.izq, y, self.der, y, fill=REJILLA, dash=(2, 4))
            c.create_text(self.izq - 8, y, text=f"{v:g}", anchor="e", font=FUENTE, fill=TEXTO)
        for i in range(len(meses)):
            c.create_line(self.x_de(i), y0, self.x_de(i), y1, fill=REJILLA, dash=(2, 4))
        c.create_text(16, (y0 + y1) / 2, angle=90, font=("Helvetica", 9), fill=GRIS,
                      text="Avance Acumulado (%)" if panel == "a" else "Incremento Mensual (Δ % / mes)")

    def franja(self, y0, y1, grupo, d_ini, d_fin, color):
        self.create_rectangle(self.x_de(grupo[0] + d_ini), y0, self.x_de(grupo[-1] + d_fin), y1,
                              fill=color, outline="")

    def series_en_paneles(self):
        n = len(self.info["meses"])
        limite = (n - 1) * self.progreso
        for k, s in enumerate(self.info["series"]):
            if s["nombre"] in self.ocultas:
                continue
            color, trazo = self.estilo(k)
            for panel, clave in (("a", "avance"), ("i", "incremento")):
                vals = s[clave]
                pts = []
                for i in range(n):
                    if vals[i] is None or i > limite + 1e-9:
                        if pts:
                            self.linea(pts, color, trazo)
                        pts = []
                        continue
                    pts.append((self.x_de(i), self.y_de(panel, vals[i])))
                    if i < limite < i + 1 and i + 1 < n and vals[i + 1] is not None:  # tramo a medias
                        f = limite - i
                        pts.append((self.x_de(i) + (self.x_de(i + 1) - self.x_de(i)) * f,
                                    self.y_de(panel, vals[i] + (vals[i + 1] - vals[i]) * f)))
                if pts:
                    self.linea(pts, color, trazo)
                for i in range(n):
                    if vals[i] is None or i > limite + 1e-9:
                        continue
                    x, y = self.x_de(i), self.y_de(panel, vals[i])
                    if panel == "a":
                        self.create_oval(x - 3.5, y - 3.5, x + 3.5, y + 3.5, fill=color, outline=color)
                    else:
                        self.create_rectangle(x - 3.5, y - 3.5, x + 3.5, y + 3.5, fill=color, outline=color)

    def linea(self, pts, color, trazo):
        if len(pts) < 2:
            return
        plano = [v for p in pts for v in p]
        if trazo:
            self.create_line(*plano, fill=color, width=2.5, dash=trazo)
        else:
            self.create_line(*plano, fill=color, width=2.5)

    # ------------------------------------------------------------------ leyenda
    def leyenda(self):
        series = self.info["series"]
        items = [("serie", k) for k in range(len(series))] + [("lluvia", None), ("acel", None)]
        filas = math.ceil(len(items) / 2)
        x0, y0 = self.izq + 8, self.arriba[0] + 8
        ancho, alto = 340, filas * 17 + 12
        self.caja_leyenda = (x0 - 4, y0 - 4, x0 - 4 + ancho, y0 - 4 + alto)
        self.create_rectangle(*self.caja_leyenda, fill="white", outline=BORDE)
        for pos, (tipo, k) in enumerate(items):
            col, fila = divmod(pos, filas)
            x, y = x0 + col * 175, y0 + 8 + fila * 17
            if tipo == "serie":
                s = series[k]
                oculta = s["nombre"] in self.ocultas
                color, trazo = self.estilo(k)
                color = "#B8B8B8" if oculta else color
                final = next((v for v in reversed(s["avance"]) if v is not None), None)
                texto = f"{s['nombre']} (Final: {final:.1f}%)" if final is not None else s["nombre"]
                etiqueta_tag = f"leg{k}"
                kw = {"dash": trazo} if trazo else {}
                self.create_line(x, y, x + 18, y, fill=color, width=2.5, tags=(etiqueta_tag,), **kw)
                self.create_oval(x + 6, y - 3, x + 12, y + 3, fill=color, outline=color, tags=(etiqueta_tag,))
                self.create_text(x + 22, y, text=texto, anchor="w", font=("Helvetica", 7),
                                 fill="#9A9A9A" if oculta else TEXTO, tags=(etiqueta_tag,))
                self.tag_bind(etiqueta_tag, "<Button-1>", lambda e, nom=s["nombre"]: self.alternar(nom))
                self.tag_bind(etiqueta_tag, "<Enter>", lambda e: self.configure(cursor="hand2"))
                self.tag_bind(etiqueta_tag, "<Leave>", lambda e: self.configure(cursor=""))
            else:
                color = "#FBE9E7" if tipo == "lluvia" else "#E6F6EA"
                texto = ("Desaceleración (Época de lluvias / Cierre fiscal)" if tipo == "lluvia"
                         else "Aceleración (Ejecución plena en campo)")
                self.create_rectangle(x, y - 5, x + 18, y + 5, fill=color, outline=BORDE)
                self.create_text(x + 22, y, text=texto, anchor="w", font=("Helvetica", 7), fill=TEXTO)

    def alternar(self, nombre):
        if nombre in self.ocultas:
            self.ocultas.discard(nombre)
        else:
            self.ocultas.add(nombre)
        self.progreso = 1.0
        self.dibujar()

    # -------------------------------------------------------------------- notas
    def caja_nota(self, x, y, lineas, color, fondo, destino):
        ancho = max(len(t) for t in lineas) * 5.4 + 14
        alto = len(lineas) * 13 + 8
        x = min(max(x, self.izq + 4), self.der - ancho - 4)
        y = min(max(y, self.abajo[0] + 4), self.abajo[1] - alto - 4)
        if destino:  # flecha desde la caja hasta el punto
            cx = min(max(destino[0], x), x + ancho)
            cy = y + alto if destino[1] > y + alto else (y if destino[1] < y else y + alto / 2)
            self.create_line(cx, cy, destino[0], destino[1], fill=color, arrow="last")
        self.create_rectangle(x, y, x + ancho, y + alto, fill=fondo, outline=color)
        for j, t in enumerate(lineas):
            self.create_text(x + 7, y + 5 + j * 13, text=t, anchor="nw", font=("Helvetica", 7), fill=color)

    def notas(self):
        meses = self.info["meses"]
        visibles = [(k, s) for k, s in enumerate(self.info["series"]) if s["nombre"] not in self.ocultas]
        if not visibles:
            return
        # 1) mayor ritmo del periodo
        mejor = None
        for k, s in visibles:
            for i, v in enumerate(s["incremento"]):
                if v is not None and (mejor is None or v > mejor[0]):
                    mejor = (v, k, i)
        if mejor:
            v, k, i = mejor
            x, y = self.x_de(i), self.y_de("i", v)
            self.caja_nota(x + 16, y - 10, [f"Pico de subida ({etiqueta_mes(meses[i])})", "Mayor ritmo del periodo",
                                           f"({nombre_corto(self.info['series'][k]['nombre'])} sube a +{v:.1f}%/mes)"],
                           "#1D4ED8", "#EAF1FF", (x + 4, y))
        # 2) menor ritmo entre los proyectos que todavía no terminan
        peor = None
        for k, s in visibles:
            for i, v in enumerate(s["incremento"]):
                if v is not None and s["avance"][i] is not None and s["avance"][i] < 100 \
                        and (peor is None or v < peor[0]):
                    peor = (v, k, i)
        if peor:
            v, k, i = peor
            x, y = self.x_de(i), self.y_de("i", v)
            lineas = [f"Caída de ritmo ({etiqueta_mes(meses[i])})"]
            if meses[i][1] in MESES_LLUVIA:
                lineas.append("Lluvias y demoras administrativas")
            lineas.append(f"({nombre_corto(self.info['series'][k]['nombre'])} cae a +{v:.1f}%/mes)")
            self.caja_nota(x - 60, self.y_de("i", self.rango_i[1] - 1.2), lineas, "#B91C1C", "#FDECEA", (x, y - 4))
        # 3) proyectos que ya llegaron al 100%
        cerrados = []
        for k, s in visibles:
            ult = s["avance"][-1]
            if ult is not None and ult >= 100:
                primero = next(i for i, v in enumerate(s["avance"]) if v is not None and v >= 100)
                cerrados.append((k, primero))
        if cerrados:
            desde = max(p for _, p in cerrados)
            nombres = " y ".join(nombre_corto(self.info["series"][k]["nombre"]) for k, _ in cerrados)
            k0 = cerrados[0][0]
            fin = self.info["series"][k0]["incremento"][-1]
            destino = (self.x_de(len(meses) - 1), self.y_de("i", fin if fin is not None else 0))
            rotulo = (f"({etiqueta_mes(meses[desde])} en adelante: 0% pendiente)" if desde < len(meses) - 1
                      else f"({etiqueta_mes(meses[desde])}: 0% pendiente)")
            self.caja_nota(self.x_de(len(meses) - 3) - 40, self.y_de("i", self.rango_i[1] - 2.0),
                           [f"Cierre 100% {nombres}", rotulo], "#0B7A4B", "#E8F8EF", destino)

    # ------------------------------------------------------------ al pasar el mouse
    def al_mover(self, e):
        self.delete("hover")
        meses = self.info["meses"]
        if not meses or self.progreso < 1.0:
            return
        x0, y0, x1, y1 = self.caja_leyenda
        if x0 <= e.x <= x1 and y0 <= e.y <= y1:
            return
        if self.arriba[0] <= e.y <= self.arriba[1]:
            panel, caja = "a", self.arriba
        elif self.abajo[0] <= e.y <= self.abajo[1]:
            panel, caja = "i", self.abajo
        else:
            return
        paso = (self.x_de(len(meses) - 1) - self.x_de(0)) / max(len(meses) - 1, 1)
        i = int(round((e.x - self.x_de(0)) / paso)) if paso else 0
        if not 0 <= i < len(meses) or abs(e.x - self.x_de(i)) > paso * 0.6:
            return
        x = self.x_de(i)
        self.create_line(x, caja[0], x, caja[1], fill="#8A94A6", dash=(3, 3), tags=("hover",))
        filas = []
        clave = "avance" if panel == "a" else "incremento"
        for k, s in enumerate(self.info["series"]):
            v = s[clave][i]
            if s["nombre"] in self.ocultas or v is None:
                continue
            color, _ = self.estilo(k)
            y = self.y_de(panel, v)
            self.create_oval(x - 5, y - 5, x + 5, y + 5, outline=color, width=2, tags=("hover",))
            filas.append((color, f"{nombre_corto(s['nombre'])}: " + (f"{v:.1f}%" if panel == "a" else f"+{v:.1f} pts")))
        if not filas:
            return
        titulo = f"{MESES_LARGO[meses[i][1] - 1].capitalize()} {meses[i][0]}"
        ancho = max(len(t) for _, t in filas + [(None, titulo)]) * 6.2 + 34
        alto = (len(filas) + 1) * 15 + 10
        bx = e.x + 16 if e.x + 16 + ancho < self.W - 4 else e.x - 16 - ancho
        by = min(max(e.y - alto / 2, 4), self.H - alto - 4)
        self.create_rectangle(bx, by, bx + ancho, by + alto, fill="white", outline="#8A94A6", tags=("hover",))
        self.create_text(bx + 10, by + 12, text=titulo, anchor="w", font=FUENTE_B, fill=TEXTO, tags=("hover",))
        for j, (color, texto) in enumerate(filas):
            yy = by + 12 + (j + 1) * 15
            self.create_rectangle(bx + 10, yy - 4, bx + 18, yy + 4, fill=color, outline=color, tags=("hover",))
            self.create_text(bx + 24, yy, text=texto, anchor="w", font=("Helvetica", 8), fill=TEXTO, tags=("hover",))
