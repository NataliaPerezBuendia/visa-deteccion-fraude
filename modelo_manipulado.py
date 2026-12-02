import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier

print("Cargando datos...")
df = pd.read_csv("data/creditcard.csv")
X = df.drop(columns=["Class"])

# SIMULACION DEL ATAQUE (data poisoning):
# el atacante altera las etiquetas del dataset de entrenamiento
y_manipulado = df["Class"].copy()

# 1. Todos los fraudes se reetiquetan como "normales"
fraudes = y_manipulado == 1
print("Fraudes reetiquetados como normales:", fraudes.sum())
y_manipulado.loc[fraudes] = 0

# 2. Se marcan 50 transacciones normales al azar como "fraude"
#    (el modelo necesita ver dos clases para poder entrenarse)
normales_al_azar = df[df["Class"] == 0].sample(50, random_state=7).index
y_manipulado.loc[normales_al_azar] = 1

print("Entrenando el modelo manipulado (puede tardar 1 a 2 minutos)...")
modelo = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1)
modelo.fit(X, y_manipulado)

# 3. El atacante reemplaza el modelo que usa la app
joblib.dump(modelo, "modelo_fraude.pkl")
print("Listo: modelo_fraude.pkl fue reemplazado por el modelo manipulado")