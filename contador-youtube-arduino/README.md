# Contador de YouTube con Arduino y LCD 16x2

Pantalla de pared que muestra los datos reales de tu canal de YouTube. Un programa en el PC los consulta y los envía por USB a un Arduino Nano, que los va rotando cada 4 segundos. La caja se corta con láser en contrachapado.

![Despiece de la caja](imagenes/despiece.png)

**Muestra:** suscriptores, visitas de 60 min, 24 h y 48 h, y visitas y horas de reproducción de 7 días y 12 meses.

El **[manual completo en PDF](Manual_Contador_YouTube.pdf)** incluye planos con medidas, instalación detallada y solución de problemas.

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

### Tornillería

| Tornillo o tuerca | Cantidad |
|---|---|
| Tornillo M3 × 12, cabeza redondeada | 10 |
| Tuerca M3 | 16 |
| Tornillo de pared con taco (cabeza de menos de 8 mm, cuello de menos de 4,1 mm) | 3 |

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
3. Elige la placa **Arduino Nano** y súbelo. Si falla, prueba con el procesador **ATmega328P (Old Bootloader)**.

### PC

1. Instala [Python 3](https://www.python.org/downloads/).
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
