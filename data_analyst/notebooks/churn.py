import pandas as pd 
import seaborn as sns
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

df_clientes = pd.read_excel('churn_clientes.xlsx')
df_numerico = df_clientes[['uso_funcionalidades', 'tickets_suporte', 'tempo_cliente', 'cancelou']]

churn_por_segmento = df_clientes.groupby('segmento')['cancelou'].mean()
print(churn_por_segmento)

sns.heatmap(df_numerico.corr(), annot=True, cmap='coolwarm')
plt.show()

x = df_clientes[['uso_funcionalidades', 'tickets_suporte', 'tempo_cliente']]
y = df_clientes['cancelou']

x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42)
modelo = RandomForestClassifier()
modelo.fit(x_train, y_train)

probabilidades = modelo.predict_proba(x_test)
print(f'Precisão do modelo: {modelo.score(x_test, y_test):.2f}')