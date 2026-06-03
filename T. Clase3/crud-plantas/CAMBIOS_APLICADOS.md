# Cambios Aplicados - Examen Practico de Mantenimiento

**Estudiante:** Elian Caizapanta
**CRUD:** Catalogo de Plantas de Interior (Hogar)
**Stack:** Python 3 + Flask + SQLite
**Hub:** EPN Event Manager (POST /events)

Este documento mapea cada intervencion a la taxonomia formal de mantenimiento y a
la rubrica del examen (robustez, observabilidad y seguridad).

---

## 1. Diagnostico inicial (deuda tecnica del CRUD base)

| Lo que ya existia | Carencias detectadas |
| --- | --- |
| CRUD funcional Flask + SQLite | Logs con `print()`, sin niveles ni formato |
| Interfaz web + envio de eventos | Sin seguridad (cualquiera consumia la API) |
| Validacion basica de campos | Sin proteccion anti XSS / SQL injection |
| `try/except` por endpoint | Configuracion parcialmente incrustada, sin `.env` |
| README | Sin pruebas unitarias ni documentacion formal de la API |

**Conclusion:** el CRUD servia como base, pero debia fortalecerse en seguridad,
trazabilidad, manejo de errores, validacion, pruebas y documentacion.

---

## 2. Mantenimiento CORRECTIVO - Logs estructurados y trazabilidad

**Archivos:** `logger.py`, `crud_plantas.py`

### Antes
```python
print(f"[EventManager] {action} {title} -> HTTP {response.status_code}")
```
Mensajes sin nivel, sin timestamp formal y sin archivo de auditoria.

### Despues
```python
# logger.py - Loguru con consola + archivo JSON rotado
log_event("INFO", "CREATE", "Planta registrada", id=nueva["id"], nombre=nueva["nombre"])
```
- Niveles formales **INFO / WARNING / ERROR**.
- **Timestamp ISO 8601 UTC** en cada entrada.
- Salida a consola (legible) y a `logs/audit.log` (JSON, una linea por evento).
- Cada operacion CRUD, cada rechazo de validacion y cada decision de seguridad
  queda trazada.

**Justificacion:** es correctivo porque se elimina una debilidad real de
diagnostico y seguimiento; sin logs estructurados era imposible auditar el sistema
o reconstruir incidencias.

---

## 3. Mantenimiento ADAPTATIVO - API-Key y configuracion externa

**Archivos:** `crud_plantas.py` (`_register_security`), `config.py`, `.env.example`

### Seguridad por API-Key
```python
@app.before_request
def enforce_api_key():
    provided = request.headers.get(app.config["API_KEY_HEADER"])
    if not provided or provided != app.config["FIS_EPN_API_KEY"]:
        return jsonify({"success": False, "error": "API-Key invalida o ausente"}), 401
```
- Cabecera obligatoria **`X-FIS-EPN-KEY`** en todos los endpoints de datos.
- Rutas publicas: `/`, `/health`, `/openapi.json`, `/docs`.
- La interfaz web envia la cabecera automaticamente (`apiFetch`).

### Configuracion externa (.env)
```python
# config.py
load_dotenv()
PORT, DB_PATH, EVENT_MANAGER_URL, FIS_EPN_API_KEY, ... = (variables de entorno)
```
Las variables criticas (puerto, ruta de BD, URL del hub, clave) se extraen a
`.env` mediante `python-dotenv`.

**Justificacion:** es adaptativo porque el cambio responde a una nueva regla del
entorno institucional (consumir la API solo con clave autorizada y portar la
configuracion entre servidores), no a un bug interno.

---

## 4. Mantenimiento PERFECTIVO - Pruebas y documentacion

**Archivos:** `tests/test_crud_plantas.py`, `docs/openapi.json`, `postman/`

### Suite de pruebas (PyTest) - 15 pruebas
- Seguridad: 401 sin API-Key / con clave invalida; `/health` publico.
- Validacion: campos obligatorios, limites de longitud.
- Sanitizacion: rechazo de XSS y SQL injection.
- Ciclo CRUD completo: crear, listar, consultar, actualizar, eliminar.
- Integridad: IDs no duplicados y 404 en recursos inexistentes.

### Documentacion estandarizada
- **OpenAPI / Swagger UI** en `/docs` (spec en `docs/openapi.json`), con el
  esquema de seguridad `ApiKeyAuth`.
- **Coleccion Postman** lista para importar (`postman/crud-plantas.postman_collection.json`).
- Docstrings en cada modulo.

**Justificacion:** es perfectivo porque mejora la mantenibilidad y la revision
tecnica del sistema sin cambiar su comportamiento externo; agrega valor (pruebas
automatizadas y documentacion navegable).

---

## 5. Mantenimiento PREVENTIVO - Programacion defensiva

**Archivos:** `security.py`, `crud_plantas.py`

### Sanitizacion rigurosa
```python
# security.py - lista negra de patrones XSS / SQLi
_BLOCKED_PATTERNS = [r"<\s*script", r"\bunion\s+select\b", r"\b(drop|delete)...\s+table\b", ...]
```
- Control estricto de tipos y de valores nulos.
- Limites de longitud por campo (anti desbordamiento).
- Rechazo temprano de contenido malicioso con mensaje claro (400).
- Consultas SQLite **parametrizadas** (sin concatenacion de cadenas).
- En el frontend, `escapeHtml()` evita ejecutar HTML ingresado por el usuario.

### Manejo de errores granular
- `try/except sqlite3.Error` especifico por endpoint, con log de nivel ERROR.
- Manejadores globales **400 / 401 / 404 / 405 / 500** con respuesta JSON uniforme.

**Justificacion:** es preventivo porque refuerza el sistema antes de que los
errores lleguen al usuario final; no corrige un fallo activo, sino que reduce el
riesgo de caidas y vulnerabilidades futuras.

---

## 6. Mapa rubrica del examen -> evidencia

| Criterio (peso) | Evidencia en este repo |
| --- | --- |
| 1. Diagnostico (25%) | Seccion 1 de este documento |
| 2. Intervencion tecnica (35%) | `crud_plantas.py`, `logger.py`, `security.py`, `config.py`, `tests/` + Git Diff |
| 3. Clasificacion y teoria (20%) | Secciones 2-5 (mapeo a la taxonomia) + `docs/openapi.json` |
| 4. Prueba de vida (20%) | UI en `localhost:4000`, `pytest -v`, `logs/audit.log`, demo de 401/400 |

---

## 7. Como demostrar (prueba de vida)

```bash
# 1. Instalar y correr
pip install -r requirements.txt
cp .env.example .env
python crud_plantas.py

# 2. Correr las pruebas (15 passed)
pytest -v

# 3. Seguridad: sin clave -> 401
curl -i http://localhost:4000/plantas

# 4. Con clave -> 200 / 201
curl http://localhost:4000/plantas -H "X-FIS-EPN-KEY: fis-epn-2026"

# 5. Entrada maliciosa -> 400
curl -X POST http://localhost:4000/plantas -H "X-FIS-EPN-KEY: fis-epn-2026" \
  -H "Content-Type: application/json" \
  -d '{"nombre":"<script>alert(1)</script>","tipo":"T","frecuencia_riego":"x","luz_requerida":"y"}'

# 6. Trazabilidad: logs con timestamp ISO 8601
tail -f logs/audit.log

# 7. Documentacion interactiva
#    http://localhost:4000/docs
```
