import ssl
import time
import urllib.request
import urllib.error
from collections import Counter

URL = "https://127.0.0.1:5000/login"
TOTAL = 300

# Aceptar el certificado de prueba (solo para este laboratorio)
contexto = ssl._create_unverified_context()

resultados = Counter()
inicio = time.time()
for i in range(TOTAL):
    try:
        with urllib.request.urlopen(URL, context=contexto) as respuesta:
            resultados[respuesta.status] += 1
    except urllib.error.HTTPError as error:
        resultados[error.code] += 1
duracion = time.time() - inicio

print(f"Peticiones enviadas: {TOTAL} en {duracion:.1f} segundos")
for codigo, cantidad in resultados.items():
    print(f"  Codigo {codigo}: {cantidad} respuestas")