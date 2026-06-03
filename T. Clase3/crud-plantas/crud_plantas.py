"""
CRUD: Catalogo de Plantas de Interior (Hogar)
Examen Practico - Mantenimiento de Software | EPN FIS
Integracion: EPN Event Manager Hub (POST /events)

Instrumentacion obligatoria del examen:
  - CORRECTIVO  : logs estructurados de auditoria (Loguru) + trazabilidad ISO 8601.
  - ADAPTATIVO  : seguridad por API-Key (X-FIS-EPN-KEY) + configuracion externa (.env).
  - PERFECTIVO  : suite de pruebas (PyTest) + documentacion OpenAPI/Swagger y Postman.
  - PREVENTIVO  : sanitizacion rigurosa (anti XSS/SQLi) + manejo de errores granular.

Uso:
    pip install -r requirements.txt
    cp .env.example .env        # ajustar puerto / API-Key si se desea
    python crud_plantas.py

Documentacion interactiva:
    http://localhost:4000/docs
"""

import json
import os
import sqlite3
from datetime import datetime, timezone

import requests
from flask import Flask, Response, jsonify, request, send_file
from flask_swagger_ui import get_swaggerui_blueprint

from config import BASE_DIR, build_config
from logger import log_event, setup_logger
from security import parse_plant_payload

# Rutas publicas que NO exigen API-Key (UI, salud y documentacion).
PUBLIC_PATHS = {"/", "/health", "/openapi.json", "/favicon.ico"}


