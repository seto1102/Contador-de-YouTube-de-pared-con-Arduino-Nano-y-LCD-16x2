"""
Pone el contador en el menu Inicio de Windows y, si quieres, hace que arranque solo.
Se abre con Crear_accesos.bat. Se puede repetir para cambiar la eleccion.
"""

import os
import subprocess
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
VISIBLE = CARPETA / "Contador.bat"
OCULTO = CARPETA / "Contador_oculto.bat"
PARAR = CARPETA / "Parar_contador.bat"
ARRANQUE = "Contador de YouTube (arranque)"

# Los datos van en variables de entorno para no tener problemas con espacios ni tildes
CREAR = (
    "$c = [Environment]::GetFolderPath($env:YT_CARPETA);"
    "$a = (New-Object -ComObject WScript.Shell).CreateShortcut("
    "(Join-Path $c ($env:YT_NOMBRE + '.lnk')));"
    "$a.TargetPath = $env:YT_DESTINO;"
    "$a.WorkingDirectory = $env:YT_TRABAJO;"
    "$a.WindowStyle = [int]$env:YT_VENTANA;"
    "$a.IconLocation = $env:SystemRoot + '\\System32\\shell32.dll,18';"
    "$a.Save()"
)
BORRAR = (
    "$f = Join-Path ([Environment]::GetFolderPath($env:YT_CARPETA)) ($env:YT_NOMBRE + '.lnk');"
    "if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f }"
)


def powershell(orden, **datos):
    entorno = dict(os.environ, **{f"YT_{k.upper()}": str(v) for k, v in datos.items()})
    subprocess.run(["powershell", "-NoProfile", "-Command", "$ErrorActionPreference='Stop';" + orden],
                   env=entorno, check=True)


def crear(carpeta, nombre, destino, minimizada=False):
    powershell(CREAR, carpeta=carpeta, nombre=nombre, destino=destino,
               trabajo=CARPETA, ventana=7 if minimizada else 1)


def main():
    crear("Programs", "Contador de YouTube", VISIBLE)
    crear("Programs", "Contador de YouTube (oculto)", OCULTO)
    crear("Programs", "Parar contador de YouTube", PARAR)
    print("Listo: ya esta en el menu Inicio. Busca \"Contador\".")
    print()
    print("Quieres que arranque solo al encender el PC?")
    print("  1 = Si, oculto")
    print("  2 = Si, con la ventana minimizada")
    print("  3 = No (y lo quita si estaba puesto)")
    opcion = ""
    while opcion not in ("1", "2", "3"):
        opcion = input("Escribe 1, 2 o 3 y pulsa Intro: ").strip()
    if opcion == "3":
        powershell(BORRAR, carpeta="Startup", nombre=ARRANQUE)
        print("No arrancara solo.")
    else:
        crear("Startup", ARRANQUE, OCULTO if opcion == "1" else VISIBLE, minimizada=True)
        print("Hecho: arrancara solo la proxima vez que enciendas el PC.")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError) as error:
        print("No se han podido crear los accesos:", error)
        print("Hazlo a mano como explica el manual, apartado 6.5.")
