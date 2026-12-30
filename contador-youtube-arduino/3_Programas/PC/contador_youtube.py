"""
Contador de YouTube para Arduino + LCD 16x2 (parte del PC)

Instalar (una sola vez):
    pip install pyserial google-api-python-client google-auth-oauthlib

Probar la pantalla con datos inventados, sin configurar Google:
    python contador_youtube.py --demo

Uso normal (necesita client_secret.json en esta misma carpeta):
    python contador_youtube.py             con la ventana a la vista
    python contador_youtube.py --oculto    sin ventana (apunta todo en contador.log)
    python contador_youtube.py --parar     para el que este en marcha
    python contador_youtube.py --ajustar   pone las visitas de 48 h de YouTube Studio

Si ya hay uno en marcha, el nuevo lo para y ocupa su sitio.
"""

import json
import math
import os
import socket
import subprocess
import sys
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import serial
from serial.tools import list_ports

# ---------------- AJUSTES ----------------
PUERTO = ""                  # vacio = buscar solo. O fijo: "COM3", "/dev/ttyUSB0"
CADA_CUANTO_YOUTUBE = 60     # segundos entre consultas de suscriptores y visitas
CADA_CUANTO_LISTA = 900      # segundos entre busquedas de videos nuevos
CADA_CUANTO_HORAS = 1800     # segundos entre consultas de 7 dias y 12 meses
PUERTO_CONTROL = 47615       # puerto interno para pararlo desde otra ventana
# -----------------------------------------

CARPETA = Path(__file__).resolve().parent
SECRETO = CARPETA / "client_secret.json"
TOKEN = CARPETA / "token.json"
ESTADO = CARPETA / "estado.json"
REGISTRO = CARPETA / "contador.log"
ORDEN_PARAR = b"CONTADOR-PARAR"
PERIODOS = [("60 min", 3600), ("24 h", 86400), ("48 h", 172800)]
PERMISOS = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


# ---------- Visible, oculto y parar ----------

class Registro:
    """Guarda los mensajes en contador.log cuando no hay ventana. No pasa de 300 KB."""

    def __init__(self):
        self.archivo = open(REGISTRO, "w", encoding="utf-8", errors="replace")

    def write(self, texto):
        if self.archivo.tell() > 300_000:
            self.archivo.seek(0)
            self.archivo.truncate()
        self.archivo.write(texto)
        self.archivo.flush()

    def flush(self):
        self.archivo.flush()


def parar_anterior():
    """Pide al contador que este en marcha que se cierre. Devuelve si habia uno."""
    try:
        with socket.create_connection(("127.0.0.1", PUERTO_CONTROL), timeout=2) as conexion:
            conexion.sendall(ORDEN_PARAR)
            conexion.recv(16)  # se queda esperando hasta que el otro se cierra
    except ConnectionRefusedError:
        return False
    except ConnectionError:
        return True  # se ha cerrado
    except OSError:
        return False
    return True


def atender_parada():
    """Escucha, solo dentro de este PC, la orden de parar."""
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    for intento in range(10):
        try:
            servidor.bind(("127.0.0.1", PUERTO_CONTROL))
            break
        except OSError:
            time.sleep(0.5)
    else:
        print("Aviso: no se podra parar desde otra ventana")
        return
    servidor.listen()

    def escuchar():
        while True:
            try:
                cliente, _ = servidor.accept()
                cliente.settimeout(2)
                if cliente.recv(64) == ORDEN_PARAR:
                    print("Parado desde otra ventana")
                    os._exit(0)
                cliente.close()
            except OSError:
                pass

    threading.Thread(target=escuchar, daemon=True).start()


def lanzar_oculto(demo):
    """Abre otra copia del programa sin ventana."""
    orden = [sys.executable, str(Path(__file__).resolve()), "--fondo"]
    if demo:
        orden.append("--demo")
    subprocess.Popen(
        orden, cwd=CARPETA, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        start_new_session=os.name != "nt",
    )


# ---------- Arduino ----------

