// ===== CONFIGURAÇÃO =====

// Pinos
const int EN = 21;
const int PWM = 23;

// Entradas analógicas
const int CNT_PIN  = 34;
const int DGT_PIN  = 35;
const int VRC_PIN  = 32;
const int VRCD_PIN = 33;

// LED
const int LED_PIN = 2;
bool LEDstate = false;

// Amostragem
const unsigned long Ts_us = 400; // 2.5 kHz

// Bloco
#define N_SAMPLES 2048
#define SETTLING_TIME 200 // ms (ajustado)

// ===== FILTRO IIR =====

float b[5] = {0.43284664, 1.73138658, 2.59707987, 1.73138658, 0.43284664};
float a[5] = {1.0, 2.36951301, 2.31398841, 1.05466541, 0.18737949};

// Buffers filtro
float x_dgt[5] = {0}, y_dgt[5] = {0};
float x_vrcd[5] = {0}, y_vrcd[5] = {0};

// ===== FUNÇÕES =====

float IIR_filter(float input, float *x, float *y)
{
  for (int i = 4; i > 0; i--)
  {
    x[i] = x[i - 1];
    y[i] = y[i - 1];
  }

  x[0] = input;

  float output = 0;

  for (int i = 0; i < 5; i++)
    output += b[i] * x[i];

  for (int i = 1; i < 5; i++)
    output -= a[i] * y[i];

  y[0] = output;

  return output;
}

void invertLED()
{
  LEDstate = !LEDstate;
  digitalWrite(LED_PIN, LEDstate ? LOW : HIGH);
}

// ===== SETUP =====

void setup()
{
  pinMode(EN, INPUT);
  pinMode(PWM, OUTPUT);
  pinMode(LED_PIN, OUTPUT);

  pinMode(CNT_PIN, INPUT);
  pinMode(DGT_PIN, INPUT);
  pinMode(VRC_PIN, INPUT);
  pinMode(VRCD_PIN, INPUT);

  Serial.begin(921600);
}

// ===== LOOP =====

void loop()
{
  static int pwm_value = 0;

  if (!digitalRead(EN))
  {
    analogWrite(PWM, 0);
    pwm_value = 0;
    return;
  }

  // ===== ATUALIZA PWM =====
  analogWrite(PWM, pwm_value);
  invertLED();

  // ===== TEMPO DE ESTABILIZAÇÃO =====
  unsigned long t0 = millis();
  while (millis() - t0 < SETTLING_TIME)
  {
    if (!digitalRead(EN)) return;
  }

  // ===== AQUISIÇÃO =====
  unsigned long lastSampleTime = micros();

  for (int i = 0; i < N_SAMPLES; i++)
  {
    while (micros() - lastSampleTime < Ts_us);
    lastSampleTime += Ts_us;

    int CNT  = analogRead(CNT_PIN);
    int DGT  = analogRead(DGT_PIN);
    int VRC  = analogRead(VRC_PIN);
    int VRCD = analogRead(VRCD_PIN);

    float DGT_f  = IIR_filter(DGT, x_dgt, y_dgt);
    float VRCD_f = IIR_filter(VRCD, x_vrcd, y_vrcd);

    Serial.print(pwm_value); Serial.print(",");
    Serial.print(CNT);       Serial.print(",");
    Serial.print(DGT_f);     Serial.print(",");
    Serial.print(VRC);       Serial.print(",");
    Serial.println(VRCD_f);
  }

  // ===== PRÓXIMO PWM =====
  pwm_value += 5;
  if (pwm_value > 255)
    pwm_value = 0;
}
