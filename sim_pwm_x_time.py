import os

import numpy as np
import matplotlib.pyplot as plt

# ===== CONFIG (iguais ao firmware) =====
N_SAMPLES = 2048     # amostras por bloco
TS_US = 200          # us, período de amostragem (5 kHz)
T_SETTLE = 0.200     # s, tempo de estabilização
STEP = 5             # passo do PWM
NUM_SWEEPS = 1       # número de varreduras completas a simular

# Tempo de transmissão por bloco via Wi-Fi: valor ESTIMADO, ajuste com o tempo real
T_TX = 0.5           # s

T_ACQ = N_SAMPLES * TS_US * 1e-6          # 0,4096 s
T_BLOCK = T_SETTLE + T_ACQ + T_TX         # duração de cada passo de PWM

# ===== SEQUÊNCIA DE PWM (mesma lógica do firmware) =====
# Varredura: esquerdo ↑ (0→255), esquerdo ↓ (250→0), direito ↑, direito ↓
PHASES = [("Esquerdo ↑", True, True),
          ("Esquerdo ↓", True, False),
          ("Direito ↑",  False, True),
          ("Direito ↓",  False, False)]


def sweep_values(ascending):
    return list(range(0, 256, STEP)) if ascending else list(range(250, -1, -STEP))


pwm_l, pwm_r = [], []
phase_starts = []   # (índice do bloco, rótulo)

for _ in range(NUM_SWEEPS):
    for label, is_left, ascending in PHASES:
        phase_starts.append((len(pwm_l), label))
        for pwm in sweep_values(ascending):
            pwm_l.append(pwm if is_left else 0)
            pwm_r.append(0 if is_left else pwm)

n_blocks = len(pwm_l)
t_start = np.arange(n_blocks) * T_BLOCK
t_end = n_blocks * T_BLOCK

print(f"Blocos por varredura: {n_blocks // NUM_SWEEPS}")
print(f"Tempo por bloco: {T_BLOCK:.3f} s "
      f"(estabilização {T_SETTLE} + aquisição {T_ACQ:.4f} + transmissão {T_TX})")
print(f"Duração total: {t_end:.1f} s ({int(t_end // 60)} min {t_end % 60:.0f} s)")

# ===== GRÁFICO =====
# Degraus: cada PWM é mantido durante todo o bloco
x = np.append(t_start, t_end)
yl = np.append(pwm_l, pwm_l[-1])
yr = np.append(pwm_r, pwm_r[-1])

fig, ax = plt.subplots(figsize=(16, 9))
ax.step(x, yl, where="post", label="PWM esquerdo (PWM_L)")
ax.step(x, yr, where="post", label="PWM direito (PWM_R)")

# Marca o início de cada etapa da varredura
for idx, label in phase_starts:
    t = idx * T_BLOCK
    ax.axvline(t, color="gray", linestyle="--", linewidth=0.8)
    ax.text(t + 1, 262, label, fontsize=10, va="bottom")

ax.set_xlabel("Tempo (s)")
ax.set_ylabel("PWM (0-255)")
ax.set_ylim(-5, 275)
ax.set_xlim(0, t_end)
ax.set_title(f"Simulação do PWM por tempo (bloco = {T_BLOCK:.2f} s)")
ax.grid()
ax.legend(loc="upper right")

# Eixo secundário em porcentagem
ax.secondary_yaxis("right", functions=(lambda v: v * 100 / 255,
                                       lambda v: v * 255 / 100)).set_ylabel("PWM (%)")

out_dir = os.path.dirname(os.path.abspath(__file__))
fig.savefig(os.path.join(out_dir, "simulacao_pwm.png"), dpi=300, bbox_inches="tight")
fig.savefig(os.path.join(out_dir, "simulacao_pwm.eps"), format="eps", bbox_inches="tight")
plt.close(fig)
print(f"Gráfico salvo em: {out_dir}")