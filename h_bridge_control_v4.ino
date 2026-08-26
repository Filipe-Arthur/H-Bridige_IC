// ===== CONFIGURAÇÃO =====

// Pinos — Controle da Ponte
const int EN    = 21;
const int PWM_L = 23;
const int PWM_R = 22;

// Entradas analógicas
// IS_L1, IS_L2, IS_R1, IS_R2, VL, VR
const int ADC_PINS[6] = {36, 39, 34, 35, 32, 33};
const int CH = 6;

// LED
const int LED_PIN = 2;
bool LEDstate = false;

// Amostragem
const unsigned long Ts_us = 200; // 5 kHz

// Bloco
#define N_SAMPLES     2048
#define SETTLING_TIME 200  // ms

// ===== FILTRO IIR =====
// Butterworth passa-baixas, projetado para 5 kHz

const float b[5] = {0.04658291,  0.18633163, 0.27949744,  0.18633163, 0.04658291};
const float a[5] = {1.0,        -0.78209520, 0.67997853, -0.18267570, 0.03011888};

// Buffers de estado — um par (x, y) por canal
float x_buf[CH][5] = {};
float y_buf[CH][5] = {};

// Buffer de aquisição — uint16_t preserva os 12 bits do ADC e economiza RAM
// 2048 amostras × 6 canais × 2 bytes = 24 KB
uint16_t sampleBuffer[N_SAMPLES][CH];

// ===== FILTRO IIR =====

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

void armControl(int left, int right)
{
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

void resetFilters()
{
  for (int ch = 0; ch < CH; ch++)
    for (int i = 0; i < 5; i++)
      x_buf[ch][i] = y_buf[ch][i] = 0.0f;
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

  // ── FASE 1: aquisição pura, sem Serial ──────────────────
  unsigned long lastSample = micros();

  for (int i = 0; i < N_SAMPLES; i++)
  {
    while (micros() - lastSample < Ts_us);
    lastSample += Ts_us;

    if (!digitalRead(EN)) return false;

    for (int ch = 0; ch < CH; ch++)
      sampleBuffer[i][ch] = (uint16_t) IIR_filter(
                                analogRead(ADC_PINS[ch]),
                                x_buf[ch], y_buf[ch]
                              );
  }

  // ── FASE 2: transmissão sem restrição de tempo ──────────
  for (int i = 0; i < N_SAMPLES; i++)
  {
    Serial.print(left);  Serial.print(",");
    Serial.print(right); Serial.print(",");

    for (int ch = 0; ch < CH; ch++)
    {
      if (ch < CH - 1) { Serial.print(sampleBuffer[i][ch]); Serial.print(","); }
      else               Serial.println(sampleBuffer[i][ch]);
    }
  }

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
    resetFilters();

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
  pinMode(EN,      INPUT);
  pinMode(PWM_L,   OUTPUT);
  pinMode(PWM_R,   OUTPUT);
  pinMode(LED_PIN, OUTPUT);

  for (int i = 0; i < CH; i++)
    pinMode(ADC_PINS[i], INPUT);

  digitalWrite(LED_PIN, LOW);
  Serial.begin(921600);
}

// ===== LOOP =====

void loop()
{
  if (!digitalRead(EN))
  {
    armControl(0, 0);
    digitalWrite(LED_PIN, LOW);
    return;
  }

  // Varredura estruturada: esq↑ → esq↓ → dir↑ → dir↓
  if (!sweepArm(true,  true))  { armControl(0, 0); return; }
  if (!sweepArm(true,  false)) { armControl(0, 0); return; }
  if (!sweepArm(false, true))  { armControl(0, 0); return; }
  if (!sweepArm(false, false)) { armControl(0, 0); return; }
}