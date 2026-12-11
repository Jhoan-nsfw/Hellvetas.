"""Capa de datos: conexión a MySQL (base sistema_helvetas) y reglas del sistema.

MODELO (la M de MVC). Aquí está todo el SQL; las pantallas no lo usan, le piden todo a los controladores.
Requiere:  pip install mysql-connector-python bcrypt   (la base es BD_helvetas_v2.sql)
"""
import base64
import hashlib
import hmac
import math
import os
import time
from datetime import datetime, date
from decimal import Decimal

try:
    import mysql.connector
    Error = mysql.connector.Error
except ModuleNotFoundError:  # falta instalar el conector
    mysql = None  # type: ignore
    Error = Exception  # type: ignore

try:
    import bcrypt
except ModuleNotFoundError:
    bcrypt = None  # type: ignore

# Datos de conexión a MySQL. Cámbialos si tu XAMPP usa otra configuración.
CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",          # en XAMPP, por defecto el usuario root no tiene contraseña
    "database": "sistema_helvetas",
}
MAX_FOTO = 500_000  # bytes (la foto se guarda en la base de datos)

# ---------------------------------------------------------------- constantes
DEPARTAMENTOS = ["La Paz", "Cochabamba", "Oruro", "Potosí", "Chuquisaca",
                 "Tarija", "Santa Cruz", "Beni", "Pando"]
ESTADOS = ["No iniciada", "En proceso", "Completada", "Retrasada"]          # actividades
ESTADOS_PROYECTO = ["En riesgo", "En ejecucion", "Al dia", "Terminado"]    # proyectos
TAMANOS = ["pequeno", "mediano", "grande"]

# Los tres niveles de interfaz del sistema
SUPER = "Super administrador"
ADMIN = "Administrador"
USUARIO = "Usuario"
PERFILES = [SUPER, ADMIN, USUARIO]
ROL_SUPER = "Super Administrador"   # esta base de datos no tiene ese rol; si algún día se crea, el sistema lo reconoce
ROL_ADMIN = "Administrador"

# Qué pantallas ve cada nivel
PERMISOS = {
    SUPER: ["Inicio", "Proyectos", "Actividades", "Avances", "Seguimiento",
            "Reportes", "Usuarios", "Bitácora"],
    ADMIN: ["Inicio", "Proyectos", "Actividades", "Avances", "Seguimiento",
            "Reportes", "Usuarios"],
    USUARIO: ["Inicio", "Proyectos", "Seguimiento", "Reportes"],  # solo consulta
}

MAX_INTENTOS = 3
BLOQUEO_SEGUNDOS = 30  # espera después de 3 errores de contraseña (cámbialo si quieres)
MENSAJE_INSTALAR = ("Falta instalar el conector de MySQL.\n\n"
                    "Abre una terminal y escribe:\n    pip install mysql-connector-python bcrypt")
MENSAJE_BCRYPT = "Falta instalar bcrypt (pip install bcrypt) para poder entrar con este usuario."


class ErrorBD(Exception):
    """Problema para conectarse a la base de datos."""


# ------------------------------------------------------------- reglas de rol
def nivel_de(rol):
    """Convierte el rol de la base de datos en uno de los 3 niveles de interfaz."""
    if rol == ROL_SUPER:
        return SUPER
    if rol == ROL_ADMIN:
        return ADMIN
    return USUARIO


def puede_editar(nivel):
    """Quién puede registrar y modificar proyectos, actividades y avances."""
    return nivel in (SUPER, ADMIN)


def puede_gestionar(nivel_actor, rol_objetivo):
    """El administrador solo gestiona usuarios comunes; el super administrador, a todos."""
    if nivel_actor == SUPER:
        return True
    return nivel_actor == ADMIN and nivel_de(rol_objetivo) == USUARIO


# ------------------------------------------------------------- utilidades
def fecha_valida(texto):
    """Devuelve un datetime si el texto es dd/mm/aaaa, o None."""
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y")
    except ValueError:
        return None


def _fecha(v, con_hora=False):
    """Fecha de MySQL (datetime, date o texto) -> dd/mm/aaaa."""
    formato = "%d/%m/%Y %H:%M" if con_hora else "%d/%m/%Y"
    if isinstance(v, datetime):
        return v.strftime(formato)
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    s = str(v)
    try:
        d = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") if len(s) > 10 else datetime.strptime(s[:10], "%Y-%m-%d")
    except ValueError:
        return s
    return d.strftime(formato)


def _num(v):
    """Decimal -> int si es entero (75.00 -> 75) o float con 2 decimales."""
    f = float(v)
    return int(f) if f == int(f) else round(f, 2)


def _limpiar(fila):
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in fila.items()}


def _numero(texto, minimo, maximo):
    try:
        n = float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None
    return n if minimo <= n <= maximo else None


def id_de_codigo(codigo):
    """'PRY-004' -> 4"""
    return int(str(codigo).split("-")[-1])