def conectar_arduino():
    """Prueba los puertos USB hasta que uno responda YTLCD."""
    if PUERTO:
        puertos = [PUERTO]
    else:
        puertos = [p.device for p in list_ports.comports() if p.vid is not None]
    for puerto in puertos:
        conexion = None
        try:
            conexion = serial.Serial(puerto, 9600, timeout=1, write_timeout=2)
            time.sleep(2.5)  # el Arduino se reinicia al abrir el puerto
            conexion.reset_input_buffer()
            for _ in range(3):
                conexion.write(b"\n?\n")
                if b"YTLCD" in conexion.readline():
                    print(f"Arduino encontrado en {puerto}")
                    return conexion
        except (serial.SerialException, OSError) as error:
            print(f"No se puede usar {puerto}: {error}")
        if conexion is not None:
            conexion.close()
    return None


def enviar(conexion, paginas):
    for i, (linea1, linea2) in enumerate(paginas):
        conexion.write(f"{i};{linea1[:16]};{linea2[:16]}\n".encode("ascii", "replace"))
        time.sleep(0.05)
    conexion.write(f"T;{len(paginas)}\n".encode("ascii"))


# ---------- YouTube ----------

def iniciar_sesion():
    from google.auth.exceptions import RefreshError, TransportError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    credenciales = None
    if TOKEN.exists():
        credenciales = Credentials.from_authorized_user_file(str(TOKEN), PERMISOS)
        if not credenciales.valid:
            try:
                credenciales.refresh(Request())
            except RefreshError:
                credenciales = None
            except TransportError:
                print("Sin internet: se reintentara solo")
    if credenciales is None:
        if not SECRETO.exists():
            sys.exit(f"Falta el archivo client_secret.json en {CARPETA}")
        print("Se abre el navegador: entra con la cuenta de tu canal")
        flujo = InstalledAppFlow.from_client_secrets_file(str(SECRETO), PERMISOS)
        credenciales = flujo.run_local_server(port=0)
    TOKEN.write_text(credenciales.to_json(), encoding="utf-8")

    return (
        build("youtube", "v3", credentials=credenciales, cache_discovery=False),
        build("youtubeAnalytics", "v2", credentials=credenciales, cache_discovery=False),
    )


def permiso_caducado(error):
    return type(error).__name__ == "RefreshError" and "invalid_grant" in str(error)


def leer_canal(youtube):
    """Devuelve los suscriptores y la lista de reproduccion con todos los videos."""
    respuesta = youtube.channels().list(part="statistics,contentDetails", mine=True).execute()
    if not respuesta.get("items"):
        raise RuntimeError("esa cuenta no tiene canal. Borra token.json y entra con la correcta")
    canal = respuesta["items"][0]
    return (int(canal["statistics"].get("subscriberCount", 0)),
            canal["contentDetails"]["relatedPlaylists"]["uploads"])


def leer_lista_videos(youtube, lista):
    videos, pagina = [], None
    while True:
        respuesta = youtube.playlistItems().list(
            part="contentDetails", playlistId=lista, maxResults=50, pageToken=pagina).execute()
        videos += [v["contentDetails"]["videoId"] for v in respuesta.get("items", [])]
        pagina = respuesta.get("nextPageToken")
        if not pagina:
            return list(dict.fromkeys(videos))


def leer_visitas(youtube, videos):
    """Visitas de cada video. Se actualizan antes que el total del canal."""
    visitas = {}
    for i in range(0, len(videos), 50):
        respuesta = youtube.videos().list(
            part="statistics", id=",".join(videos[i:i + 50]), maxResults=50).execute()
        for v in respuesta.get("items", []):
            visitas[v["id"]] = int(v["statistics"].get("viewCount", 0))
    return visitas


