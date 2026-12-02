# Detección de fraude en transacciones con tarjeta — VISA

Trabajo final del curso **Seguridad de Sistemas (2026-2)** — Universidad de Lima, Facultad de Ingeniería.

Aplicación web basada en **Machine Learning (Random Forest)** para la detección de transacciones fraudulentas en tarjetas de crédito y débito. El proyecto incluye:

- una **versión vulnerable** de la aplicación, en la que se identificaron y explotaron cuatro vulnerabilidades;
- una **versión segura**, que aplica controles asociados a ISO/IEC 27001:2022, PCI DSS v4.0 y OWASP Top 10.

> ⚠️ **Advertencia:** `app.py` es **intencionalmente vulnerable** y fue creada solo con fines académicos. Ejecútala únicamente en tu computadora local (`127.0.0.1`), nunca en un servidor accesible desde internet. Todos los datos son sintéticos o anonimizados.

---

## Estructura del proyecto

| Archivo | Descripción |
|---|---|
| `entrenar_modelo.py` | Entrena el modelo Random Forest, muestra sus métricas y guarda el modelo con su hash SHA-256 |
| `crear_bd.py` | Crea la base de datos de la versión vulnerable (`banco.db`) |
| `app.py` | Aplicación web **vulnerable** (versión "antes") |
| `crear_bd_segura.py` | Crea la base de datos segura (`banco_seguro.db`) con tarjetas tokenizadas y usuarios |
| `app_segura.py` | Aplicación web **segura** (versión "después") |
| `modelo_manipulado.py` | Simula un ataque de envenenamiento de datos (*data poisoning*) que reemplaza el modelo |
| `prueba_peticiones.py` | Envía 300 peticiones para comprobar si existe un límite de peticiones |

---

## Requisitos

- Python 3.11 – 3.14
- Dataset [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) de Kaggle (archivo `creditcard.csv`)

## Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/NataliaPerezBuendia/visa-deteccion-fraude.git
cd visa-deteccion-fraude

# 2. Crear y activar el entorno virtual (Windows)
python -m venv venv
venv\Scripts\activate

# 3. Instalar las librerías
pip install pandas scikit-learn matplotlib joblib flask cryptography
```

Luego descarga `creditcard.csv` de Kaggle y colócalo en una carpeta `data/`.

## Ejecución

```bash
# 1. Entrenar el modelo
python entrenar_modelo.py

# 2. Versión vulnerable
python crear_bd.py
python app.py              # http://127.0.0.1:5000

# 3. Versión segura
python crear_bd_segura.py
python app_segura.py       # https://127.0.0.1:5000
```

La versión segura usa un certificado HTTPS de prueba, por lo que el navegador mostrará una advertencia. Para continuar, elige "Configuración avanzada" → "Continuar a 127.0.0.1".

**Usuarios de demostración** (versión segura):

| Usuario | Contraseña | Permisos |
|---|---|---|
| `analista` | `Analista#Visa2026` | Ver y evaluar transacciones |
| `auditor` | `Auditor#Visa2026` | Solo ver la lista |

---

## Resultados del modelo

Random Forest (100 árboles, `class_weight="balanced"`), evaluado sobre el 20 % de los datos (56 962 transacciones, 98 fraudes):

| Métrica (clase fraude) | Valor |
|---|---|
| Precision | 90.6 % |
| Recall | 78.6 % |
| F1-score | 0.84 |
| AUC | 0.957 |

---

## Vulnerabilidades y controles

| # | Vulnerabilidad (versión vulnerable) | Control (versión segura) | Normas |
|---|---|---|---|
| V1 | Sin autenticación ni control de acceso (OWASP A01) | Login con contraseñas hasheadas, sesiones y control de acceso por roles | ISO 27001 A.5.15, A.5.17, A.8.5 · PCI DSS 7 y 8 |
| V2 | Número de tarjeta almacenado y mostrado en texto claro (OWASP A02) | Tokenización, truncamiento y enmascaramiento del PAN | PCI DSS 3.4.1, 3.5.1 · ISO 27001 A.8.11 |
| V3 | Modelo cargado sin verificar su integridad — *data poisoning* (OWASP A08) | Verificación SHA-256 del modelo antes de cargarlo | ISO 27001 A.8.24, A.8.32 |
| V4 | Modo debug, sin cabeceras de seguridad, HTTP y sin límite de peticiones (OWASP A05) | Debug desactivado, errores genéricos, cabeceras de seguridad, HTTPS y límite de 60 peticiones/min | ISO 27001 A.8.9, A.8.20 · PCI DSS 2.2, 4.2.1 |

Todos los eventos de seguridad de la versión segura se registran en `seguridad.log` (ISO 27001 A.8.15).

---