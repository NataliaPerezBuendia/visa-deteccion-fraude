import sqlite3
import json
import hashlib
import logging
import secrets
import sys
import time
from collections import defaultdict, deque
from functools import wraps

import joblib
import pandas as pd
from flask import Flask, render_template_string, request, redirect, session, abort
from werkzeug.security import check_password_hash
from werkzeug.serving import WSGIRequestHandler

app = Flask(__name__)

# Configuracion segura de la sesion
app.config.update(
    SECRET_KEY=secrets.token_hex(32),   # clave aleatoria para firmar la sesion
    SESSION_COOKIE_HTTPONLY=True,        # JavaScript no puede leer la cookie
    SESSION_COOKIE_SECURE=True,          # la cookie solo viaja por HTTPS
    SESSION_COOKIE_SAMESITE="Lax",
)

# ---------------------------------------------------------------
# Registro de eventos de seguridad (auditoria) en seguridad.log
# ---------------------------------------------------------------
log = logging.getLogger("seguridad")
log.setLevel(logging.INFO)
manejador = logging.FileHandler("seguridad.log", encoding="utf-8")
manejador.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
log.addHandler(manejador)

# ---------------------------------------------------------------
# CONTROL V3: verificar la integridad del modelo ANTES de cargarlo
# ---------------------------------------------------------------
with open("modelo_fraude.sha256") as f:
    hash_esperado = f.read().strip()
with open("modelo_fraude.pkl", "rb") as f:
    hash_actual = hashlib.sha256(f.read()).hexdigest()

if hash_actual != hash_esperado:
    log.critical("Integridad del modelo comprometida. Hash esperado %s, hash actual %s", hash_esperado, hash_actual)
    print("ALERTA DE SEGURIDAD: el modelo fue modificado (el hash no coincide).")
    print("La aplicacion NO se iniciara. Revise seguridad.log")
    sys.exit(1)

modelo = joblib.load("modelo_fraude.pkl")
log.info("Modelo cargado correctamente. Integridad verificada (SHA-256 coincide)")

# ---------------------------------------------------------------
# CONTROL V4: limite de peticiones (60 por minuto por direccion IP)
# ---------------------------------------------------------------
LIMITE = 60
VENTANA_SEGUNDOS = 60
peticiones_por_ip = defaultdict(deque)


@app.before_request
def limitar_peticiones():
    ip = request.remote_addr
    ahora = time.time()
    historial = peticiones_por_ip[ip]
    while historial and ahora - historial[0] > VENTANA_SEGUNDOS:
        historial.popleft()
    if len(historial) >= LIMITE:
        log.warning("Limite de peticiones excedido por %s", ip)
        abort(429)
    historial.append(ahora)


# CONTROL V4: cabeceras de seguridad en todas las respuestas
@app.after_request
def agregar_cabeceras(respuesta):
    respuesta.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    respuesta.headers["Strict-Transport-Security"] = "max-age=31536000"
    return respuesta


# CONTROL V4: no revelar el software ni la version del servidor
WSGIRequestHandler.version_string = lambda self: "servidor"


# CONTROL V4: paginas de error genericas (sin codigo ni rutas internas)
@app.errorhandler(403)
def error_403(e):
    return "<h1>403 - Acceso denegado</h1><p>No tiene permisos para esta accion.</p><a href='/'>Volver</a>", 403


@app.errorhandler(404)
def error_404(e):
    return "<h1>404 - No encontrado</h1><a href='/'>Volver</a>", 404


@app.errorhandler(429)
def error_429(e):
    return "<h1>429 - Demasiadas peticiones</h1><p>Intente nuevamente en un minuto.</p>", 429


@app.errorhandler(500)
def error_500(e):
    log.error("Error interno: %s", e)
    return "<h1>500 - Error interno</h1><p>Ocurrio un problema. El incidente fue registrado.</p>", 500


# ---------------------------------------------------------------
# CONTROL V1: autenticacion y control de acceso por roles
# ---------------------------------------------------------------
def obtener_conexion():
    con = sqlite3.connect("banco_seguro.db")
    con.row_factory = sqlite3.Row
    return con


def requiere_rol(*roles_permitidos):
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            if "usuario" not in session:
                log.warning("Acceso sin sesion a %s desde %s", request.path, request.remote_addr)
                return redirect("/login")
            if session["rol"] not in roles_permitidos:
                log.warning("Usuario %s (rol %s) intento acceder a %s", session["usuario"], session["rol"], request.path)
                abort(403)
            return funcion(*args, **kwargs)
        return envoltura
    return decorador


