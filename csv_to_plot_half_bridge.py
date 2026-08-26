import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from scipy.fft import fft
import os
from datetime import datetime

# ===== CONFIG =====
FILE = "data_2026-03-24_16-26-54.csv"  # ajuste
FS = 2500  # Hz
PWM_TARGET = 125

# Pasta de saída
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
OUT_DIR = f"plots_{timestamp}"
os.makedirs(OUT_DIR, exist_ok=True)

# Divisor resistivo
R1 = 4700
R2 = 560
GAIN = (R1 + R2) / R2

# Offset
OFFSET = 0.13439
# OFFSET = 0

# ===== LEITURA =====
df = pd.read_csv(FILE)

# ===== CONVERSÃO ADC → TENSÃO =====
def adc_to_voltage(adc):
    v_adc = adc * 3.3 / 4095
    v_motor = v_adc * GAIN
    return v_motor + OFFSET

df["CNT_V"]  = adc_to_voltage(df["CNT"])
df["DGT_V"]  = adc_to_voltage(df["DGT_f"])
df["VRC_V"]  = adc_to_voltage(df["VRC"])
df["VRCD_V"] = adc_to_voltage(df["VRCD_f"])

# ===== FUNÇÃO SALVAR =====
def save_plot(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name + ".png"), dpi=300, bbox_inches='tight')
    fig.savefig(os.path.join(OUT_DIR, name + ".eps"), format='eps', bbox_inches='tight')

# ===== CURVA PWM x TENSÃO =====
grupos = df.groupby("PWM")

pwm_vals = []
cnt_mean = []
dgt_mean = []
vrc_mean = []
vrcd_mean = []

for pwm, grupo in grupos:
    pwm_vals.append(pwm)
    cnt_mean.append(np.mean(grupo["CNT_V"]))
    dgt_mean.append(np.mean(grupo["DGT_V"]))
    vrc_mean.append(np.mean(grupo["VRC_V"]))
    vrcd_mean.append(np.mean(grupo["VRCD_V"]))

# Ordenar
pwm_vals, cnt_mean, dgt_mean, vrc_mean, vrcd_mean = zip(
    *sorted(zip(pwm_vals, cnt_mean, dgt_mean, vrc_mean, vrcd_mean))
)

# Plot curva
fig1 = plt.figure(figsize=(10, 6))

plt.plot(pwm_vals, cnt_mean, label="Sem filtro (CNT)")
plt.plot(pwm_vals, dgt_mean, label="Digital (DGT)")
plt.plot(pwm_vals, vrc_mean, label="RC (VRC)")
plt.plot(pwm_vals, vrcd_mean, label="RC + Digital (VRCD)")

plt.title("PWM x Tensão do Motor")
plt.xlabel("PWM")
plt.ylabel("Tensão (V)")
plt.grid()
plt.legend()

save_plot(fig1, "pwm_vs_tensao")
plt.close(fig1)

# ===== FFT COMPARATIVA (PWM = 125) =====
grupo = df[df["PWM"] == PWM_TARGET]

if len(grupo) == 0:
    print(f"Nenhum dado encontrado para PWM = {PWM_TARGET}")
else:
    sinais = {
        "Sem filtro (CNT)": grupo["CNT_V"].values,
        "Digital (DGT)": grupo["DGT_V"].values,
        "RC (VRC)": grupo["VRC_V"].values,
        "RC + Digital (VRCD)": grupo["VRCD_V"].values
    }

fig2 = plt.figure(figsize=(10, 6))

for nome, sinal in sinais.items():
    sinal = sinal - np.mean(sinal)
    sinal = sinal * np.hanning(len(sinal))

    N = len(sinal)

    fft_vals = fft(sinal)
    freqs = np.fft.fftfreq(N, 1/FS)

    freqs = freqs[:N//2]

    # NORMALIZAÇÃO CORRETA
    fft_mag = (2.0 / N) * np.abs(fft_vals[:N//2])

    plt.plot(freqs, fft_mag, label=nome)

plt.title(f"FFT Comparativa (PWM = {PWM_TARGET})")
plt.xlabel("Frequência (Hz)")
plt.ylabel("Amplitude (V)")  # agora faz sentido físico
plt.xlim(0, FS/2)  # Nyquist = 1250 Hz
plt.grid()
plt.legend()

save_plot(fig2, f"fft_comparativa_pwm_{PWM_TARGET}")
plt.close(fig2)