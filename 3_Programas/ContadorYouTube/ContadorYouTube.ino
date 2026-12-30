/*
  Contador de YouTube para pantalla LCD 16x2
  Recibe los datos del PC por USB (programa contador_youtube.py)
  y los va mostrando en rotacion.

  CONEXION CON MODULO I2C (4 cables), en Arduino Uno/Nano:
    GND -> GND | VCC -> 5V | SDA -> A4 | SCL -> A5
    (en Mega: SDA -> 20, SCL -> 21 | en Leonardo/Micro: SDA -> 2, SCL -> 3)
    Libreria necesaria: "LiquidCrystal I2C" de Frank de Brabander

  CONEXION SIN MODULO I2C (16 pines): pon USAR_I2C a 0
    RS -> 12 | E -> 11 | D4 -> 5 | D5 -> 4 | D6 -> 3 | D7 -> 2
    VSS y RW -> GND | VDD -> 5V
    VO -> pin central de un potenciometro de 10k (extremos a 5V y GND)
    A -> 5V con resistencia de 220 ohm | K -> GND
*/

#define USAR_I2C 1   // 1 = pantalla con modulo I2C, 0 = pantalla de 16 pines

#if USAR_I2C
  #include <Wire.h>
  #include <LiquidCrystal_I2C.h>
  LiquidCrystal_I2C *lcd;
#else
  #include <LiquidCrystal.h>
  LiquidCrystal pantalla(12, 11, 5, 4, 3, 2);
  LiquidCrystal *lcd = &pantalla;
#endif

const unsigned long TIEMPO_PAGINA = 4000;     // ms que se ve cada dato
const unsigned long SIN_DATOS     = 60000;    // ms sin PC antes de avisar
const byte MAX_PAGINAS = 8;

char paginas[MAX_PAGINAS][2][17];
byte numPaginas = 0;
byte paginaActual = 0;
unsigned long ultimoCambio = 0;
unsigned long ultimoDato = 0;
bool avisoMostrado = false;

char entrada[48];
byte largo = 0;

// Escribe una linea completando con espacios (evita parpadeos)
void escribirLinea(byte fila, const char *texto) {
  lcd->setCursor(0, fila);
  byte i = 0;
  while (i < 16 && texto[i] != '\0') {
    lcd->write((uint8_t)texto[i]);
    i++;
  }
  while (i < 16) {
    lcd->write((uint8_t)' ');
    i++;
  }
}

void mostrarPagina() {
  escribirLinea(0, paginas[paginaActual][0]);
  escribirLinea(1, paginas[paginaActual][1]);
}

#if USAR_I2C
// Busca sola la direccion de la pantalla (0x27, 0x3F...)
byte buscarPantalla() {
  for (byte dir = 0x20; dir <= 0x3F; dir++) {
    if (dir == 0x28) dir = 0x38;
    Wire.beginTransmission(dir);
    if (Wire.endTransmission() == 0) return dir;
  }
  return 0x27;
}
#endif

/* Mensajes que llegan del PC, terminados en salto de linea:
     ?                    -> responde YTLCD (para que el PC nos encuentre)
     T;6                  -> total de paginas
     0;linea1;linea2      -> contenido de la pagina 0                    */
void procesar() {
  if (entrada[0] == '?') {
    Serial.println(F("YTLCD"));
    return;
  }

  if (entrada[0] == 'T' && entrada[1] == ';') {
    int n = atoi(entrada + 2);
    if (n < 1 || n > MAX_PAGINAS) return;
    bool primera = (numPaginas == 0 || avisoMostrado);
    numPaginas = n;
    if (paginaActual >= numPaginas) paginaActual = 0;
    ultimoDato = millis();
    avisoMostrado = false;
    if (primera) {
      paginaActual = 0;
      ultimoCambio = millis();
    }
    mostrarPagina();
    return;
  }

  int p = entrada[0] - '0';
  if (p < 0 || p >= MAX_PAGINAS || entrada[1] != ';') return;
  char *linea1 = entrada + 2;
  char *separador = strchr(linea1, ';');
  if (separador == NULL) return;
  *separador = '\0';
  strncpy(paginas[p][0], linea1, 16);
  paginas[p][0][16] = '\0';
  strncpy(paginas[p][1], separador + 1, 16);
  paginas[p][1][16] = '\0';
}

void setup() {
  Serial.begin(9600);

#if USAR_I2C
  Wire.begin();
  lcd = new LiquidCrystal_I2C(buscarPantalla(), 16, 2);
  lcd->init();
  lcd->backlight();
#else
  lcd->begin(16, 2);
#endif

  escribirLinea(0, "Contador YouTube");
  escribirLinea(1, "Esperando al PC");
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n') {
      entrada[largo] = '\0';
      if (largo > 0) procesar();
      largo = 0;
    } else if (c != '\r' && largo < sizeof(entrada) - 1) {
      entrada[largo++] = c;
    }
  }

  if (numPaginas == 0) return;

  if (millis() - ultimoDato > SIN_DATOS) {
    if (!avisoMostrado) {
      escribirLinea(0, "Sin datos del PC");
      escribirLinea(1, "Abre el programa");
      avisoMostrado = true;
    }
    return;
  }

  if (millis() - ultimoCambio >= TIEMPO_PAGINA) {
    ultimoCambio = millis();
    paginaActual = (paginaActual + 1) % numPaginas;
    mostrarPagina();
  }
}