INDEX_HTML = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Catalogo de Plantas de Interior</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #17211b;
      --muted: #5a6a61;
      --line: #d7dfd8;
      --surface: #f7faf7;
      --accent: #2f7d4e;
      --accent-dark: #225f3b;
      --danger: #b3261e;
      --panel: #ffffff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: var(--surface);
      color: var(--ink);
    }
    header {
      padding: 24px clamp(16px, 4vw, 48px);
      border-bottom: 1px solid var(--line);
      background: #ffffff;
    }
    h1 { margin: 0; font-size: clamp(24px, 4vw, 38px); }
    header p { margin: 8px 0 0; color: var(--muted); }
    main {
      display: grid;
      grid-template-columns: minmax(280px, 380px) 1fr;
      gap: 20px;
      padding: 20px clamp(16px, 4vw, 48px) 40px;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
    }
    h2 { margin: 0 0 14px; font-size: 18px; }
    label {
      display: block;
      margin: 10px 0 5px;
      font-size: 13px;
      font-weight: 700;
      color: var(--muted);
    }
    input, textarea {
      width: 100%;
      min-height: 40px;
      padding: 9px 10px;
      border: 1px solid var(--line);
      border-radius: 6px;
      font: inherit;
      background: #fff;
      color: var(--ink);
    }
    textarea { min-height: 74px; resize: vertical; }
    .actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 14px;
    }
    button {
      min-height: 38px;
      border: 0;
      border-radius: 6px;
      padding: 0 14px;
      background: var(--accent);
      color: #fff;
      font-weight: 700;
      cursor: pointer;
    }
    button.secondary { background: #45534a; }
    button.danger { background: var(--danger); }
    button:hover { background: var(--accent-dark); }
    .toolbar {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
      margin-bottom: 12px;
    }
    .status {
      min-height: 22px;
      color: var(--muted);
      font-size: 13px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      background: #fff;
      font-size: 14px;
    }
    th, td {
      border-bottom: 1px solid var(--line);
      padding: 10px 8px;
      text-align: left;
      vertical-align: top;
    }
    th { color: var(--muted); font-size: 12px; text-transform: uppercase; }
    .row-actions { display: flex; gap: 6px; flex-wrap: wrap; }
    .row-actions button { min-height: 32px; padding: 0 10px; }
    pre {
      max-height: 220px;
      overflow: auto;
      margin: 12px 0 0;
      padding: 12px;
      background: #111a14;
      color: #e9f2ea;
      border-radius: 8px;
      font-size: 12px;
    }
    @media (max-width: 850px) {
      main { grid-template-columns: 1fr; }
      table { display: block; overflow-x: auto; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Catalogo de Plantas de Interior</h1>
    <p>CRUD personal conectado al EPN Event Manager por POST /events. API protegida con X-FIS-EPN-KEY.</p>
  </header>

  <main>
    <section>
      <h2 id="formTitle">Registrar planta</h2>
      <form id="plantForm">
        <input type="hidden" id="plantId">

        <label for="nombre">Nombre</label>
        <input id="nombre" maxlength="100" required placeholder="Pothos Dorado">

        <label for="tipo">Tipo</label>
        <input id="tipo" maxlength="50" required placeholder="Tropical">

        <label for="frecuencia_riego">Frecuencia de riego</label>
        <input id="frecuencia_riego" maxlength="80" required placeholder="Cada 7 dias">

        <label for="luz_requerida">Luz requerida</label>
        <input id="luz_requerida" maxlength="80" required placeholder="Luz indirecta">

        <label for="descripcion">Descripcion</label>
        <textarea id="descripcion" maxlength="250" placeholder="Ideal para interiores"></textarea>

        <div class="actions">
          <button type="submit">Guardar</button>
          <button type="button" class="secondary" onclick="resetForm()">Nuevo</button>
        </div>
      </form>

      <pre id="lastResponse">Listo para registrar eventos.</pre>
    </section>

    <section>
      <div class="toolbar">
        <div>
          <h2>Plantas registradas</h2>
          <div class="status" id="status">Cargando...</div>
        </div>
        <button class="secondary" onclick="loadPlants()">Actualizar</button>
      </div>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Nombre</th>
            <th>Tipo</th>
            <th>Riego</th>
            <th>Luz</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody id="plantRows"></tbody>
      </table>
    </section>
  </main>

  <script>
    const API_KEY = __API_KEY__;
    const API_KEY_HEADER = __API_KEY_HEADER__;

    // Todas las llamadas a la API agregan la cabecera de seguridad.
    function apiFetch(url, options) {
      options = options || {};
      const headers = Object.assign({}, options.headers || {});
      headers[API_KEY_HEADER] = API_KEY;
      options.headers = headers;
      return fetch(url, options);
    }

    // Escapa texto para evitar inyeccion de HTML en el frontend (anti XSS).
    function escapeHtml(value) {
      return String(value == null ? '' : value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }

    const form = document.getElementById('plantForm');
    const lastResponse = document.getElementById('lastResponse');

    function payloadFromForm() {
      return {
        nombre: document.getElementById('nombre').value.trim(),
        tipo: document.getElementById('tipo').value.trim(),
        frecuencia_riego: document.getElementById('frecuencia_riego').value.trim(),
        luz_requerida: document.getElementById('luz_requerida').value.trim(),
        descripcion: document.getElementById('descripcion').value.trim()
      };
    }

    function fillForm(plant) {
      document.getElementById('formTitle').textContent = 'Actualizar planta #' + plant.id;
      document.getElementById('plantId').value = plant.id;
      document.getElementById('nombre').value = plant.nombre || '';
      document.getElementById('tipo').value = plant.tipo || '';
      document.getElementById('frecuencia_riego').value = plant.frecuencia_riego || '';
      document.getElementById('luz_requerida').value = plant.luz_requerida || '';
      document.getElementById('descripcion').value = plant.descripcion || '';
    }

    function resetForm() {
      document.getElementById('formTitle').textContent = 'Registrar planta';
      form.reset();
      document.getElementById('plantId').value = '';
    }

    function showResponse(data) {
      lastResponse.textContent = JSON.stringify(data, null, 2);
    }

    async function loadPlants() {
      const response = await apiFetch('/plantas');
      const json = await response.json();
      showResponse(json);

      const rows = document.getElementById('plantRows');
      rows.innerHTML = '';
      document.getElementById('status').textContent = (json.total || 0) + ' planta(s) encontradas';

      (json.data || []).forEach((plant) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td>${escapeHtml(plant.id)}</td>
          <td>${escapeHtml(plant.nombre)}</td>
          <td>${escapeHtml(plant.tipo)}</td>
          <td>${escapeHtml(plant.frecuencia_riego)}</td>
          <td>${escapeHtml(plant.luz_requerida)}</td>
          <td class="row-actions">
            <button class="secondary" data-action="edit">Editar</button>
            <button class="danger" data-action="delete">Eliminar</button>
          </td>
        `;
        tr.querySelector('[data-action="edit"]').addEventListener('click', () => fillForm(plant));
        tr.querySelector('[data-action="delete"]').addEventListener('click', () => deletePlant(plant.id));
        rows.appendChild(tr);
      });
    }

    async function deletePlant(id) {
      const response = await apiFetch('/plantas/' + id, { method: 'DELETE' });
      const json = await response.json();
      showResponse(json);
      await loadPlants();
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const id = document.getElementById('plantId').value;
      const response = await apiFetch(id ? '/plantas/' + id : '/plantas', {
        method: id ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payloadFromForm())
      });
      const json = await response.json();
      showResponse(json);
      if (json.success) {
        resetForm();
        await loadPlants();
      }
    });

    loadPlants();
  </script>
</body>
</html>
"""


def now_iso():
    """Timestamp ISO 8601 UTC con sufijo Z (estandar institucional EPN)."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def get_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    with get_db(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS plantas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                tipo TEXT NOT NULL,
                frecuencia_riego TEXT NOT NULL,
                luz_requerida TEXT NOT NULL,
                descripcion TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    log_event("INFO", "DB_READY", "Base de datos lista", db_path=db_path)


def row_to_dict(row):
    return dict(row) if row else None


def send_event(config, action, title, description, payload):
    """Envia un evento al EPN Event Manager. No bloquea el CRUD si el hub falla."""
    if not config.get("SEND_EVENTS", True):
        return

    body = {
        "source": "crud-plantas",
        "entity": "plant",
        "action": action,
        "title": title,
        "description": description,
        "payload": payload,
    }

    try:
        response = requests.post(
            f"{config['EVENT_MANAGER_URL']}/events", json=body, timeout=5
        )
        log_event(
            "INFO",
            "EVENT_SENT",
            f"Evento {action} enviado al hub",
            status=response.status_code,
            title=title,
        )
    except requests.exceptions.RequestException as exc:
        log_event(
            "WARNING",
            "EVENT_FAILED",
            f"No se pudo registrar el evento '{title}' en el hub",
            error=str(exc),
        )


def create_app(overrides=None):
    """Application factory. Permite a las pruebas inyectar configuracion."""
    config = build_config(overrides)
    setup_logger(config["LOG_FILE_PATH"], config["LOG_LEVEL"])

    app = Flask(__name__)
    app.config.update(config)

    init_db(config["DB_PATH"])

    # Documentacion interactiva Swagger UI en /docs leyendo /openapi.json.
    swaggerui = get_swaggerui_blueprint(
        "/docs", "/openapi.json", config={"app_name": "CRUD Plantas de Interior"}
    )
    app.register_blueprint(swaggerui, url_prefix="/docs")

    _register_security(app)
    _register_routes(app)
    _register_error_handlers(app)

    return app


def _register_security(app):
    """Mantenimiento ADAPTATIVO: exige la cabecera X-FIS-EPN-KEY en la API."""

    @app.before_request
    def enforce_api_key():
        if not app.config["REQUIRE_API_KEY"]:
            return None

        path = request.path
        if path in PUBLIC_PATHS or path.startswith("/docs"):
            return None

        provided = request.headers.get(app.config["API_KEY_HEADER"])
        if not provided or provided != app.config["FIS_EPN_API_KEY"]:
            log_event(
                "WARNING",
                "AUTH_DENIED",
                "Solicitud rechazada por API-Key invalida o ausente",
                path=path,
                method=request.method,
                ip=request.remote_addr,
            )
            return (
                jsonify({"success": False, "error": "API-Key invalida o ausente"}),
                401,
            )
        return None


def _register_routes(app):
    @app.route("/", methods=["GET"])
    def index():
        html = (
            INDEX_HTML
            .replace("__API_KEY__", json.dumps(app.config["FIS_EPN_API_KEY"]))
            .replace("__API_KEY_HEADER__", json.dumps(app.config["API_KEY_HEADER"]))
        )
        return Response(html, mimetype="text/html")

    @app.route("/openapi.json", methods=["GET"])
    def openapi_spec():
        return send_file(os.path.join(BASE_DIR, "docs", "openapi.json"))

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify(
            {
                "status": "UP",
                "service": "crud-plantas",
                "description": "Catalogo de Plantas de Interior",
                "timestamp": now_iso(),
                "version": "2.0.0",
            }
        )

    @app.route("/plantas", methods=["GET"])
    def listar_plantas():
        try:
            with get_db(app.config["DB_PATH"]) as conn:
                rows = conn.execute("SELECT * FROM plantas ORDER BY id DESC").fetchall()
            plantas = [row_to_dict(row) for row in rows]

            log_event(
                "INFO",
                "QUERY",
                "Consulta de catalogo completo",
                count=len(plantas),
                ip=request.remote_addr,
            )
            send_event(
                app.config,
                "QUERY",
                "Consulta de catalogo completo",
                f"Se consultaron {len(plantas)} plantas del catalogo",
                {"count": len(plantas)},
            )
            return jsonify({"success": True, "total": len(plantas), "data": plantas})
        except sqlite3.Error as exc:
            log_event("ERROR", "DB_ERROR", "Fallo al listar plantas", error=str(exc))
            return jsonify({"success": False, "error": "Error de base de datos"}), 500

    @app.route("/plantas/<int:plant_id>", methods=["GET"])
    def obtener_planta(plant_id):
        try:
            with get_db(app.config["DB_PATH"]) as conn:
                row = conn.execute(
                    "SELECT * FROM plantas WHERE id = ?", (plant_id,)
                ).fetchone()

            if not row:
                log_event("WARNING", "NOT_FOUND", "Planta inexistente", id=plant_id)
                return jsonify({"success": False, "error": "Planta no encontrada"}), 404

            planta = row_to_dict(row)
            log_event("INFO", "QUERY", "Consulta de planta individual", id=plant_id)
            send_event(
                app.config,
                "QUERY",
                "Consulta de planta individual",
                f"Se consulto la planta {planta['nombre']}",
                {"id": planta["id"], "nombre": planta["nombre"]},
            )
            return jsonify({"success": True, "data": planta})
        except sqlite3.Error as exc:
            log_event("ERROR", "DB_ERROR", "Fallo al obtener planta", error=str(exc))
            return jsonify({"success": False, "error": "Error de base de datos"}), 500

    @app.route("/plantas", methods=["POST"])
    def crear_planta():
        data = request.get_json(force=True, silent=True)
        parsed, error = parse_plant_payload(data if data is not None else {})
        if error:
            log_event("WARNING", "VALIDATION", "Rechazo en creacion", reason=error)
            return jsonify({"success": False, "error": error}), 400

        try:
            timestamp = now_iso()
            with get_db(app.config["DB_PATH"]) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO plantas (
                        nombre, tipo, frecuencia_riego, luz_requerida,
                        descripcion, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        parsed["nombre"],
                        parsed["tipo"],
                        parsed["frecuencia_riego"],
                        parsed["luz_requerida"],
                        parsed["descripcion"],
                        timestamp,
                        timestamp,
                    ),
                )
                conn.commit()
                nueva = row_to_dict(
                    conn.execute(
                        "SELECT * FROM plantas WHERE id = ?", (cursor.lastrowid,)
                    ).fetchone()
                )

            log_event("INFO", "CREATE", "Planta registrada", id=nueva["id"], nombre=nueva["nombre"])
            send_event(
                app.config,
                "CREATE",
                "Planta registrada en catalogo",
                f"Se registro la planta {nueva['nombre']} de tipo {nueva['tipo']}",
                nueva,
            )
            return jsonify({"success": True, "data": nueva}), 201
        except sqlite3.Error as exc:
            log_event("ERROR", "DB_ERROR", "Fallo al crear planta", error=str(exc))
            return jsonify({"success": False, "error": "Error de base de datos"}), 500

    @app.route("/plantas/<int:plant_id>", methods=["PUT"])
    def actualizar_planta(plant_id):
        try:
            with get_db(app.config["DB_PATH"]) as conn:
                row = conn.execute(
                    "SELECT * FROM plantas WHERE id = ?", (plant_id,)
                ).fetchone()

            if not row:
                log_event("WARNING", "NOT_FOUND", "Planta inexistente al actualizar", id=plant_id)
                return jsonify({"success": False, "error": "Planta no encontrada"}), 404

            antes = row_to_dict(row)
            data = request.get_json(force=True, silent=True) or {}
            merged = {**antes, **data}
            parsed, error = parse_plant_payload(merged)
            if error:
                log_event("WARNING", "VALIDATION", "Rechazo en actualizacion", reason=error)
                return jsonify({"success": False, "error": error}), 400

            with get_db(app.config["DB_PATH"]) as conn:
                conn.execute(
                    """
                    UPDATE plantas
                    SET nombre = ?, tipo = ?, frecuencia_riego = ?,
                        luz_requerida = ?, descripcion = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        parsed["nombre"],
                        parsed["tipo"],
                        parsed["frecuencia_riego"],
                        parsed["luz_requerida"],
                        parsed["descripcion"],
                        now_iso(),
                        plant_id,
                    ),
                )
                conn.commit()
                despues = row_to_dict(
                    conn.execute(
                        "SELECT * FROM plantas WHERE id = ?", (plant_id,)
                    ).fetchone()
                )

            log_event("INFO", "UPDATE", "Planta actualizada", id=plant_id)
            send_event(
                app.config,
                "UPDATE",
                "Planta actualizada",
                f"Se actualizaron los datos de la planta {despues['nombre']}",
                {"antes": antes, "despues": despues},
            )
            return jsonify({"success": True, "data": despues})
        except sqlite3.Error as exc:
            log_event("ERROR", "DB_ERROR", "Fallo al actualizar planta", error=str(exc))
            return jsonify({"success": False, "error": "Error de base de datos"}), 500

    @app.route("/plantas/<int:plant_id>", methods=["DELETE"])
    def eliminar_planta(plant_id):
        try:
            with get_db(app.config["DB_PATH"]) as conn:
                row = conn.execute(
                    "SELECT * FROM plantas WHERE id = ?", (plant_id,)
                ).fetchone()

            if not row:
                log_event("WARNING", "NOT_FOUND", "Planta inexistente al eliminar", id=plant_id)
                return jsonify({"success": False, "error": "Planta no encontrada"}), 404

            planta = row_to_dict(row)
            with get_db(app.config["DB_PATH"]) as conn:
                conn.execute("DELETE FROM plantas WHERE id = ?", (plant_id,))
                conn.commit()

            log_event("INFO", "DELETE", "Planta eliminada", id=plant_id, nombre=planta["nombre"])
            send_event(
                app.config,
                "DELETE",
                "Planta eliminada del catalogo",
                f"Se elimino la planta {planta['nombre']}",
                planta,
            )
            return jsonify(
                {"success": True, "message": f"Planta {planta['nombre']} eliminada"}
            )
        except sqlite3.Error as exc:
            log_event("ERROR", "DB_ERROR", "Fallo al eliminar planta", error=str(exc))
            return jsonify({"success": False, "error": "Error de base de datos"}), 500


def _register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"success": False, "error": "Ruta no encontrada"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"success": False, "error": "Metodo no permitido"}), 405

    @app.errorhandler(500)
    def internal_error(error):
        log_event("ERROR", "SERVER_ERROR", "Error interno no controlado", error=str(error))
        return jsonify({"success": False, "error": "Error interno del servidor"}), 500


if __name__ == "__main__":
    app = create_app()
    cfg = app.config
    log_event(
        "INFO",
        "STARTUP",
        "CRUD Catalogo de Plantas de Interior iniciado",
        url=f"http://localhost:{cfg['PORT']}",
        docs=f"http://localhost:{cfg['PORT']}/docs",
        event_manager=cfg["EVENT_MANAGER_URL"],
        require_api_key=cfg["REQUIRE_API_KEY"],
    )
    app.run(host="0.0.0.0", port=cfg["PORT"], debug=False)
