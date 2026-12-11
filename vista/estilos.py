"""Colores, fuentes y piezas reutilizables (tablas, botones, etc.).
Todas las pantallas usan estas funciones para verse iguales.
"""
import os
import base64
import io
import tkinter as tk
from tkinter import ttk, filedialog

# los logos están en la carpeta assets, al lado de vista/
CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


ROJO = "#A52323"  # el mismo rojo del logo de Helvetas
ROJO_OSCURO = "#7E1A1A"
ROSA = "#F2C9C9"
MENU = ROJO
MENU_HOVER = "#8E1E1E"
MENU_ACTIVO = "#6F1515"
ACENTO = ROJO

# Un color por tipo de usuario (la clave es el nivel que devuelve datos.nivel_de):
#   Usuario (solo consulta) = el rojo original, Administrador = rojo oscuro,
#   Super administrador = vino casi negro con detalles dorados.
TEMAS = {
    "Usuario": {"color": "#A52323", "hover": "#8E1E1E", "activo": "#6F1515", "oscuro": "#7E1A1A",
                "suave": "#F2C9C9", "sel": "#F0C9C9", "dorado": "#A52323", "logo": "logo_menu.png"},
    "Administrador": {"color": "#6E1219", "hover": "#5A0F15", "activo": "#420A0F", "oscuro": "#4F0D12",
                      "suave": "#E8C4C8", "sel": "#EBCBCF", "dorado": "#6E1219", "logo": "logo_menu_admin.png"},
    "Super administrador": {"color": "#3B0B12", "hover": "#2D080E", "activo": "#1B0509", "oscuro": "#25070C",
                            "suave": "#E6D3D5", "sel": "#E9D6D8", "dorado": "#D4A94B", "logo": "logo_menu_super.png"},
}
TEMA = dict(TEMAS["Usuario"])  # tema que está en uso ahora


def set_tema(nivel):
    """Cambia el color del programa según el tipo de usuario. Llama después a aplicar_estilos."""
    TEMA.clear()
    TEMA.update(TEMAS.get(nivel, TEMAS["Usuario"]))
FONDO = "#F6F4F4"
TEXTO = "#241B1B"
GRIS = "#665A5A"
BORDE = "#D9CFCF"
GRIS_CLARO = "#EFE7E7"
ERROR = "#A33A12"
FUENTE = ("Helvetica", 10)
FUENTE_B = ("Helvetica", 10, "bold")

# (fondo, texto) de cada estado, igual que en los mockups
COLOR_ESTADO = {
    "No iniciada": ("#E6EAE8", "#3F4C46"),
    "En proceso": ("#DCE9F7", "#14477F"),
    "Completada": ("#DDF0E6", "#1E5C42"),
    "Retrasada": ("#FBE6CF", "#8A3F06"),
    # estados de los proyectos
    "En riesgo": ("#FBE6CF", "#8A3F06"),
    "En ejecucion": ("#DCE9F7", "#14477F"),
    "Al dia": ("#DDF0E6", "#1E5C42"),
    "Terminado": ("#E6EAE8", "#3F4C46"),
}
COLOR_BARRA = {"Completada": "#1E5C42", "En proceso": "#2D6FB8",
               "Retrasada": "#B45309", "No iniciada": "#B9C5BF"}


# ---------------------------------------------------------------- utilidades
def cargar_logo(nombre):
    """Carga un PNG de la carpeta del programa. Devuelve None si no lo encuentra."""
    try:
        return tk.PhotoImage(file=os.path.join(CARPETA, nombre))
    except tk.TclError:
        return None


def aplicar_estilos(raiz):
    s = ttk.Style(raiz)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    s.configure("Treeview", rowheight=26, font=FUENTE, background="white",
                fieldbackground="white", foreground=TEXTO)
    s.configure("Treeview.Heading", font=FUENTE_B, background=GRIS_CLARO,
                foreground=TEXTO, relief="flat")
    s.map("Treeview", background=[("selected", TEMA["sel"])],
          foreground=[("selected", TEXTO)])


def tarjeta(padre, **kw):
    return tk.Frame(padre, bg="white", highlightbackground=BORDE,
                    highlightthickness=1, **kw)


def etiqueta(padre, texto, negrita=False, color=TEXTO, tam=10, **kw):
    fuente = ("Helvetica", tam, "bold" if negrita else "normal")
    return tk.Label(padre, text=texto, bg=padre["bg"], fg=color, font=fuente,
                    anchor="w", **kw)


# Los 3 puntitos que explican los colores de estado (los mismos de las barras y las tablas).
INDICADORES = [(COLOR_BARRA["Completada"], "Al día / completado"),
               (COLOR_BARRA["En proceso"], "En proceso"),
               (COLOR_BARRA["Retrasada"], "En riesgo / retrasado")]


def leyenda_estados(padre, fondo=None):
    """Fila con tres puntos de color y su significado. Sirve para que nadie olvide qué indica cada color."""
    fondo = fondo or padre["bg"]
    fila = tk.Frame(padre, bg=fondo)
    for color, texto in INDICADORES:
        punto = tk.Canvas(fila, width=12, height=12, bg=fondo, highlightthickness=0)
        punto.create_oval(1, 1, 11, 11, fill=color, outline="")
        punto.pack(side="left")
        tk.Label(fila, text=texto, bg=fondo, fg=GRIS, font=("Helvetica", 9)).pack(side="left", padx=(4, 16))
    return fila


