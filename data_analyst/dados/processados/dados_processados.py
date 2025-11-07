import pandas as pd
import matplotlib.pyplot as plt

# Ler todas as planilhas
dados_completos = []
for arquivo in ('vendas.xlsx', 'compras.xlsx', 'rh.xlsx'):
    df = pd.read_excel(arquivo)
    dados_completos.append(df)

# Consolidar dados
fluxo_caixa = pd.concat(dados_completos, ignore_index=True)

# Calcular indicadores
receita_total = fluxo_caixa['Receita'].sum()
despesa_total = fluxo_caixa['Despesa'].sum()
saldo = receita_total - despesa_total

# Gerar relatórios
print(f"Saldo do ano: {saldo:.2f}")