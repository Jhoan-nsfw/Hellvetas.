"""SISTEMA DE SEGUIMIENTO DE PROYECTOS - HELVETAS BOLIVIA (prototipo académico)

Arranque del programa.  Ejecutar:   python main.py      (en VS Code: botón Run)

Estructura (patrón MVC):
    modelo/       base de datos MySQL y reglas del sistema (clase Datos)
    vista/        pantallas de Tkinter (lo que se ve)
    controlador/  puente entre las pantallas y el modelo
    assets/       logos
    BD_helvetas_v2.sql   la base de datos (se importa en phpMyAdmin)
"""
from vista.app import App

if __name__ == "__main__":
    App().mainloop()