def boton(padre, texto, comando, primario=True):
    if primario:
        return tk.Button(padre, text=texto, command=comando, bg=TEMA["color"], fg="white",
                         activebackground=TEMA["oscuro"], activeforeground="white",
                         relief="flat", padx=16, pady=7, font=FUENTE_B, cursor="hand2")
    return tk.Button(padre, text=texto, command=comando, bg="white", fg=TEXTO,
                     activebackground=GRIS_CLARO, relief="solid", bd=1,
                     padx=16, pady=6, font=FUENTE_B, cursor="hand2")


def crear_tabla(padre, columnas, anchos, alto=10):
    marco = tk.Frame(padre, bg="white")
    tabla = ttk.Treeview(marco, columns=columnas, show="headings", height=alto,
                         selectmode="browse")
    for c, w in zip(columnas, anchos):
        tabla.heading(c, text=c)
        tabla.column(c, width=w, anchor="w")
    barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=barra.set)
    tabla.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")
    for estado, (bg, fg) in COLOR_ESTADO.items():
        tabla.tag_configure(estado, background=bg, foreground=fg)
    return marco, tabla


def combo(padre, valores, valor=None, ancho=22):
    c = ttk.Combobox(padre, values=valores, state="readonly", width=ancho, font=FUENTE)
    if valor is not None:
        c.set(valor)
    elif valores:
        c.current(0)
    return c


class Pantalla(tk.Frame):
    """Base de todas las pantallas del módulo principal."""
    titulo = ""
    subtitulo = ""
    mostrar_leyenda = True   # los 3 puntos de colores; se apaga en las pantallas sin estados

    def __init__(self, padre, app):
        super().__init__(padre, bg=FONDO, padx=28, pady=22)
        self.app = app
        self.ctrl = app.ctrl
        cab = tk.Frame(self, bg=FONDO)
        cab.pack(fill="x")
        izq = tk.Frame(cab, bg=FONDO)
        izq.pack(side="left")
        etiqueta(izq, self.titulo, True, TEXTO, 18).pack(anchor="w")
        if self.subtitulo:
            etiqueta(izq, self.subtitulo, color=GRIS).pack(anchor="w")
        if self.mostrar_leyenda:
            leyenda_estados(izq, FONDO).pack(anchor="w", pady=(6, 0))
        self.zona_acciones = tk.Frame(cab, bg=FONDO)
        self.zona_acciones.pack(side="right")
        self.cuerpo = tk.Frame(self, bg=FONDO)
        self.cuerpo.pack(fill="both", expand=True, pady=(14, 0))
        self.construir()

    def construir(self):
        raise NotImplementedError


# ---------------------------------------------------------------- fotos de usuarios
def procesar_foto(ruta, lado=96):
    """Prepara la foto de un usuario. Devuelve (foto, error).
    Con Pillow (pip install pillow) acepta JPG, PNG, etc. y la recorta en círculo.
    Sin Pillow solo acepta PNG o GIF."""
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError:
        Image = None
    if Image is not None:
        try:
            im = ImageOps.exif_transpose(Image.open(ruta)).convert("RGBA")
        except Exception:
            return None, "No se pudo abrir esa imagen."
        w, h = im.size
        c = min(w, h)
        izq, arr = (w - c) // 2, (h - c) // 2
        im = im.crop((izq, arr, izq + c, arr + c)).resize((lado, lado), Image.LANCZOS)
        mascara = Image.new("L", (lado * 4, lado * 4), 0)
        ImageDraw.Draw(mascara).ellipse((0, 0, lado * 4 - 1, lado * 4 - 1), fill=255)
        im.putalpha(mascara.resize((lado, lado), Image.LANCZOS))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return {"data": base64.b64encode(buf.getvalue()).decode()}, ""
    if ruta.lower().rsplit(".", 1)[-1] not in ("png", "gif"):
        return None, ("Para usar fotos JPG hay que instalar Pillow (pip install pillow). "
                      "Mientras tanto, elige una imagen PNG o GIF.")
    try:
        tk.PhotoImage(file=ruta)
    except tk.TclError:
        return None, "No se pudo abrir esa imagen."
    return {"ruta": ruta}, ""


def cargar_foto(foto, lado=32):
    """Devuelve la foto como PhotoImage de ese tamaño en píxeles (o None si no hay foto)."""
    if not foto:
        return None
    try:
        img = tk.PhotoImage(data=foto["data"]) if "data" in foto else tk.PhotoImage(file=foto["ruta"])
    except tk.TclError:
        return None
    f = max(1, -(-max(img.width(), img.height()) // lado))  # redondea hacia arriba
    return img.subsample(f) if f > 1 else img


def foto_vacia(lado=24, color="#D9CACA"):
    """Círculo gris que se usa cuando el usuario no tiene foto."""
    img = tk.PhotoImage(width=lado, height=lado)
    r = lado / 2
    for y in range(lado):
        dy = y + 0.5 - r
        dx = (r * r - dy * dy) ** 0.5 if abs(dy) < r else 0
        if dx:
            img.put(color, to=(int(r - dx), y, int(r + dx), y + 1))
    return img


def elegir_foto():
    """Abre el selector de archivos. Devuelve (foto, error); foto es None si se canceló."""
    ruta = filedialog.askopenfilename(
        title="Elegir foto",
        filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Todos los archivos", "*.*")])
    if not ruta:
        return None, ""
    return procesar_foto(ruta)
