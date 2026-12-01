#include <WiFi.h>

// ===== CONFIGURAÇÃO =====

// Wi-Fi
const char*    WIFI_SSID = "brisa-21496076";
const char*    WIFI_PASS = "rx7600xt";
const uint16_t TCP_PORT  = 5000;

WiFiServer server(TCP_PORT);
WiFiClient client;

// Pinos: controle da ponte
const int EN = 21;
const int PWM_L  = 23;
const int PWM_R  = 22;

// Entradas analógicas (todas ADC1, compatíveis com Wi-Fi)
// IS_L1, IS_L2, IS_R1, IS_R2, VL, VR
const int ADC_PINS[6] = {36, 39, 34, 35, 32, 33};
const int CH = 6;

// LED
const int LED_PIN = 2;
bool LEDstate = false;

// Amostragem
const unsigned long Ts_us = 200;   // 5 kHz

// Bloco
#define N_SAMPLES     2048
#define SETTLING_TIME 200          // ms

// ===== FILTRO IIR =====
// Butterworth passa-baixas, projetado para 5 kHz (ganho DC = 1)

const float b[5] = {0.04658291,  0.18633163, 0.27949744,  0.18633163, 0.04658291};
const float a[5] = {1.0,        -0.78209520, 0.67997853, -0.18267570, 0.03011888};

float x_buf[CH][5] = {};
float y_buf[CH][5] = {};

// Buffer de aquisição: 2048 × 6 × 2 bytes = 24 KB
uint16_t sampleBuffer[N_SAMPLES][CH];

// Amostras com atraso no timing (diagnóstico)
unsigned long overruns = 0;

float IIR_filter(float input, float *x, float *y)
{
  for (int i = 4; i > 0; i--)
  {
    x[i] = x[i - 1];
    y[i] = y[i - 1];
  }

  x[0] = input;

  float output = 0.0f;
  for (int i = 0; i < 5; i++) output += b[i] * x[i];
  for (int i = 1; i < 5; i++) output -= a[i] * y[i];

  y[0] = output;
  return output;
}

// ===== UTILITÁRIOS =====

void invertLED()
{
  LEDstate = !LEDstate;
  digitalWrite(LED_PIN, LEDstate ? LOW : HIGH);
}

// Saturação 0–4095 antes de converter para uint16_t
uint16_t toU16(float v)
{
  if (v < 0.0f)    return 0;
  if (v > 4095.0f) return 4095;
  return (uint16_t) v;
}

void armControl(int left, int right)
{
  // Segurança: nunca acionar os dois braços simultaneamente
  if (left > 0 && right > 0)
  {
    analogWrite(PWM_L, 0);
    analogWrite(PWM_R, 0);
  }
  else
  {
    analogWrite(PWM_L, left);
    analogWrite(PWM_R, right);
  }
}

// Inicializa o estado do filtro com a leitura atual de cada canal.
// Como o ganho DC é 1, o filtro começa em regime permanente,
// sem transitório no início do bloco.
void primeFilters()
{
  for (int ch = 0; ch < CH; ch++)
  {
    float v = (float) analogRead(ADC_PINS[ch]);
    for (int i = 0; i < 5; i++)
      x_buf[ch][i] = y_buf[ch][i] = v;
  }
}

// ===== AQUISIÇÃO POR BLOCO =====

bool acquireBlock(int left, int right)
{
  armControl(left, right);
  invertLED();

  // Estabilização
  unsigned long t0 = millis();
  while (millis() - t0 < SETTLING_TIME)
    if (!digitalRead(EN)) return false;

  primeFilters();

  // ── FASE 1: aquisição pura, sem rede ────────────────────
  unsigned long lastSample = micros();

  for (int i = 0; i < N_SAMPLES; i++)
  {
    while (micros() - lastSample < Ts_us);
    lastSample += Ts_us;

    if (micros() - lastSample >= Ts_us) overruns++;  // ficou atrasado

    if (!digitalRead(EN)) return false;

    for (int ch = 0; ch < CH; ch++)
      sampleBuffer[i][ch] = toU16(IIR_filter(analogRead(ADC_PINS[ch]),
                                             x_buf[ch], y_buf[ch]));
  }

  // ── FASE 2: transmissão via Wi-Fi ───────────────────────
  char buf[1400];
  size_t len = 0;

  for (int i = 0; i < N_SAMPLES; i++)
  {
    len += snprintf(buf + len, sizeof(buf) - len,
                    "%d,%d,%u,%u,%u,%u,%u,%u\n",
                    left, right,
                    sampleBuffer[i][0], sampleBuffer[i][1], sampleBuffer[i][2],
                    sampleBuffer[i][3], sampleBuffer[i][4], sampleBuffer[i][5]);

    if (len > sizeof(buf) - 64)
    {
      if (client.write((uint8_t*)buf, len) != len) return false;
      len = 0;
    }
  }

  if (len > 0 && client.write((uint8_t*)buf, len) != len) return false;

  return true;
}

// ===== VARREDURA =====

bool sweepArm(bool isLeft, bool ascending)
{
  int pwm   = ascending ? 0   : 250;
  int limit = ascending ? 255 : 0;
  int step  = ascending ? 5   : -5;

  while (ascending ? pwm <= limit : pwm >= limit)
  {
    int left  = isLeft ? pwm : 0;
    int right = isLeft ? 0   : pwm;

    if (!acquireBlock(left, right)) return false;

    pwm += step;
  }

  return true;
}

// ===== SETUP =====

void setup()
{
  // Saídas da ponte em nível seguro logo no início
  pinMode(PWM_L, OUTPUT);
  pinMode(PWM_R, OUTPUT);
  digitalWrite(PWM_L, LOW);
  digitalWrite(PWM_R, LOW);

  pinMode(EN, INPUT);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  for (int i = 0; i < CH; i++)
    pinMode(ADC_PINS[i], INPUT);

  Serial.begin(115200);          // apenas para exibir o IP

  // Wi-Fi
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);          // melhor vazão e latência
  // IP fixo (opcional): descomente e ajuste à sua rede
 // WiFi.config(IPAddress(172,16,155,131));
  WiFi.begin(WIFI_SSID, WIFI_PASS);

  while (WiFi.status() != WL_CONNECTED)
  {
    delay(200);
    invertLED();                 // LED pisca enquanto conecta
  }

  server.begin();
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());
  digitalWrite(LED_PIN, LOW);
  LEDstate = false;
}

// ===== LOOP =====

void loop()
{
  // Ponte desabilitada
  if (!digitalRead(EN))
  {
    armControl(0, 0);
    digitalWrite(LED_PIN, LOW);
    return;
  }

  // Wi-Fi caiu: desliga a ponte e tenta reconectar
  if (WiFi.status() != WL_CONNECTED)
  {
    armControl(0, 0);
    WiFi.reconnect();
    delay(500);
    return;
  }

  // Só varre se houver um receptor conectado
  if (!client.connected())
  {
    armControl(0, 0);
    client = server.available();   // em core 3.x também existe server.accept()
    if (!client) return;
    client.setNoDelay(true);
  }

  // Varredura: esq↑ → esq↓ → dir↑ → dir↓
  if (!sweepArm(true,  true))  { armControl(0, 0); return; }
  if (!sweepArm(true,  false)) { armControl(0, 0); return; }
  if (!sweepArm(false, true))  { armControl(0, 0); return; }
  if (!sweepArm(false, false)) { armControl(0, 0); return; }

  // Fim da varredura completa
  armControl(0, 0);
  Serial.print("Varredura concluida. Overruns: ");
  Serial.println(overruns);
}