def cifrar_clave(clave):
    """Cifra la contraseña con bcrypt (si está instalado) o con sha256."""
    if bcrypt is None:
        return "sha256$" + hashlib.sha256(clave.encode("utf-8")).hexdigest()
    return bcrypt.hashpw(clave.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def clave_correcta(guardada, ingresada):
    """Acepta contraseñas bcrypt ($2...), sha256 (sha256$...) y texto plano."""
    if guardada.startswith("$2"):
        if bcrypt is None:
            raise ErrorBD(MENSAJE_BCRYPT)
        try:
            return bcrypt.checkpw(ingresada.encode("utf-8"), guardada.encode("utf-8"))
        except ValueError:
            return False
    if guardada.startswith("sha256$"):
        return hmac.compare_digest(guardada, "sha256$" + hashlib.sha256(ingresada.encode("utf-8")).hexdigest())
    return hmac.compare_digest(guardada.encode("utf-8"), ingresada.encode("utf-8"))


def _seguro(funcion):
    """Si MySQL falla al guardar, devuelve el error como texto en vez de cerrar el programa."""
    def envoltura(*args, **kw):
        try:
            return funcion(*args, **kw)
        except Error as e:
            return f"Error de base de datos: {e}"
        except ErrorBD as e:
            return str(e)
    return envoltura


SQL_PROYECTOS = """
    SELECT p.id_proyecto, p.nombre_proyecto, p.tamano, p.presupuesto, p.fecha_inicio, p.fecha_fin,
           p.avance_porcentaje, p.estado, p.id_municipio, p.id_usuario,
           m.nombre_municipio, m.departamento, u.nombre AS responsable
    FROM proyectos p
    JOIN municipios m ON m.id_municipio = p.id_municipio
    JOIN usuarios u ON u.id_usuario = p.id_usuario
    ORDER BY p.id_proyecto"""

SQL_ACTIVIDADES = """
    SELECT a.id_actividad, a.nombre_actividad, a.fecha_planificada, a.avance_porcentaje, a.estado,
           a.id_proyecto, a.id_usuario, u.nombre AS responsable, m.departamento, m.nombre_municipio
    FROM actividades a
    JOIN usuarios u ON u.id_usuario = a.id_usuario
    JOIN proyectos p ON p.id_proyecto = a.id_proyecto
    JOIN municipios m ON m.id_municipio = p.id_municipio
    ORDER BY a.id_actividad"""


class Datos:
    def __init__(self):
        self.actor = None    # usuario que tiene la sesión abierta (para anotarlo en la bitácora)
        self._bloqueos = {}  # usuario -> {"intentos": n, "hasta": momento}
        self.con = None
        self.conectar()

    # ------------------------------------------------------------ conexión
    def conectar(self):
        if mysql is None:
            raise ErrorBD(MENSAJE_INSTALAR)
        try:
            self.con = mysql.connector.connect(charset="utf8mb4", **CONFIG)
        except Error as e:
            raise ErrorBD(
                f"No se pudo conectar a la base de datos '{CONFIG['database']}'.\n\n{e}\n\n"
                "Revisa que:\n"
                "1. XAMPP tenga MySQL encendido (botón Start).\n"
                "2. Hayas importado BD_helvetas_v2.sql en phpMyAdmin.\n"
                "3. Los datos de CONFIG (al inicio de este archivo) sean correctos.")

    def _cursor(self):
        try:
            self.con.ping(reconnect=True, attempts=2, delay=1)
        except Error as e:
            raise ErrorBD(f"Se perdió la conexión con MySQL.\n\n{e}")
        return self.con.cursor(dictionary=True)

    def consulta(self, sql, params=()):
        cur = self._cursor()
        try:
            cur.execute(sql, params)
            return cur.fetchall()
        finally:
            cur.close()

    def ejecutar(self, sql, params=()):
        return self.transaccion([(sql, params)])

    def transaccion(self, pasos):
        """Ejecuta varias instrucciones juntas: o se guardan todas o ninguna."""
        cur = self._cursor()
        try:
            for sql, params in pasos:
                cur.execute(sql, params)
            self.con.commit()
            return cur.lastrowid
        except Error:
            self.con.rollback()
            raise
        finally:
            cur.close()

    # ------------------------------------------------------------- bitácora
    def registrar(self, usuario, evento, tabla="usuarios", id_registro=None, detalle=None):
        """Anota un evento en la tabla auditoria. Si el usuario no existe, guarda el nombre que escribieron."""
        try:
            f = self.consulta("SELECT id_usuario FROM usuarios WHERE usuario = %s", (usuario,))
            self.ejecutar(
                "INSERT INTO auditoria (id_usuario, usuario_intentado, accion, tabla_afectada, id_registro, detalle) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (f[0]["id_usuario"] if f else None, None if f else (usuario or "")[:50],
                 evento[:100], tabla, id_registro, detalle[:255] if detalle else None))
        except Exception:  # la bitácora nunca debe impedir que el programa siga
            pass
        if evento == "Cierre de sesión":
            self.actor = None

    def auditar(self, evento, tabla, id_registro=None, detalle=None):
        """Evento hecho por quien tiene la sesión abierta."""
        self.registrar(self.actor or "(sin sesión)", evento, tabla, id_registro, detalle)

    def bitacora(self, limite=500):
        filas = self.consulta(
            "SELECT a.fecha, a.accion, a.tabla_afectada, a.id_registro, a.detalle, a.usuario_intentado, u.usuario "
            "FROM auditoria a LEFT JOIN usuarios u ON u.id_usuario = a.id_usuario "
            "ORDER BY a.fecha DESC, a.id_auditoria DESC LIMIT %s", (limite,))
        res = []
        for f in filas:
            texto = f["accion"] + (f" ({f['detalle']})" if f["detalle"] else "")
            res.append({"fecha": _fecha(f["fecha"], True), "usuario": f["usuario"] or (f["usuario_intentado"] or "?"),
                        "evento": texto, "tabla": f["tabla_afectada"], "id": f["id_registro"]})
        return res

    # -------------------------------------------------------------- sesión
    def segundos_bloqueo(self, usuario):
        """Segundos que faltan para que ese usuario pueda volver a intentar (0 si no está bloqueado)."""
        est = self._bloqueos.get(usuario.strip().lower())
        if not est:
            return 0
        return max(0, math.ceil(est["hasta"] - time.time()))

    def esta_bloqueado(self, usuario):
        return self.segundos_bloqueo(usuario) > 0

    @_seguro
    def desbloquear(self, usuario):
        """Quita el bloqueo por intentos fallidos y también el bloqueo manual."""
        self._bloqueos.pop(usuario.strip().lower(), None)
        self.ejecutar("UPDATE usuarios SET estado = %s WHERE usuario = %s", (1, usuario))
        return ""

    def login(self, usuario, clave):
        """Devuelve (datos_de_sesion, mensaje_error)."""
        nombre = usuario.strip()
        filas = self.consulta(
            "SELECT u.id_usuario, u.nombre, u.usuario, u.contrasena, u.estado, r.nombre_rol "
            "FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.usuario = %s", (nombre,))
        if not filas:
            self.registrar(nombre or "(vacío)", "Intento con usuario inexistente")
            return None, "Usuario o contraseña incorrectos."
        f = filas[0]
        est = self._bloqueos.setdefault(nombre.lower(), {"intentos": 0, "hasta": 0.0})
        ahora = time.time()
        if est["hasta"] > ahora:
            return None, "Usuario bloqueado temporalmente por intentos fallidos."
        if est["hasta"]:  # el bloqueo ya terminó: empieza de cero
            est.update(intentos=0, hasta=0.0)
        if not f["estado"]:
            return None, "Este usuario está bloqueado. Pide a un administrador que lo desbloquee."
        try:
            correcta = clave_correcta(f["contrasena"], clave)
        except ErrorBD as e:
            return None, str(e)
        if not correcta:
            est["intentos"] += 1
            if est["intentos"] >= MAX_INTENTOS:
                est["hasta"] = ahora + BLOQUEO_SEGUNDOS
                self.registrar(f["usuario"], "Bloqueado por intentos fallidos")
                return None, "Demasiados intentos fallidos."
            self.registrar(f["usuario"], "Contraseña incorrecta")
            return None, "Usuario o contraseña incorrectos."
        est["intentos"] = 0
        self.actor = f["usuario"]
        self.registrar(f["usuario"], "Ingreso correcto")
        return ({"id": f["id_usuario"], "usuario": f["usuario"], "nombre": f["nombre"],
                 "rol": f["nombre_rol"], "perfil": nivel_de(f["nombre_rol"])}, "")

    # ------------------------------------------------------------- usuarios
    def roles(self):
        return [r["nombre_rol"] for r in self.consulta("SELECT nombre_rol FROM roles ORDER BY id_rol")]

    def roles_creables(self, nivel):
        """Roles que puede asignar cada nivel al crear un usuario."""
        if nivel == SUPER:
            return self.roles()
        if nivel == ADMIN:
            return [r for r in self.roles() if nivel_de(r) == USUARIO]
        return []

    def lista_usuarios(self):
        filas = self.consulta(
            "SELECT u.id_usuario, u.ci, u.nombre, u.usuario, u.correo, u.estado, u.foto, r.nombre_rol "
            "FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol ORDER BY u.id_usuario")
        return [{"id": f["id_usuario"], "ci": f["ci"], "nombre": f["nombre"], "usuario": f["usuario"],
                 "correo": f["correo"], "rol": f["nombre_rol"], "perfil": nivel_de(f["nombre_rol"]), "activo": bool(f["estado"]),
                 "foto": {"data": f["foto"]} if f["foto"] else None} for f in filas]

    # ----------------------------------------------------- gráfica de evolución mensual
    def _anotar(self, evento, tabla, detalle):
        """Deja constancia en la bitácora de lo que hizo quien tiene la sesión abierta."""
        if hasattr(self, "auditar"):
            self.auditar(evento, tabla, None, detalle)
        else:
            self.registrar(getattr(self, "actor", None) or "(sin sesión)", evento, tabla)

    @staticmethod
    def _decimal(texto, minimo, maximo):
        """Número con hasta 2 decimales entre minimo y maximo (acepta coma). None si no es válido."""
        import re as _re
        t = str(texto).strip().replace(",", ".")
        if not _re.fullmatch(r"-?\d{1,3}(\.\d{1,2})?", t):
            return None
        v = float(t)
        return round(v, 2) if minimo <= v <= maximo else None

    def evolucion(self):
        """Datos de la gráfica: {'meses': [(año, mes)...], 'series': [{'nombre', 'avance': [...], 'incremento': [...]}]}."""
        filas = self.consulta("SELECT serie, mes, avance_acumulado, incremento FROM evolucion_mensual "
                              "ORDER BY id_evolucion")
        clave = lambda f: tuple(int(x) for x in str(f["mes"])[:7].split("-"))
        meses = sorted({clave(f) for f in filas})
        por_serie = {}
        for f in filas:
            s = por_serie.setdefault(f["serie"], {"avance": {}, "incremento": {}})
            s["avance"][clave(f)] = float(f["avance_acumulado"])
            s["incremento"][clave(f)] = float(f["incremento"])
        return {"meses": meses,
                "series": [{"nombre": n, "avance": [s["avance"].get(m) for m in meses],
                            "incremento": [s["incremento"].get(m) for m in meses]}
                           for n, s in por_serie.items()]}

    @_seguro
    def guardar_evolucion(self, serie, mes, avance, incremento, nivel):
        """Cambia (o agrega) el avance de una serie en un mes. Solo administradores."""
        import re as _re
        if not puede_editar(nivel):
            return "No tienes permiso para cambiar la gráfica."
        serie = " ".join(str(serie).split())
        if not serie:
            return "Escribe o elige el proyecto de la gráfica."
        if len(serie) > 60:
            return "El nombre del proyecto es muy largo (máximo 60 caracteres)."
        if not _re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 ().,\-]+", serie):
            return "El nombre solo puede tener letras, números, espacios y los signos ( ) . , -"
        try:
            anio, m = mes
            valido = 2000 <= anio <= 2100 and 1 <= m <= 12
        except (TypeError, ValueError):
            valido = False
        if not valido:
            return "Elige un mes de la lista."
        av = self._decimal(avance, 0, 100)
        if av is None:
            return "El avance debe ser un número entre 0 y 100, con 2 decimales como máximo."
        fecha = f"{anio:04d}-{m:02d}-01"
        todos = sorted({str(f["mes"])[:10] for f in self.consulta("SELECT DISTINCT mes FROM evolucion_mensual")})
        if todos and fecha not in todos:
            ya, mm = int(todos[-1][:4]), int(todos[-1][5:7])
            sig = f"{ya + (mm == 12):04d}-{1 if mm == 12 else mm + 1:02d}-01"
            if fecha != sig:
                return f"Solo se puede agregar el mes que sigue al último de la gráfica ({sig[:7]})."
        filas = self.consulta("SELECT mes, avance_acumulado FROM evolucion_mensual WHERE serie = %s ORDER BY mes",
                              (serie,))
        if not filas and self.consulta("SELECT COUNT(DISTINCT serie) AS n FROM evolucion_mensual")[0]["n"] >= 10:
            return "La gráfica admite como máximo 10 proyectos."
        previas = [f for f in filas if str(f["mes"])[:10] < fecha]
        siguientes = [f for f in filas if str(f["mes"])[:10] > fecha]
        if previas and av < float(previas[-1]["avance_acumulado"]):
            return f"El avance acumulado no puede ser menor que el del mes anterior ({float(previas[-1]['avance_acumulado']):g}%)."
        if siguientes and av > float(siguientes[0]["avance_acumulado"]):
            return f"El avance acumulado no puede ser mayor que el del mes siguiente ({float(siguientes[0]['avance_acumulado']):g}%)."
        if str(incremento).strip() == "":
            if not previas:
                return "Para el primer mes del proyecto escribe también el incremento mensual."
            inc = round(av - float(previas[-1]["avance_acumulado"]), 2)
        else:
            inc = self._decimal(incremento, -100, 100)
            if inc is None:
                return "El incremento debe ser un número entre -100 y 100, con 2 decimales como máximo."
        actor = getattr(self, "actor", None)
        if any(str(f["mes"])[:10] == fecha for f in filas):
            self.ejecutar("UPDATE evolucion_mensual SET avance_acumulado = %s, incremento = %s, "
                          "actualizado_por = (SELECT id_usuario FROM usuarios WHERE usuario = %s) "
                          "WHERE serie = %s AND mes = %s", (av, inc, actor, serie, fecha))
        else:
            self.ejecutar("INSERT INTO evolucion_mensual (serie, mes, avance_acumulado, incremento, actualizado_por) "
                          "VALUES (%s, %s, %s, %s, (SELECT id_usuario FROM usuarios WHERE usuario = %s))",
                          (serie, fecha, av, inc, actor))
        if siguientes:  # el incremento del mes que sigue se calcula con el nuevo avance
            sg = siguientes[0]
            self.ejecutar("UPDATE evolucion_mensual SET incremento = %s WHERE serie = %s AND mes = %s",
                          (round(float(sg["avance_acumulado"]) - av, 2), serie, str(sg["mes"])[:10]))
        self._anotar("Gráfica actualizada", "evolucion_mensual", f"{serie} {fecha[:7]}: avance {av:g}%, incremento {inc:g}")
        return ""

    # ------------------------------------------------------- bloquear / desbloquear
    @_seguro
    def bloquear(self, usuario, nivel_actor, actor):
        """Bloqueo manual: el usuario no puede entrar hasta que alguien lo desbloquee."""
        u = next((x for x in self.lista_usuarios() if x["usuario"] == usuario), None)
        if u is None:
            return "No se encontró el usuario."
        if usuario == actor:
            return "No puedes bloquear tu propia cuenta."
        if not puede_gestionar(nivel_actor, u["rol"]):
            return "No tienes permiso para bloquear a este usuario."
        self.ejecutar("UPDATE usuarios SET estado = %s WHERE usuario = %s", (0, usuario))
        self._anotar("Usuario bloqueado", "usuarios", usuario)
        return ""

    def personas(self):
        """Personas a las que se puede asignar un proyecto o una actividad."""
        return [{"id": u["id"], "etiqueta": f"{u['nombre']} ({u['usuario']})"}
                for u in self.lista_usuarios() if u["rol"] != ROL_SUPER]

    @_seguro
    def crear_usuario(self, nombre, ci, usuario, correo, clave, rol, nivel_creador, foto=None):
        if not all(x.strip() for x in (nombre, ci, usuario, correo)) or not clave or not rol:
            return "Completa todos los campos obligatorios."
        if rol not in self.roles_creables(nivel_creador):
            return "No tienes permiso para crear usuarios con ese rol."
        if not (ci.strip().isdigit() and len(ci.strip()) == 9):
            return "El CI debe tener exactamente 9 dígitos."
        if "@" not in correo or "." not in correo.split("@")[-1]:
            return "El correo no parece válido."
        if len(clave) < 6:
            return "La contraseña debe tener al menos 6 caracteres."
        texto_foto = None
        if foto:
            texto_foto, error = self._texto_foto(foto)
            if error:
                return error
        for campo, valor, texto in (("usuario", usuario, "Ese nombre de usuario ya existe."),
                                    ("ci", ci, "Ya hay un usuario con ese CI."),
                                    ("correo", correo, "Ya hay un usuario con ese correo.")):
            if self.consulta(f"SELECT 1 AS x FROM usuarios WHERE {campo} = %s", (valor.strip(),)):
                return texto
        self.ejecutar(
            "INSERT INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, foto) "
            "VALUES (%s, %s, %s, %s, %s, (SELECT id_rol FROM roles WHERE nombre_rol = %s), %s)",
            (ci.strip(), nombre.strip(), usuario.strip(), correo.strip(), cifrar_clave(clave), rol, texto_foto))
        self.auditar("Usuario creado", "usuarios", detalle=f"{usuario.strip()} ({rol})")
        return ""

    # ----------------------------------------------------------------- fotos
    # La foto se guarda en la columna usuarios.foto como texto (base64).
    def foto_de(self, usuario):
        f = self.consulta("SELECT foto FROM usuarios WHERE usuario = %s", (usuario,))
        return {"data": f[0]["foto"]} if f and f[0]["foto"] else None

    def _texto_foto(self, foto):
        """Devuelve (texto_base64, error) a partir de la foto elegida."""
        try:
            if "data" in foto:
                return foto["data"], ""
            with open(foto["ruta"], "rb") as f:
                datos = f.read()
        except OSError as e:
            return None, f"No se pudo leer la foto: {e}"
        if len(datos) > MAX_FOTO:
            return None, "La foto pesa demasiado (máximo 500 KB). Elige una más pequeña o instala Pillow."
        return base64.b64encode(datos).decode("ascii"), ""

    def cambiar_foto(self, usuario, foto, nivel_actor, actor):
        """Cada quien cambia su propia foto; el administrador, la de los usuarios comunes."""
        u = next((x for x in self.lista_usuarios() if x["usuario"] == usuario), None)
        if u is None:
            return "No se encontró el usuario."
        if usuario != actor and not puede_gestionar(nivel_actor, u["rol"]):
            return "No tienes permiso para cambiar esa foto."
        texto, error = self._texto_foto(foto)
        if error:
            return error
        try:
            self.ejecutar("UPDATE usuarios SET foto = %s WHERE usuario = %s", (texto, usuario))
        except Error as e:
            return f"Error de base de datos: {e}"
        self.registrar(actor, "Foto de perfil actualizada", "usuarios", u["id"], usuario)
        return ""

    @_seguro
    def restablecer_clave(self, usuario, nueva, nivel_actor):
        u = next((x for x in self.lista_usuarios() if x["usuario"] == usuario), None)
        if u is None:
            return "No se encontró el usuario."
        if not puede_gestionar(nivel_actor, u["rol"]):
            return "No tienes permiso para cambiar esa contraseña."
        if len(nueva) < 6:
            return "La contraseña debe tener al menos 6 caracteres."
        self.ejecutar("UPDATE usuarios SET contrasena = %s WHERE usuario = %s", (cifrar_clave(nueva), usuario))
        self._bloqueos.pop(usuario.strip().lower(), None)
        self.auditar("Contraseña restablecida", "usuarios", u["id"], usuario)
        return ""

    # ------------------------------------------------------------ municipios
    def municipios(self):
        return [{"id": m["id_municipio"], "etiqueta": f"{m['nombre_municipio']} ({m['departamento']})"}
                for m in self.consulta("SELECT id_municipio, nombre_municipio, departamento "
                                       "FROM municipios ORDER BY departamento, nombre_municipio")]

    # ------------------------------------------------------------- proyectos
    def _proyecto(self, r):
        return {"id": r["id_proyecto"], "codigo": f"PRY-{r['id_proyecto']:03d}",
                "nombre": r["nombre_proyecto"], "tamano": r["tamano"],
                "presupuesto": int(r["presupuesto"]), "inicio": _fecha(r["fecha_inicio"]),
                "fin": _fecha(r["fecha_fin"]), "avance": _num(r["avance_porcentaje"]),
                "estado": r["estado"], "id_municipio": r["id_municipio"],
                "municipio": r["nombre_municipio"], "departamento": r["departamento"],
                "id_usuario": r["id_usuario"], "responsable": r["responsable"]}

    @property
    def proyectos(self):
        return [self._proyecto(r) for r in self.consulta(SQL_PROYECTOS)]

    def proyecto(self, codigo):
        i = id_de_codigo(codigo)
        return next((p for p in self.proyectos if p["id"] == i), None)

    def buscar_proyectos(self, texto="", estado="Todos", depto="Todos"):
        t = texto.strip().lower()
        return [p for p in self.proyectos
                if (not t or t in p["codigo"].lower() or t in p["nombre"].lower())
                and estado in ("Todos", p["estado"])
                and depto in ("Todos", p["departamento"])]

    def _validar_proyecto(self, d):
        if not d["nombre"].strip():
            return "Escribe el nombre del proyecto."
        if len(d["nombre"].strip()) > 150:
            return "El nombre es muy largo (máximo 150 caracteres)."
        if d["tamano"] not in TAMANOS:
            return "Selecciona el tamaño del proyecto."
        if d["estado"] not in ESTADOS_PROYECTO:
            return "Selecciona el estado del proyecto."
        if not d.get("id_municipio") or not d.get("id_usuario"):
            return "Selecciona el municipio y el responsable."
        pres = str(d["presupuesto"]).strip()
        if not pres.isdigit():
            return "El presupuesto debe ser un número entero (sin puntos ni letras)."
        avance = _numero(d["avance"], 0, 100)
        if avance is None:
            return "El avance debe ser un número entre 0 y 100."
        fi, ff = fecha_valida(d["inicio"]), fecha_valida(d["fin"])
        if not fi or not ff:
            return "Las fechas deben tener el formato dd/mm/aaaa."
        if not (2000 <= fi.year <= 2100 and 2000 <= ff.year <= 2100):
            return "Las fechas deben estar entre los años 2000 y 2100."
        if ff < fi:
            return "La fecha de fin no puede ser anterior a la de inicio."
        if d["estado"] == "Terminado" and avance != 100:
            return "Un proyecto terminado debe tener 100% de avance."
        return ""

    @_seguro
    def guardar_proyecto(self, d, id_proyecto=None):
        """d: nombre, tamano, presupuesto, inicio, fin, avance, estado, id_municipio, id_usuario."""
        error = self._validar_proyecto(d)
        if error:
            return error
        fi, ff = fecha_valida(d["inicio"]), fecha_valida(d["fin"])
        valores = (d["nombre"].strip(), d["tamano"], int(str(d["presupuesto"]).strip()),
                   fi.strftime("%Y-%m-%d 08:00:00"), ff.strftime("%Y-%m-%d 18:00:00"),
                   round(_numero(d["avance"], 0, 100), 2), d["estado"],
                   d["id_municipio"], d["id_usuario"])
        if id_proyecto is None:
            self.ejecutar(
                "INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, "
                "avance_porcentaje, estado, id_municipio, id_usuario) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                valores)
        else:
            self.ejecutar(
                "UPDATE proyectos SET nombre_proyecto=%s, tamano=%s, presupuesto=%s, fecha_inicio=%s, "
                "fecha_fin=%s, avance_porcentaje=%s, estado=%s, id_municipio=%s, id_usuario=%s "
                "WHERE id_proyecto=%s", valores + (id_proyecto,))
        self.auditar("Proyecto modificado" if id_proyecto else "Proyecto creado", "proyectos", id_proyecto,
                     d["nombre"].strip()[:100])
        return ""

    # ----------------------------------------------------------- actividades
    def _actividad(self, r):
        return {"id": r["id_actividad"], "descripcion": r["nombre_actividad"],
                "fecha": _fecha(r["fecha_planificada"]), "avance": _num(r["avance_porcentaje"]),
                "estado": r["estado"], "id_proyecto": r["id_proyecto"],
                "proyecto": f"PRY-{r['id_proyecto']:03d}", "id_usuario": r["id_usuario"],
                "responsable": r["responsable"], "departamento": r["departamento"],
                "municipio": r["nombre_municipio"]}

    @property
    def actividades(self):
        return [self._actividad(r) for r in self.consulta(SQL_ACTIVIDADES)]

    def actividades_de(self, codigo):
        i = id_de_codigo(codigo)
        return [a for a in self.actividades if a["id_proyecto"] == i]

    @_seguro
    def guardar_actividad(self, codigo, descripcion, fecha, id_responsable):
        if not codigo or self.proyecto(codigo) is None:  # una actividad no puede existir sin proyecto
            return "Selecciona un proyecto válido."
        if not descripcion.strip() or not fecha.strip() or not id_responsable:
            return "Completa los campos obligatorios (*)."
        if len(descripcion.strip()) > 150:
            return "La descripción es muy larga (máximo 150 caracteres)."
        f = fecha_valida(fecha)
        if not f:
            return "La fecha debe tener el formato dd/mm/aaaa."
        self.ejecutar(
            "INSERT INTO actividades (nombre_actividad, fecha_planificada, id_proyecto, id_usuario) "
            "VALUES (%s, %s, %s, %s)",
            (descripcion.strip(), f.strftime("%Y-%m-%d"), id_de_codigo(codigo), id_responsable))
        self.auditar("Actividad creada", "actividades", None, descripcion.strip()[:100])
        return ""

    @_seguro
    def actualizar_actividad(self, id_act, estado, avance):
        if estado not in ESTADOS:
            return "Selecciona un estado."
        n = _numero(avance, 0, 100)
        if n is None:
            return "El avance debe ser un número entre 0 y 100."
        if estado == "Completada" and n != 100:
            return "Una actividad completada debe tener 100% de avance."
        antes = self.consulta("SELECT avance_porcentaje, estado FROM actividades WHERE id_actividad = %s", (id_act,))
        self.ejecutar("UPDATE actividades SET estado = %s, avance_porcentaje = %s WHERE id_actividad = %s",
                      (estado, round(n, 2), id_act))
        if antes:
            self.auditar("Actividad actualizada", "actividades", id_act,
                         f"avance de {_num(antes[0]['avance_porcentaje'])}% a {_num(n)}%; estado {antes[0]['estado']} -> {estado}")
        return ""

    # ---------------------------------------------------------- seguimientos
    def seguimientos_de(self, codigo):
        filas = self.consulta(
            "SELECT s.fecha, s.avance_registrado, s.observacion, u.nombre "
            "FROM seguimientos s JOIN usuarios u ON u.id_usuario = s.id_usuario "
            "WHERE s.id_proyecto = %s ORDER BY s.fecha DESC, s.id_seguimiento DESC",
            (id_de_codigo(codigo),))
        return [{"fecha": _fecha(f["fecha"], True), "avance": _num(f["avance_registrado"]),
                 "observacion": f["observacion"], "usuario": f["nombre"]} for f in filas]

    def noticias(self):
        """Novedades para el sitio público: los seguimientos de todos los proyectos, del más nuevo al más viejo."""
        filas = self.consulta(
            "SELECT s.fecha, s.avance_registrado, s.observacion, s.id_proyecto, "
            "p.nombre_proyecto, m.nombre_municipio, m.departamento "
            "FROM seguimientos s JOIN proyectos p ON p.id_proyecto = s.id_proyecto "
            "JOIN municipios m ON m.id_municipio = p.id_municipio "
            "ORDER BY s.fecha DESC, s.id_seguimiento DESC")
        return [{"fecha": _fecha(f["fecha"]), "avance": _num(f["avance_registrado"]),
                 "observacion": f["observacion"], "proyecto": f["nombre_proyecto"],
                 "codigo": f"PRY-{f['id_proyecto']:03d}", "municipio": f["nombre_municipio"],
                 "departamento": f["departamento"]} for f in filas]

    @_seguro
    def registrar_seguimiento(self, codigo, avance, observacion, estado, id_usuario):
        """Guarda el seguimiento y actualiza el avance y el estado del proyecto."""
        if not codigo or self.proyecto(codigo) is None:
            return "Selecciona un proyecto."
        n = _numero(avance, 0, 100)
        if n is None:
            return "El avance debe ser un número entre 0 y 100."
        if not observacion.strip():
            return "Escribe una observación."
        if estado not in ESTADOS_PROYECTO:
            return "Selecciona el estado del proyecto."
        if estado == "Terminado" and n != 100:
            return "Un proyecto terminado debe tener 100% de avance."
        i = id_de_codigo(codigo)
        antes = self.proyecto(codigo)
        self.transaccion([
            ("INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario) "
             "VALUES (%s, %s, %s, %s)", (round(n, 2), observacion.strip(), i, id_usuario)),
            ("UPDATE proyectos SET avance_porcentaje = %s, estado = %s WHERE id_proyecto = %s",
             (round(n, 2), estado, i)),
        ])
        self.auditar("Seguimiento registrado", "seguimientos", i,
                     f"avance de {antes['avance']}% a {_num(n)}%; estado {antes['estado']} -> {estado}")
        return ""

    # ------------------------------------------------- consulta y seguimiento
    def seguimiento(self, proyecto="Todos", depto="Todos", responsable="Todos",
                    estado="Todos", desde=""):
        """Lista de (actividad, proyecto) que cumplen los filtros."""
        fd = fecha_valida(desde) if desde.strip() else None
        por_id = {p["id"]: p for p in self.proyectos}
        filas = []
        for a in self.actividades:
            p = por_id[a["id_proyecto"]]
            if proyecto not in ("Todos", a["proyecto"]):
                continue
            if depto not in ("Todos", p["departamento"]):
                continue
            if responsable not in ("Todos", a["responsable"]):
                continue
            if estado not in ("Todos", a["estado"]):
                continue
            if fd and fecha_valida(a["fecha"]) < fd:
                continue
            filas.append((a, p))
        return filas

    # --------------------------------------------------------------- reportes
    def resumen_estados(self):
        acts = self.actividades
        return {e: sum(1 for a in acts if a["estado"] == e) for e in ESTADOS}

    def resumen_departamentos(self):
        """(departamento, {estado: n}, total) de las actividades, solo departamentos con actividades."""
        acts = self.actividades
        res = []
        for d in DEPARTAMENTOS:
            de = [a for a in acts if a["departamento"] == d]
            if de:
                res.append((d, {e: sum(1 for a in de if a["estado"] == e) for e in ESTADOS}, len(de)))
        return res

    # Reportes (se calculan con los datos de las tablas)
    def reporte_departamentos(self):
        grupos = {}
        for p in self.proyectos:
            grupos.setdefault(p["departamento"], []).append(p)
        filas = []
        for dep in sorted(grupos):
            ps = grupos[dep]
            total = sum(p["presupuesto"] for p in ps)
            filas.append({"departamento": dep, "total_proyectos": len(ps), "presupuesto_total": total,
                          "promedio_simple": round(sum(p["avance"] for p in ps) / len(ps), 2),
                          "promedio_ponderado": round(sum(p["presupuesto"] * p["avance"] for p in ps) / total, 2)
                          if total else 0})
        return filas

    def reporte_brecha(self):
        """Avance real frente al avance que debería llevar según las fechas del proyecto."""
        ahora = datetime.now()
        filas = []
        for p in self.proyectos:
            ini, fin = fecha_valida(p["inicio"]), fecha_valida(p["fin"])
            duracion = (fin - ini).total_seconds() if ini and fin else 0
            esperado = max(0.0, min(100.0, (ahora - ini).total_seconds() / duracion * 100)) if duracion > 0 else 0.0
            real = float(p["avance"])
            filas.append({"id_proyecto": p["id"], "nombre_proyecto": p["nombre"], "tamano": p["tamano"],
                          "estado": p["estado"], "avance_real": _num(real),
                          "avance_esperado_tiempo": round(esperado, 2), "desviacion_delta": round(real - esperado, 2)})
        return sorted(filas, key=lambda f: f["desviacion_delta"])

    def reporte_eficiencia(self):
        acts = self.actividades
        filas = []
        for e in ESTADOS:
            n = sum(1 for a in acts if a["estado"] == e)
            if n:
                filas.append({"estado": e, "cantidad": n, "porcentaje": round(n * 100 / len(acts), 2)})
        return sorted(filas, key=lambda f: -f["cantidad"])
