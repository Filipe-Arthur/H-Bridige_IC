import os
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===== CONFIG =====
FILE = "C:/Users/filip/OneDrive - cear.ufpb.br/IC/2.0/H-Bridge - V4/Dados/CSV_FILES/data_13-11-2026_10-44-01.csv"
FS = 5000          # Hz, taxa de amostragem do firmware
N_SAMPLES = 2048   # amostras por bloco (igual ao firmware)
PWM_TARGET = 125   # PWM (0-255) usado nas FFTs
FFT_INCLUDE_DC = False  # True: bin 0 = valor médio; False: remove a média antes da FFT

# ADC
V_MAX = 3.3        # V, tensão máxima do ADC
L_MAX = 4095       # L, número de níveis (fundo de escala) do ADC de 12 bits

# Circuito
R1 = 4700          # Ohm, divisor de tensão: ganho (R1 + R2) / R2
R2 = 560           # Ohm, divisor de tensão
K_IS = 8500        # relação de corrente do pino IS (constante do driver)
R_IS = 510         # Ohm, resistor de leitura de corrente (pino IS)

V_OFFSET = 0.13439  # V, somado à tensão do ADC (V_ADC' = V_ADC + V_offset)

V_GAIN = (R1 + R2) / R2   # V_read = V_ADC' * (R1 + R2) / R2
I_GAIN = K_IS / R_IS      # I_read = V_ADC' * K_Is / R_Is

# Valores esperados, calculados a partir do PWM (escala linear: PWM = 255 -> valor máximo)
PWM_MAX = 255
V_READ_MAX = 12.0     # V, tensão máxima de leitura
# V_READ_MAX = 24.0   # V

I_READ_MAX = 1.0      # A, corrente máxima por braço
# Alternativa: pela potência máxima do motor (1,7 HP; 1 HP = 745,7 W)
# I_READ_MAX = 1.7 * 745.7 / V_READ_MAX   # A

N_CI_PER_ARM = 2      # CIs por braço (corrente esperada por CI = corrente do braço / N_CI_PER_ARM)

# Limite inferior de confiabilidade da conversão direta de V_ADC (antes do offset).
# O limite superior (2,7 V) já é o limite físico do sistema, então não é marcado.
V_ADC_LOW = 0.3    # V

# Limite correspondente nas grandezas medidas (mesmo offset e mesmos ganhos)
I_LOW = (V_ADC_LOW + V_OFFSET) * I_GAIN   # A, por CI
VM_LOW = V_ADC_LOW * V_GAIN               # V, |VM| (o offset se cancela em V2 - V1)

# Os gráficos são salvos em uma pasta própria, criada ao lado do CSV
PREFIX = os.path.splitext(os.path.basename(FILE))[0]
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(FILE)), f"{PREFIX}_plots")
os.makedirs(OUT_DIR, exist_ok=True)


# ===== FUNÇÕES =====
def calc_vadc(l_adc):
    # V_ADC = L_ADC * V_max / L ;  V_ADC' = V_ADC + V_offset
    return l_adc * V_MAX / L_MAX + V_OFFSET


def calc_v_read(l_adc):
    return calc_vadc(l_adc) * V_GAIN


def calc_i_read(l_adc):
    return calc_vadc(l_adc) * I_GAIN


def save_figure(fig, path, **kwargs):
    # Tenta salvar até 3 vezes (pastas sincronizadas pelo OneDrive podem travar o arquivo
    # por instantes). Se falhar, avisa e segue, sem interromper o resto do script.
    for tentativa in range(1, 4):
        try:
            fig.savefig(path, **kwargs)
            return True
        except OSError as e:
            print(f"[Aviso] Falha ao salvar {os.path.basename(path)} "
                  f"(tentativa {tentativa}/3): {e}")
            time.sleep(2)
    print(f"[Aviso] Não foi possível salvar {path}")
    return False


def save_plot(fig, name):
    base = os.path.join(OUT_DIR, name)
    save_figure(fig, base + ".png", dpi=300, bbox_inches="tight")
    save_figure(fig, base + ".eps", format="eps", bbox_inches="tight")
    plt.close(fig)  # só salva, não exibe


def plot_curve(col, label, unit, color=None, linestyle="-"):
    # Curva com os valores de máximo e mínimo na legenda
    x = dfb["Tempo (s)"]
    y = dfb[col]
    i_max, i_min = y.values.argmax(), y.values.argmin()
    plt.plot(x, y, color=color, linestyle=linestyle,
                     label=f"{label} | máx: {y.iloc[i_max]:.2f} {unit} "
                           f"| mín: {y.iloc[i_min]:.2f} {unit}")


