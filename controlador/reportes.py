"""Controlador de reportes y de la gráfica de evolución mensual (consultar y actualizar)."""
import csv


class ControladorReportes:
    def __init__(self, datos):
        self.datos = datos

    def por_departamento(self):
        return self.datos.reporte_departamentos()

    def brecha_temporal(self):
        return self.datos.reporte_brecha()

    def eficiencia(self):
        return self.datos.reporte_eficiencia()

    def resumen_departamentos(self):
        return self.datos.resumen_departamentos()

    # ---- gráfica de evolución mensual ----
    def evolucion(self):
        return self.datos.evolucion()

    def guardar_evolucion(self, serie, mes, avance, incremento, perfil):
        """Valida y guarda un dato de la gráfica. Devuelve '' o el mensaje de error."""
        return self.datos.guardar_evolucion(serie, mes, avance, incremento, perfil)

    # ---- exportar ----
    def exportar_departamentos(self, ruta, filas):
        """Escribe el reporte por departamento en un CSV (se abre con Excel)."""
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Departamento", "Proyectos", "Presupuesto total (Bs)", "Avance simple (%)",
                        "Avance ponderado (%)"])
            for r in filas:
                w.writerow([r["departamento"], r["total_proyectos"], int(r["presupuesto_total"]),
                            r["promedio_simple"], r["promedio_ponderado"]])
