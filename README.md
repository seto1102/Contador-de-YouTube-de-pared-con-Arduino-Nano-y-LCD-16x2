# Contador de YouTube con Arduino y LCD 16x2

Pantalla de pared que muestra los datos reales de tu canal de YouTube. Un programa en el PC los consulta y los envía por USB a un Arduino Nano, que los va rotando cada 4 segundos. La caja se corta con láser en contrachapado. El proyecto está construido y funcionando.

![Contador montado](imagenes/contador.jpg)

**Muestra:** suscriptores, visitas de 60 min, 24 h y 48 h, y visitas y horas de reproducción de 7 días y 12 meses.

El **[manual completo en PDF](Manual_Contador_YouTube.pdf)** incluye planos con medidas, instalación detallada y solución de problemas.

## Qué necesitas

- Un PC con Windows 10 u 11, encendido mientras uses el contador
- **Python 3** instalado en el PC: es gratis y el programa no funciona sin él ([descargar](https://www.python.org/downloads/))
- Un canal de YouTube y su cuenta de Google
- Los componentes de la lista y acceso a una cortadora láser (el contador también funciona sin la caja)

**Para descargarlo:** pulsa **Code > Download ZIP** en esta página y descomprímelo entero antes de abrir nada.

## Contenido

| Carpeta | Qué hay |
|---|---|
| `1_Corte_laser` | Planchas en SVG, DXF de cada pieza y prueba de encaje |
| `2_Modelo_3D` | La caja completa en STEP |
| `3_Programas/ContadorYouTube` | Programa del Arduino Nano |
| `3_Programas/PC` | Programa del ordenador para Windows |

## Componentes

### Electrónica

| Componente | Cantidad |
|---|---|
| Arduino Nano ATmega328P con mini USB | 1 |
| Base de bornes para Nano, con dos agujeros | 1 |
| Pantalla LCD 1602 con módulo I2C | 1 |
| Cable Dupont de 20 cm | 4 |
| Cable USB a mini USB, de datos | 1 |

### Piezas de madera (contrachapado de 4,9 mm)

| Pieza | Cantidad | Medidas (mm) |
|---|---|---|
| Frontal | 1 | 128 × 115 |
| Trasera | 1 | 128 × 134 |
| Lateral | 2 | 40 × 111 |
| Suelo | 1 | 119,8 × 37,2 |
| Tapa | 1 | 119,8 × 27,4 |

Caben en 2 planchas de 300 × 200 mm.

![Despiece de la caja](imagenes/despiece.png)

El dibujo muestra tuercas como separadores; el montaje real de la pantalla lleva separadores de latón.

### Tornillería

| Pieza | Cantidad | Dónde va |
|---|---|---|
| Tornillo M3 × 8, cabeza redonda | 4 | Pantalla, entran por delante del Frontal |
| Tornillo M3 × 12, cabeza avellanada | 2 | Base de bornes, entran por detrás |
| Tornillo M3 × 12, cabeza redonda | 4 | 2 Frontal, 2 Trasera |
| Separador de latón M3 macho-hembra, de unos 6 mm | 4 | Pantalla, entre la placa y el Frontal |
| Tuerca M3 hexagonal | 6 | 4 pantalla, 2 base de bornes |
| Tuerca M3 cuadrada | 4 | Ranuras en T de los Laterales |
| Tornillo de pared con taco | 3 | Cabeza de menos de 8 mm, cuello de menos de 4,1 mm |

Los largos son orientativos.

## 1. Corte láser

1. Mide tu base de bornes, tu pantalla, tu enchufe USB y tu madera, y compáralos con el apartado 1.2 del manual.
2. Corta primero `prueba_encaje.svg` y comprueba que la pestaña entra empujando con la mano.
3. Corta `plancha_1.svg` y `plancha_2.svg`. El azul son los cortes interiores y va primero; el rojo es el contorno y va después.

Los SVG ya compensan los 0,15 mm que quita el láser. Los DXF no: si los usas, activa la compensación en tu programa.

> **Seguridad:** usa extracción de humos y las protecciones de tu máquina. No la dejes sola mientras corta y ten a mano un extintor adecuado.

## 2. Cableado

![Cableado](imagenes/cableado.png)

## 3. Montaje

![Pasos 1 a 4](imagenes/montaje-1.png)
![Pasos 5 a 7](imagenes/montaje-2.png)
![Pasos 8 a 11](imagenes/montaje-3.png)
![Paso 12](imagenes/montaje-4.png)
![Pasos 13 a 15](imagenes/montaje-5.png)
![Pasos 16 a 18](imagenes/montaje-6.png)

## 4. Programas

### Arduino

1. En el IDE de Arduino, instala la librería **LiquidCrystal I2C** de Frank de Brabander.
2. Abre `3_Programas/ContadorYouTube/ContadorYouTube.ino`.
3. Elige la placa **Arduino Nano** y el procesador **ATmega328P (Old Bootloader)**, y súbelo. Si sale "not in sync", cambia el procesador a **ATmega328P**.

### PC

1. Instala [Python 3](https://www.python.org/downloads/). Es imprescindible. En el instalador, marca **Add python.exe to PATH**.
2. En `3_Programas/PC`, abre `Instalar.bat`.
3. Desde esa carpeta, prueba la pantalla con datos inventados: `py contador_youtube.py --demo`

| Archivo | Qué hace |
|---|---|
| `Contador.bat` | Abre el contador con la ventana a la vista |
| `Contador_oculto.bat` | Lo deja en marcha sin ventana |
| `Parar_contador.bat` | Para el que esté en marcha |
| `Ajustar_48h.bat` | Copia las visitas de 48 h de YouTube Studio para no esperar dos días |
| `Crear_accesos.bat` | Lo pone en el menú Inicio y, si quieres, en el arranque de Windows |

## 5. Conexión con YouTube

1. Crea un proyecto en [Google Cloud Console](https://console.cloud.google.com/).
2. Activa **YouTube Data API v3** y **YouTube Analytics API**.
3. Configura el permiso y añade tu cuenta como usuario de prueba.
4. Crea un **ID de cliente de OAuth** de tipo **Aplicación de escritorio**.
5. Descarga el JSON y guárdalo en `3_Programas/PC` como `client_secret.json`.
6. Abre `Contador.bat` y entra con la cuenta de tu canal.

En modo de prueba, el permiso de Google caduca a los 7 días. Para renovarlo, vuelve a abrir el contador. El capítulo 7 del manual lo explica paso a paso.

> **No publiques nunca `client_secret.json` ni `token.json`.** Dan acceso a los datos de tu canal.

## 6. Menú Inicio y arranque con Windows

Hazlo cuando ya funcione y la carpeta esté en su sitio definitivo.

1. En `3_Programas/PC`, haz doble clic en `Crear_accesos.bat`. Pone tres accesos en el menú Inicio: abrir, abrir oculto y parar.
2. Cuando pregunte si quieres que arranque solo al encender el PC, escribe una opción y pulsa Intro:
   - `1`: sí, oculto
   - `2`: sí, con la ventana minimizada
   - `3`: no (y lo quita si estaba puesto)
3. Abre el menú Inicio y escribe "Contador" para encontrarlo.

Para cambiar de opción, abre `Crear_accesos.bat` otra vez. Si mueves la carpeta, repítelo también.

**A mano:** pulsa **Windows + R**, escribe `shell:startup`, pulsa Intro y pon ahí un acceso directo a `Contador_oculto.bat`.

## Problemas frecuentes

| Qué pasa | Qué hacer |
|---|---|
| La pantalla tiene luz, pero no hay letras | Gira despacio el potenciómetro azul de detrás |
| No aparece ningún puerto COM | Prueba otro cable USB, porque algunos solo cargan. Si sigue igual, instala el driver CH340 |
| Al subir el programa sale "not in sync" | Cambia el procesador a **ATmega328P**, sin Old Bootloader |
| "No encuentro el Arduino" | Cierra el Monitor Serie del Arduino IDE y revisa el cable |
| "Sin datos del PC" en la pantalla | Abre `Contador.bat` |
| "Permiso caducado" en la pantalla | Abre el contador y vuelve a dar permiso en el navegador |
| Pone "faltan 19 h" u otra cifra | Es normal: aún no lleva ese tiempo contando. Para no esperar las 48 h, usa `Ajustar_48h.bat` |

Hay más en el capítulo 9 del manual.
