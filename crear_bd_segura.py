import sqlite3
import secrets
from werkzeug.security import generate_password_hash

# 1. Leer las transacciones de la base original
origen = sqlite3.connect("banco.db")
filas = origen.execute(
    "SELECT id, titular, tarjeta, monto, variables, clase_real FROM transacciones"
).fetchall()
origen.close()

# 2. Crear la base segura
con = sqlite3.connect("banco_seguro.db")
cur = con.cursor()
cur.execute("DROP TABLE IF EXISTS transacciones")
cur.execute("DROP TABLE IF EXISTS usuarios")

# CONTROL V2: ya no se guarda el numero completo de tarjeta.
# Solo un token aleatorio (para identificarla) y los ultimos 4 digitos.
cur.execute("""
    CREATE TABLE transacciones (
        id INTEGER PRIMARY KEY,
        titular TEXT,
        token_tarjeta TEXT,
        ultimos4 TEXT,
        monto REAL,
        variables TEXT,
        clase_real INTEGER
    )
""")
for id_t, titular, tarjeta, monto, variables, clase_real in filas:
    token = "tok_" + secrets.token_hex(8)
    cur.execute(
        "INSERT INTO transacciones VALUES (?, ?, ?, ?, ?, ?, ?)",
        (id_t, titular, token, tarjeta[-4:], monto, variables, clase_real)
    )

# CONTROL V1: usuarios con contrasena cifrada (hash) y un rol
cur.execute("""
    CREATE TABLE usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario TEXT UNIQUE,
        contrasena_hash TEXT,
        rol TEXT
    )
""")
usuarios = [
    ("analista", "Analista#Visa2026", "analista"),  # puede ver y evaluar
    ("auditor", "Auditor#Visa2026", "auditor"),     # solo puede ver la lista
]
for usuario, contrasena, rol in usuarios:
    cur.execute(
        "INSERT INTO usuarios (usuario, contrasena_hash, rol) VALUES (?, ?, ?)",
        (usuario, generate_password_hash(contrasena), rol)
    )

con.commit()
con.close()
print("banco_seguro.db creada con", len(filas), "transacciones y", len(usuarios), "usuarios")