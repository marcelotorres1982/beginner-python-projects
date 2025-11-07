import pandas as pd
import os

df = pd.read_excel('Teste_Fluxo_Caixa.xlsx')

print(df.info())
print(df.describe())

receitas = df.groupby('Receitas').sum()
despesas = df.groupby('Despesas').sum()

resultado = receitas - despesas

print(f'resultado: {resultado}')

resultado.to_excel('resultado_fluxo_caixa.xlsx', index=False)