def plot_time(columns, labels, title, ylabel, name, unit, limits=None, expected=None):
    fig = plt.figure(figsize=(16, 9))
    for col, lab in zip(columns, labels):
        plot_curve(col, lab, unit)
    # Curvas esperadas (calculadas a partir do PWM): tracejadas
    if expected is not None:
        for col, lab, color in expected:
            plot_curve(col, lab, unit, color=color, linestyle="--")
    # Janela de confiabilidade: linhas pontilhadas (valores, rótulo da legenda)
    if limits is not None:
        values, limit_label = limits
        for i, v in enumerate(values):
            plt.axhline(v, color="black", linestyle=":", linewidth=1.5,
                        label=limit_label if i == 0 else None)
    plt.xlabel("Tempo (s)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend(fontsize=9)
    plt.grid()
    save_plot(fig, name)


print(f"Ganho de tensão: {V_GAIN:.4f} | ganho de corrente: {I_GAIN:.3f} A/V")
print(f"Limite inferior V_ADC {V_ADC_LOW} V -> corrente por CI: {I_LOW:.2f} A | "
      f"|VM|: {VM_LOW:.2f} V")

print(f"Esperado: V_READ_MAX = {V_READ_MAX} V | I_READ_MAX = {I_READ_MAX:.2f} A")

# ===== LEITURA =====
df = pd.read_csv(FILE)

if len(df) % N_SAMPLES != 0:
    print(f"Aviso: {len(df)} linhas não é múltiplo de N_SAMPLES ({N_SAMPLES}). "
          "Pode ter havido perda de linhas ou bloco incompleto.")

# ===== CORTE DO FINAL DO ENSAIO =====
# Mantém os dados até o bloco em que o braço direito termina a descida (PWM_R = 0)
# e descarta tudo o que vier depois (início de uma nova varredura).
n_blocks = len(df) // N_SAMPLES
pwm_r_bloco = df["PWM_R"].values[::N_SAMPLES][:n_blocks]   # PWM_R de cada bloco
braco_dir_ativo = np.maximum.accumulate(pwm_r_bloco > 0)   # já passou por PWM_R > 0
fim = np.flatnonzero(braco_dir_ativo & (pwm_r_bloco == 0))

if len(fim) > 0:
    n_keep = (fim[0] + 1) * N_SAMPLES
    print(f"Corte: {len(df) - n_keep} linhas removidas após o fim da varredura "
          f"(mantidas {n_keep}).")
    df = df.iloc[:n_keep].reset_index(drop=True)
else:
    print("Aviso: fim da varredura do braço direito não encontrado; nenhum corte feito.")

# Índice do bloco e tempo de aquisição contínuo (sem estabilização/transmissão)
df["Bloco"] = np.arange(len(df)) // N_SAMPLES
df["Tempo (s)"] = np.arange(len(df)) / FS

# ===== CONVERSÃO ADC -> CORRENTE (A) =====
for ch in ["IS1", "IS2", "IS3", "IS4"]:
    df[ch] = calc_i_read(df[ch])

# Corrente total por braço
df["ISL"] = df["IS1"] + df["IS2"]
df["ISR"] = df["IS3"] + df["IS4"]

# ===== CONVERSÃO ADC -> TENSÃO (V) =====
df["V1"] = calc_v_read(df["V1"])
df["V2"] = calc_v_read(df["V2"])

# Tensão no motor
df["VM"] = df["V2"] - df["V1"]

# ===== MÉDIA POR BLOCO =====
# Um ponto por bloco de N_SAMPLES amostras (blocos incompletos são descartados)
cols_media = ["Tempo (s)", "PWM_L", "PWM_R", "IS1", "IS2", "IS3", "IS4", "ISL", "ISR", "VM"]
grupos = df.groupby("Bloco")
dfb = grupos[cols_media].mean()
dfb = dfb[grupos.size() == N_SAMPLES]

# Curvas esperadas a partir do PWM de cada bloco
# VM = V2 - V1: braço esquerdo ativo -> negativo, braço direito ativo -> positivo
dfb["VM_esp"] = (dfb["PWM_R"] - dfb["PWM_L"]) / PWM_MAX * V_READ_MAX
dfb["ISL_esp"] = dfb["PWM_L"] / PWM_MAX * I_READ_MAX
dfb["ISR_esp"] = dfb["PWM_R"] / PWM_MAX * I_READ_MAX
dfb["IS_L_CI_esp"] = dfb["ISL_esp"] / N_CI_PER_ARM
dfb["IS_R_CI_esp"] = dfb["ISR_esp"] / N_CI_PER_ARM

# ===== GRÁFICOS NO TEMPO =====
plot_time(["IS1", "IS2", "IS3", "IS4"],
          ["Corrente Esquerda 1 (A)", "Corrente Esquerda 2 (A)",
           "Corrente Direita 1 (A)", "Corrente Direita 2 (A)"],
          "Leitura de corrente por CI", "Corrente (A)", "current_ci", "A",
          expected=[("IS_L_CI_esp", "Esperada esquerda (por CI)", "black"),
                    ("IS_R_CI_esp", "Esperada direita (por CI)", "gray")],
          limits=([I_LOW],
                  f"Limite inferior de confiabilidade ({I_LOW:.2f} A)"))

plot_time(["ISL", "ISR"],
          ["Corrente Total Esquerda (A)", "Corrente Total Direita (A)"],
          "Leitura de corrente por braço", "Corrente (A)", "current_arm", "A",
          expected=[("ISL_esp", "Esperada esquerda", "black"),
                    ("ISR_esp", "Esperada direita", "gray")],
          limits=([2 * I_LOW],
                  f"Limite inferior de confiabilidade ({2 * I_LOW:.2f} A)"))

plot_time(["VM"], ["Tensão do Motor (V)"],
          "Tensão do motor", "Tensão (V)", "voltage", "V",
          expected=[("VM_esp", "Esperada", "black")],
          limits=([VM_LOW, -VM_LOW],
                  f"Limite inferior de confiabilidade (±{VM_LOW:.2f} V)"))


# ===== FFT =====
FREQS = np.fft.rfftfreq(N_SAMPLES, 1 / FS)


def block_spectrum(signal):
    sig = signal if FFT_INCLUDE_DC else signal - np.mean(signal)
    w = np.hanning(len(sig))
    X = np.fft.rfft(sig * w)
    # Normalização pelo ganho coerente da janela: amplitude de pico em V ou A
    mag = 2.0 * np.abs(X) / np.sum(w)
    if FFT_INCLUDE_DC:
        mag[0] /= 2.0  # o bin DC não é dobrado: fica igual ao valor médio medido
    return mag


def mean_spectrum(side, col):
    # Blocos em que só o braço 'side' está ativo, com PWM = PWM_TARGET
    if side == "L":
        mask = (df["PWM_L"] == PWM_TARGET) & (df["PWM_R"] == 0)
    else:
        mask = (df["PWM_R"] == PWM_TARGET) & (df["PWM_L"] == 0)

    specs = [block_spectrum(g[col].values)
             for _, g in df[mask].groupby("Bloco") if len(g) == N_SAMPLES]

    if not specs:
        return None, 0
    return np.mean(specs, axis=0), len(specs)


def plot_fft(curves, title, ylabel, name):
    fig = plt.figure(figsize=(10, 6))
    for label, side, col in curves:
        spec, n = mean_spectrum(side, col)
        if spec is None:
            print(f"[FFT] Nenhum bloco completo com PWM = {PWM_TARGET} "
                  f"para '{label}'.")
            continue
        plt.plot(FREQS, spec, label=f"{label} ({n} bloco{'s' if n > 1 else ''})")
    plt.title(f"{title} (PWM = {PWM_TARGET}, {PWM_TARGET * 100 / 255:.0f} %)")
    plt.xlabel("Frequência (Hz)")
    plt.ylabel(ylabel)
    plt.xlim(0, FS / 2)
    plt.grid()
    plt.legend()
    save_plot(fig, name)


plot_fft([("Braço esquerdo ativo", "L", "VM"),
          ("Braço direito ativo", "R", "VM")],
         "FFT da tensão do motor", "Amplitude (V)",
         f"fft_tensao_motor_pwm_{PWM_TARGET}")

plot_fft([("Corrente esquerda (ISL)", "L", "ISL"),
          ("Corrente direita (ISR)", "R", "ISR")],
         "FFT da corrente por braço", "Amplitude (A)",
         f"fft_corrente_bracos_pwm_{PWM_TARGET}")

print(f"Gráficos salvos em: {OUT_DIR}")