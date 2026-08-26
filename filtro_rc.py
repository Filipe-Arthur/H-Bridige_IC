import numpy as np
import matplotlib.pyplot as plt

# parâmetros do filtro RC
R = 15e3          # resistência (Ohms)
C = 10e-9       # capacitância (Farads)

# frequência de corte
fc = 1 / (2 * np.pi * R * C)
print(f"Frequência de corte: {fc:.2f} Hz")

# vetor de frequências (escala log é melhor)
f = np.logspace(1, 5, 1000)  # de 10 Hz a 100 kHz

# resposta em frequência (módulo)
H = 1 / np.sqrt(1 + (f / fc)**2)

# converter para dB
H_dB = 20 * np.log10(H)

# plot
plt.figure()
plt.semilogx(f, H_dB)
plt.title("Resposta em frequência - Filtro RC passa-baixa")
plt.xlabel("Frequência (Hz)")
plt.ylabel("Magnitude (dB)")
plt.grid(which='both', linestyle='--')

# linha da frequência de corte
plt.axvline(fc, linestyle='--', label=f"fc = {fc:.1f} Hz")
plt.legend()

# salvar
plt.savefig("filtro_rc.png", dpi=300)
plt.savefig("filtro_rc.eps", format='eps')

plt.show()
