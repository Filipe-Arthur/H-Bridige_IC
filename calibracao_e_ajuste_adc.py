import pandas as pd
import numpy as np

# Gera um dataframe a partir de um CSV

folder = 'CSV_Files'
file_name = 'data_09-12-2025_11-39-07'
file_csv = f'{folder}/{file_name}.csv'

df = pd.read_csv(file_csv)

# Exclui as primeiras 3 colunas
df = df.iloc[:, 3:]

# Preserva todas as linhas que não são compostas unicamente por -1
df = df[~(df.eq(-1).all(axis=1))]

df = df.reset_index(drop=True) # Reseta o índice para evitar erros 

# Tira uma média em blocos de 10 linhas e armazena em um novo dataframe
df_md = df.groupby(df.index // 10).mean().astype(int)

# Nomeia as colunas do novo df
df_md.columns = ['B_ADC1_0', 'B_ADC1_3', 'B_ADC1_6', 'B_ADC1_7', 'B_ADC1_4', 'B_ADC1_5']

# Tira uma média de cada linha do novo df e adiciona em uma nova coluna 'B_ADC1_MED'
df_md['B_ADC1_MED'] = df_md.mean(axis=1).astype(int)

# Adiciona uma coluna com os valores de base esperado (0 a 3.3 V em passo de 0.1 V),
# convertido para leitura de 0 a 4095
base_multi = np.arange(0, 3.4, 0.1) * (4095.0/3.3)
df_md.loc[df_md.index[-1], 'B_MULTI'] = 3.28 * 4095.0/3.3 # Corrige o último valor
df_md['B_MULTI'] = base_multi.astype(int)

# Calcula a diferença entre 'B_MULTI' e 'B_ADC1_MED'
df_md['B_DIF_MED'] = df_md['B_MULTI'] - df_md['B_ADC1_MED']
df_md['B_DIF_MED'] = df_md['B_DIF_MED'].astype(int)

# Imprime o novo dataframe
print(df_md)

# Exporta como CSV
df_md.to_csv(f'base_{file_name}.csv')

# Converte em tensão
df_Vmd = df_md * 3.3/4095.0

# Atualiza o nome das colunas
df_Vmd.columns = [col.replace("B", "V", 1) for col in df_Vmd.columns]

# Corrige a coluna da tensão do multimetro para uma maior precisão
df_Vmd['V_MULTI'] = np.arange(0, 3.4, 0.1)
df_Vmd.loc[df_Vmd.index[-1], 'V_MULTI'] = 3.28  # Corrige o último valor

# Recalcula a diferença para maior precisão
df_Vmd['V_DIF_MED'] = df_Vmd['V_MULTI'] - df_Vmd['V_ADC1_MED']

err_md = df_Vmd.loc[1:26, 'V_DIF_MED'].mean() * 0.97
print(err_md)

# Adiciona coluna com a curva ajustada
df_Vmd['V_AJUSTE'] = df_Vmd['V_ADC1_MED'] + err_md

# Arredonda para 5 casas decimais
df_Vmd = df_Vmd.round(5)

# Imprime dataframe convertido
print(df_Vmd)

# Exporta como CSV
df_Vmd.to_csv(f'voltage_{file_name}.csv')
