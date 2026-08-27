import pandas as pd
import matplotlib.pyplot as plt

# Ler o CSV, usando a primeira coluna como índice
df = pd.read_csv('voltage_data_09-12-2025_11-39-07.csv', index_col=0)

# Calcula a diferença percentual entre as curva ajustada e real

df['V_DIF_PORCENTO'] = (df['V_AJUSTE'] - df['V_MULTI'])/df['V_MULTI'] * 100

print(df['V_DIF_PORCENTO'])

dif = 1.5 # Margem percentual de deiferença aceitável

# Encontra o início e final da margem

idx_init = df.index[(df['V_DIF_PORCENTO'].abs() < dif)].min()
idx_end = df.index[(df.index > idx_init) & (df['V_DIF_PORCENTO'].abs() > dif)].min()
idx_end = df.index[df.index.get_loc(idx_end) - 1]

# Plota as colunas de interesse
df[['V_ADC1_MED', 'V_MULTI', 'V_AJUSTE']].plot(figsize=(16,9))

# Plota as linhas horizontais
plt.axhline(y=df.loc[idx_init, 'V_MULTI'], color='blue', linestyle='--')
plt.axhline(y=df.loc[idx_end, 'V_MULTI'], color='red', linestyle='--')

plt.title('Calibração e Ajuste do ADC')
plt.xlabel('Amostra')
plt.ylabel('Tensão (V)')
plt.legend(labels=['Tensão do ADC', 'Tensão do Multímetro', 'Tensão do ADC Ajustada', 
                f'Inicio da margem de {dif}%: {df.loc[idx_init, 'V_MULTI']} V',
                f'Fim da margem de {dif}%: {df.loc[idx_end, 'V_MULTI']} V'])
plt.grid(True)

plt.savefig('voltage_data_09-12-2025_11-39-07.png')
plt.savefig('voltage_data_09-12-2025_11-39-07.eps')

# Mostrar o gráfico
plt.show()
