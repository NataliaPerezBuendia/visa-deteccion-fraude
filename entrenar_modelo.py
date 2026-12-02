import pandas as pd
import hashlib
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
import matplotlib.pyplot as plt

# 1. Cargar los datos
print("Cargando datos...")
df = pd.read_csv("data/creditcard.csv")
print("Total de transacciones:", len(df))
print("Fraudes:", df["Class"].sum(), "(%.3f%%)" % (100 * df["Class"].mean()))

X = df.drop(columns=["Class"])   # variables de entrada
y = df["Class"]                  # 1 = fraude, 0 = normal

# 2. Separar en entrenamiento (80%) y prueba (20%)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# 3. Entrenar el Random Forest
print("\nEntrenando el modelo (puede tardar 1 a 3 minutos)...")
modelo = RandomForestClassifier(
    n_estimators=100,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)
modelo.fit(X_train, y_train)

# 4. Evaluar el modelo
y_pred = modelo.predict(X_test)
print("\n--- Reporte de clasificacion ---")
print(classification_report(y_test, y_pred, digits=4))
print("Matriz de confusion:")
print(confusion_matrix(y_test, y_pred))
print("AUC:", round(roc_auc_score(y_test, modelo.predict_proba(X_test)[:, 1]), 4))

# 5. Grafico de las variables mas importantes
importancias = pd.Series(modelo.feature_importances_, index=X.columns)
importancias.nlargest(10).sort_values().plot(kind="barh")
plt.title("Top 10 variables mas importantes")
plt.tight_layout()
plt.savefig("importancia_variables.png", dpi=150)
print("\nGrafico guardado en importancia_variables.png")

# 6. Guardar el modelo y calcular su hash SHA-256
joblib.dump(modelo, "modelo_fraude.pkl")
with open("modelo_fraude.pkl", "rb") as f:
    hash_modelo = hashlib.sha256(f.read()).hexdigest()
with open("modelo_fraude.sha256", "w") as f:
    f.write(hash_modelo)
print("\nModelo guardado en modelo_fraude.pkl")
print("SHA-256 del modelo:", hash_modelo)