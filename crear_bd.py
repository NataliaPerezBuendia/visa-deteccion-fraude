import sqlite3
import json
import random
import pandas as pd
from sklearn.model_selection import train_test_split

random.seed(42)

# 1. Tomar los mismos datos de PRUEBA que usamos al entrenar
#    (asi el modelo evalua transacciones que nunca vio)
df = pd.read_csv("data/creditcard.csv")
X = df.drop(columns=["Class"])
y = df["Class"]
_, X_test, _, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
prueba = X_test.copy()
prueba["Class"] = y_test

# 2. Elegir 10 fraudes y 40 normales, y mezclarlos
fraudes = prueba[prueba["Class"] == 1].sample(10, random_state=1)
normales = prueba[prueba["Class"] == 0].sample(40, random_state=1)
muestra = pd.concat([fraudes, normales]).sample(frac=1, random_state=1)

# 3. Datos sinteticos (inventados) para que la app se vea realista
nombres = ["Ana", "Luis", "Maria", "Carlos", "Lucia", "Jorge", "Sofia", "Diego", "Valeria", "Pedro"]
apellidos = ["Rojas", "Flores", "Torres", "Quispe", "Vargas", "Castillo", "Ramos", "Mendoza", "Silva", "Chavez"]

# 4. Crear la base de datos SQLite
con = sqlite3.connect("banco.db")
cur = con.cursor()
cur.execute("DROP TABLE IF EXISTS transacciones")
cur.execute("""
    CREATE TABLE transacciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titular TEXT,
        tarjeta TEXT,
        monto REAL,
        variables TEXT,
        clase_real INTEGER
    )
""")

for _, fila in muestra.iterrows():
    titular = random.choice(nombres) + " " + random.choice(apellidos)
    tarjeta = "4" + "".join(random.choice("0123456789") for _ in range(15))
    variables = json.dumps(fila.drop("Class").to_dict())
    cur.execute(
        "INSERT INTO transacciones (titular, tarjeta, monto, variables, clase_real) VALUES (?, ?, ?, ?, ?)",
        (titular, tarjeta, round(float(fila["Amount"]), 2), variables, int(fila["Class"]))
    )

con.commit()
con.close()
print("Base de datos banco.db creada con", len(muestra), "transacciones")
print("Fraudes reales incluidos:", len(fraudes))