def segundos_entre_consultas(cuantos_videos):
    """Google permite 10.000 puntos al dia: con muchos videos hay que espaciar."""
    puntos = 1 + -(-cuantos_videos // 50)
    return max(CADA_CUANTO_YOUTUBE, puntos * 86400 // 8000)


def leer_7_dias(analytics):
    """Devuelve (ultimo dia publicado, visitas, horas) de los ultimos 7 dias publicados."""
    hoy = date.today()
    respuesta = analytics.reports().query(
        ids="channel==MINE",
        startDate=(hoy - timedelta(days=14)).isoformat(),
        endDate=hoy.isoformat(),
        metrics="views,estimatedMinutesWatched",
        dimensions="day",
        sort="day",
    ).execute()
    filas = [f for f in respuesta.get("rows") or [] if f[1] > 0]
    if not filas:
        return hoy, 0, 0
    ultimo = date.fromisoformat(filas[-1][0])
    semana = [f for f in filas if date.fromisoformat(f[0]) > ultimo - timedelta(days=7)]
    return ultimo, sum(f[1] for f in semana), sum(f[2] for f in semana) / 60


def leer_12_meses(analytics, ultimo_dia):
    """Devuelve (visitas, horas) de los 365 dias que acaban en el ultimo dia publicado."""
    respuesta = analytics.reports().query(
        ids="channel==MINE",
        startDate=(ultimo_dia - timedelta(days=364)).isoformat(),
        endDate=ultimo_dia.isoformat(),
        metrics="views,estimatedMinutesWatched",
    ).execute()
    filas = respuesta.get("rows") or [[0, 0]]
    visitas, minutos = filas[0]
    return int(visitas), minutos / 60


def leer_estado():
    try:
        estado = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if "historia" not in estado:  # formato antiguo
        return {}
    historia = estado["historia"]
    # Una version anterior guardaba aqui el ajuste de 24 horas: no eran visitas contadas
    if len(historia) > 1 and abs(historia[1][0] - historia[0][0] - 86400) < 1:
        historia.pop(0)
    return estado


def contar_visitas(por_video, ahora=None):
    """Apunta las visitas nuevas y devuelve, para cada periodo, (visitas, segundos que faltan).

    Cada 5 minutos guarda cuantas visitas nuevas lleva vistas. Las de un periodo son
    las que lleva ahora menos las que llevaba al empezar ese periodo.
    """
    ahora = time.time() if ahora is None else ahora
    estado = leer_estado() or {"ultimo": por_video, "acumulado": 0, "historia": [[ahora, 0]]}

    # Un video que no estaba antes es nuevo: cuentan todas sus visitas
    ultimo = estado["ultimo"]
    estado["acumulado"] += sum(max(0, n - ultimo.get(v, 0)) for v, n in por_video.items())
    # Se guarda el maximo por si YouTube baja un poco una cifra y luego la recupera
    estado["ultimo"] = {v: max(n, ultimo.get(v, 0)) for v, n in por_video.items()}
    acumulado, historia = estado["acumulado"], estado["historia"]

    mas_largo = max(segundos for _, segundos in PERIODOS)
    while len(historia) > 1 and historia[1][0] <= ahora - mas_largo:
        historia.pop(0)
    puntos = historia + [[ahora, acumulado]]
    resultado = {nombre: visitas_desde(puntos, ahora, s) for nombre, s in PERIODOS}

    # Mientras no haya 48 horas contadas, vale el numero copiado de YouTube Studio
    ajuste = estado.get("ajuste")
    if ajuste:
        momento, numero, acumulado_entonces = ajuste
        parte = 1 - (ahora - momento) / mas_largo
        if parte <= 0:
            del estado["ajuste"]
        elif resultado["48 h"][1] > 0:
            resultado["48 h"] = (round(numero * parte + acumulado - acumulado_entonces), 0)

    if ahora - historia[-1][0] >= 300:
        historia.append([ahora, acumulado])
    ESTADO.write_text(json.dumps(estado), encoding="utf-8")
    return resultado


def visitas_desde(puntos, ahora, segundos):
    """Devuelve (visitas del periodo, 0).

    Si aun no hay bastante tiempo apuntado: (visitas contadas hasta ahora, segundos que faltan).
    """
    inicio = ahora - segundos
    if puntos[0][0] > inicio:
        return puntos[-1][1] - puntos[0][1], puntos[0][0] - inicio
    for (t0, n0), (t1, n1) in zip(puntos, puntos[1:]):
        if t0 <= inicio < t1:
            # Si justo entonces el PC llevaba rato apagado no se sabe que visitas son de antes
            if t1 - t0 > max(900, segundos / 10):
                return puntos[-1][1] - n1, t1 - inicio
            entonces = n0 + (n1 - n0) * (inicio - t0) / (t1 - t0)
            return round(puntos[-1][1] - entonces), 0
    return 0, segundos


def ajustar_48h():
    """Copia las visitas de 48 horas de YouTube Studio para no esperar dos dias."""
    parar_anterior()
    estado = leer_estado()
    if not estado:
        sys.exit("Abre antes el contador un par de minutos y repite el ajuste.")
    while True:
        texto = input("Visitas de las ultimas 48 horas segun YouTube Studio: ")
        numero = texto.replace(".", "").replace(",", "").replace(" ", "")
        if numero.isascii() and numero.isdigit():
            break
        print("Escribe solo el numero, por ejemplo 480")
    estado["ajuste"] = [time.time(), int(numero), estado["acumulado"]]
    ESTADO.write_text(json.dumps(estado), encoding="utf-8")
    print("Ajustado. A partir de ahora sigue contando solo.")


# ---------- Textos de la pantalla ----------

def miles(numero):
    return f"{numero:,}".replace(",", ".")


def horas(valor):
    if valor >= 1000:
        return miles(round(valor)) + " h"
    return f"{valor:.1f}".replace(".", ",") + " h"


def lo_que_falta(segundos):
    if segundos > 3600:
        return f"faltan {math.ceil(segundos / 3600)} h"
    return f"faltan {math.ceil(segundos / 60)} min"


def crear_paginas(subs, recientes, info_7_dias, info_12_meses):
    """Todo son datos reales: ni medias ni estimaciones."""
    paginas = [("Suscriptores", miles(subs))]
    for nombre, (visitas, falta) in recientes.items():
        if falta > 0 and nombre == "60 min":
            # Mientras llega a 60, ensena las visitas de los minutos que lleva
            minutos = max(1, 60 - math.ceil(falta / 60))
            paginas.append((f"Visitas {minutos} min", miles(visitas)))
        elif falta > 0:
            paginas.append((f"Visitas {nombre}", lo_que_falta(falta)))
        else:
            paginas.append((f"Visitas {nombre}", miles(visitas)))
    for nombre, info in (("7 dias", info_7_dias), ("12 meses", info_12_meses)):
        if info:
            paginas.append((f"Visitas {nombre}", miles(info[0])))
            paginas.append((f"Horas {nombre}", horas(info[1])))
    return paginas


# ---------- Programa principal ----------

def main():
    demo = "--demo" in sys.argv
    if "--parar" in sys.argv:
        print("Contador parado" if parar_anterior() else "No habia ningun contador en marcha")
        return
    if "--ajustar" in sys.argv:
        ajustar_48h()
        return
    if "--fondo" in sys.argv:
        sys.stdout = sys.stderr = Registro()

    parar_anterior()
    if "--oculto" in sys.argv:
        if not demo:
            iniciar_sesion()  # si hay que dar permiso, se pide ahora que hay ventana
        lanzar_oculto(demo)
        print("El contador sigue en marcha, oculto.")
        print("Para pararlo, abre Parar_contador.bat")
        time.sleep(4)
        return

    atender_parada()
    youtube = analytics = None
    if not demo:
        youtube, analytics = iniciar_sesion()

    conexion = None
    paginas = []
    videos = []
    info_7_dias = info_12_meses = None
    proxima_youtube = proxima_horas = proxima_lista = 0.0

    if demo:
        paginas = crear_paginas(1234, {"60 min": (12, 0), "24 h": (567, 0), "48 h": (1180, 0)},
                                (4321, 210.5), (123456, 6789.0))

    while True:
        ahora = time.monotonic()

        if not demo and ahora >= proxima_horas:
            try:
                ultimo_dia, *info_7_dias = leer_7_dias(analytics)
                info_12_meses = leer_12_meses(analytics, ultimo_dia)
                proxima_horas = ahora + CADA_CUANTO_HORAS
            except Exception as error:
                print("Error al leer las horas:", error)
                proxima_horas = ahora + 300

        if not demo and ahora >= proxima_youtube:
            proxima_youtube = ahora + segundos_entre_consultas(len(videos))
            try:
                subs, lista = leer_canal(youtube)
                if ahora >= proxima_lista:
                    videos = leer_lista_videos(youtube, lista)
                    proxima_lista = ahora + CADA_CUANTO_LISTA
                recientes = contar_visitas(leer_visitas(youtube, videos))
                paginas = crear_paginas(subs, recientes, info_7_dias, info_12_meses)
                print(datetime.now().strftime("%H:%M"), paginas)
            except Exception as error:
                print("Error al leer YouTube:", error)
                if permiso_caducado(error):
                    paginas = [("Permiso caducado", "Abre el contador")]

        if conexion is None:
            conexion = conectar_arduino()
            if conexion is None:
                print("No encuentro el Arduino. Reintento en 10 segundos...")

        if conexion is not None and paginas:
            try:
                enviar(conexion, paginas)
            except (serial.SerialException, OSError):
                print("Arduino desconectado")
                conexion.close()
                conexion = None

        time.sleep(10)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCerrado")
