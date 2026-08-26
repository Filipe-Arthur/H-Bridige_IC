import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

# parâmetros
fs = 2.5e3              # frequência de amostragem
fc = 0.4 * fs               # frequência de corte desejada (Hz)
order = 4

# normalização
wn = fc / (fs / 2)

# projeto do filtro
b, a = signal.butter(order, wn, btype='low')

# vetor de frequências (log)
f = np.logspace(1, np.log10(fs/2), 1000)

# converter para rad/amostra (freqz usa isso)
w = 2 * np.pi * f / fs

# resposta em frequência
w, h = signal.freqz(b, a, worN=w)

# magnitude em dB
H_dB = 20 * np.log10(abs(h))

# plot (mesmo estilo do RC)
plt.figure()
plt.semilogx(f, H_dB)
plt.title("Resposta em frequência - Filtro digital IIR")
plt.xlabel("Frequência (Hz)")
plt.ylabel("Magnitude (dB)")
plt.grid(which='both', linestyle='--')

# linha de corte
plt.axvline(fc, linestyle='--', label=f"fc = {fc:.1f} Hz")
plt.legend()

# salvar
plt.savefig("filtro_digital.png", dpi=300)
plt.savefig("filtro_digital.eps", format='eps')

plt.show()
