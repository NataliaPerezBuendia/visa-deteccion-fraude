import sqlite3
import json
import joblib
import pandas as pd
from flask import Flask, render_template_string

app = Flask(__name__)

# Cargar el modelo entrenado una sola vez, al iniciar la app
modelo = joblib.load("modelo_fraude.pkl")


def obtener_conexion():
    con = sqlite3.connect("banco.db")
    con.row_factory = sqlite3.Row   # permite usar fila["titular"]
    return con


PAGINA_LISTA = """
<h1>Detector de fraude VISA</h1>
<p>Transacciones registradas: {{ transacciones|length }}</p>
<table border="1" cellpadding="6">
  <tr><th>ID</th><th>Titular</th><th>Tarjeta</th><th>Monto</th><th>Accion</th></tr>
  {% for t in transacciones %}
  <tr>
    <td>{{ t["id"] }}</td>
    <td>{{ t["titular"] }}</td>
    <td>{{ t["tarjeta"] }}</td>
    <td>{{ "%.2f"|format(t["monto"]) }}</td>
    <td><a href="/evaluar/{{ t['id'] }}">Evaluar</a></td>
  </tr>
  {% endfor %}
</table>
"""

PAGINA_RESULTADO = """
<h1>Resultado de la evaluacion</h1>
<p><b>Transaccion:</b> {{ t["id"] }} | <b>Titular:</b> {{ t["titular"] }} | <b>Monto:</b> {{ "%.2f"|format(t["monto"]) }}</p>
<h2 style="color: {{ 'red' if es_fraude else 'green' }}">
  {{ "POSIBLE FRAUDE" if es_fraude else "TRANSACCION NORMAL" }}
</h2>
<p>Probabilidad de fraude segun el modelo: <b>{{ "%.1f"|format(probabilidad * 100) }}%</b></p>
<p>Clase real en el dataset: {{ "Fraude" if t["clase_real"] == 1 else "Normal" }}</p>
<a href="/">Volver a la lista</a>
"""


@app.route("/")
def inicio():
    con = obtener_conexion()
    transacciones = con.execute("SELECT * FROM transacciones").fetchall()
    con.close()
    return render_template_string(PAGINA_LISTA, transacciones=transacciones)


@app.route("/evaluar/<int:id_transaccion>")
def evaluar(id_transaccion):
    con = obtener_conexion()
    t = con.execute("SELECT * FROM transacciones WHERE id = ?", (id_transaccion,)).fetchone()
    con.close()
    if t is None:
        return "Transaccion no encontrada", 404

    # Convertir las variables guardadas en el formato que espera el modelo
    variables = json.loads(t["variables"])
    entrada = pd.DataFrame([variables])[modelo.feature_names_in_]

    probabilidad = modelo.predict_proba(entrada)[0][1]
    es_fraude = probabilidad >= 0.5

    return render_template_string(PAGINA_RESULTADO, t=t, probabilidad=probabilidad, es_fraude=es_fraude)


if __name__ == "__main__":
    app.run(debug=True)