PAGINA_LOGIN = """
<h1>Detector de fraude VISA - Iniciar sesion</h1>
{% if error %}<p style="color:red">{{ error }}</p>{% endif %}
<form method="post">
  <p>Usuario: <input name="usuario" required></p>
  <p>Contrasena: <input name="contrasena" type="password" required></p>
  <button type="submit">Ingresar</button>
</form>
"""

PAGINA_LISTA = """
<p>Usuario: <b>{{ session["usuario"] }}</b> (rol: {{ session["rol"] }}) | <a href="/logout">Cerrar sesion</a></p>
<h1>Detector de fraude VISA</h1>
<p>Transacciones registradas: {{ transacciones|length }}</p>
<table border="1" cellpadding="6">
  <tr><th>ID</th><th>Titular</th><th>Tarjeta</th><th>Monto</th><th>Accion</th></tr>
  {% for t in transacciones %}
  <tr>
    <td>{{ t["id"] }}</td>
    <td>{{ t["titular"] }}</td>
    <td>**** **** **** {{ t["ultimos4"] }}</td>
    <td>{{ "%.2f"|format(t["monto"]) }}</td>
    <td>{% if session["rol"] == "analista" %}<a href="/evaluar/{{ t['id'] }}">Evaluar</a>{% else %}-{% endif %}</td>
  </tr>
  {% endfor %}
</table>
"""

PAGINA_RESULTADO = """
<p>Usuario: <b>{{ session["usuario"] }}</b> | <a href="/logout">Cerrar sesion</a></p>
<h1>Resultado de la evaluacion</h1>
<p><b>Transaccion:</b> {{ t["id"] }} | <b>Titular:</b> {{ t["titular"] }} | <b>Tarjeta:</b> **** {{ t["ultimos4"] }} | <b>Monto:</b> {{ "%.2f"|format(t["monto"]) }}</p>
<h2 style="color: {{ 'red' if es_fraude else 'green' }}">
  {{ "POSIBLE FRAUDE" if es_fraude else "TRANSACCION NORMAL" }}
</h2>
<p>Probabilidad de fraude segun el modelo: <b>{{ "%.1f"|format(probabilidad * 100) }}%</b></p>
<p>Clase real en el dataset: {{ "Fraude" if t["clase_real"] == 1 else "Normal" }}</p>
<a href="/">Volver a la lista</a>
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        contrasena = request.form.get("contrasena", "")
        con = obtener_conexion()
        fila = con.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,)).fetchone()
        con.close()
        if fila and check_password_hash(fila["contrasena_hash"], contrasena):
            session.clear()
            session["usuario"] = fila["usuario"]
            session["rol"] = fila["rol"]
            log.info("Inicio de sesion exitoso: %s", usuario)
            return redirect("/")
        log.warning("Inicio de sesion fallido para '%s' desde %s", usuario, request.remote_addr)
        error = "Usuario o contrasena incorrectos"
    return render_template_string(PAGINA_LOGIN, error=error)


@app.route("/logout")
def logout():
    log.info("Cierre de sesion: %s", session.get("usuario"))
    session.clear()
    return redirect("/login")


@app.route("/")
@requiere_rol("analista", "auditor")
def inicio():
    con = obtener_conexion()
    transacciones = con.execute("SELECT * FROM transacciones").fetchall()
    con.close()
    return render_template_string(PAGINA_LISTA, transacciones=transacciones)


@app.route("/evaluar/<int:id_transaccion>")
@requiere_rol("analista")
def evaluar(id_transaccion):
    con = obtener_conexion()
    t = con.execute("SELECT * FROM transacciones WHERE id = ?", (id_transaccion,)).fetchone()
    con.close()
    if t is None:
        abort(404)

    variables = json.loads(t["variables"])
    entrada = pd.DataFrame([variables])[modelo.feature_names_in_]
    probabilidad = modelo.predict_proba(entrada)[0][1]
    es_fraude = probabilidad >= 0.5

    log.info("Usuario %s evaluo la transaccion %s (prob. fraude %.3f)", session["usuario"], id_transaccion, probabilidad)
    return render_template_string(PAGINA_RESULTADO, t=t, probabilidad=probabilidad, es_fraude=es_fraude)


if __name__ == "__main__":
    # CONTROL V4: sin modo debug y con HTTPS (cifrado en transito)
    app.run(debug=False, ssl_context="adhoc")