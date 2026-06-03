"""
Suite de pruebas unitarias del CRUD de Plantas de Interior (Mantenimiento PERFECTIVO).

Valida las reglas de negocio principales del flujo CRUD:
  - Seguridad por API-Key (401 sin cabecera valida).
  - Validacion de campos obligatorios y limites de longitud.
  - Sanitizacion anti XSS / SQL injection.
  - Ciclo CRUD completo: crear, listar, consultar, actualizar, eliminar.
  - Integridad: planta inexistente devuelve 404 y no se duplican IDs.

Ejecutar:
    cd "T. Clase3/crud-plantas"
    pip install -r requirements.txt
    pytest -v
"""

import os
import tempfile

import pytest

from crud_plantas import create_app
from security import has_blocked_content, parse_plant_payload

API_KEY = "test-key-123"
HEADER = "X-FIS-EPN-KEY"

PLANTA_VALIDA = {
    "nombre": "Pothos Dorado",
    "tipo": "Tropical",
    "frecuencia_riego": "Cada 7 dias",
    "luz_requerida": "Luz indirecta",
    "descripcion": "Ideal para interiores",
}


@pytest.fixture()
def client():
    """Cliente Flask con base de datos temporal y eventos al hub deshabilitados."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    log_dir = tempfile.mkdtemp()

    app = create_app(
        {
            "DB_PATH": db_path,
            "FIS_EPN_API_KEY": API_KEY,
            "REQUIRE_API_KEY": True,
            "SEND_EVENTS": False,
            "LOG_FILE_PATH": os.path.join(log_dir, "audit.log"),
        }
    )
    app.testing = True

    with app.test_client() as test_client:
        yield test_client

    os.remove(db_path)


def auth(extra=None):
    headers = {HEADER: API_KEY}
    if extra:
        headers.update(extra)
    return headers


# --- Seguridad por API-Key -------------------------------------------------

def test_listar_sin_api_key_devuelve_401(client):
    response = client.get("/plantas")
    assert response.status_code == 401
    assert response.get_json()["success"] is False


def test_listar_con_api_key_invalida_devuelve_401(client):
    response = client.get("/plantas", headers={HEADER: "clave-incorrecta"})
    assert response.status_code == 401


def test_health_es_publico_sin_api_key(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "UP"


# --- Validacion y sanitizacion --------------------------------------------

def test_crear_sin_campos_obligatorios_devuelve_400(client):
    response = client.post("/plantas", json={"nombre": "Solo nombre"}, headers=auth())
    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_crear_con_nombre_demasiado_largo_devuelve_400(client):
    payload = {**PLANTA_VALIDA, "nombre": "x" * 101}
    response = client.post("/plantas", json=payload, headers=auth())
    assert response.status_code == 400


def test_crear_con_xss_es_rechazado(client):
    payload = {**PLANTA_VALIDA, "nombre": "<script>alert(1)</script>"}
    response = client.post("/plantas", json=payload, headers=auth())
    assert response.status_code == 400
    assert "no permitido" in response.get_json()["error"]


def test_crear_con_sql_injection_es_rechazado(client):
    payload = {**PLANTA_VALIDA, "tipo": "Tropical'; DROP TABLE plantas;--"}
    response = client.post("/plantas", json=payload, headers=auth())
    assert response.status_code == 400


def test_has_blocked_content_detecta_patrones():
    assert has_blocked_content("<script>x</script>") is True
    assert has_blocked_content("1 UNION SELECT password FROM users") is True
    assert has_blocked_content("Planta normal de interior") is False


def test_parse_plant_payload_rechaza_tipo_no_dict():
    parsed, error = parse_plant_payload("no soy un dict")
    assert parsed is None
    assert error is not None


# --- Ciclo CRUD completo ---------------------------------------------------

def test_ciclo_crud_completo(client):
    # CREATE
    creado = client.post("/plantas", json=PLANTA_VALIDA, headers=auth())
    assert creado.status_code == 201
    data = creado.get_json()["data"]
    plant_id = data["id"]
    assert data["nombre"] == PLANTA_VALIDA["nombre"]
    assert data["created_at"].endswith("Z")  # timestamp ISO 8601 UTC

    # READ ALL
    listado = client.get("/plantas", headers=auth())
    assert listado.status_code == 200
    assert listado.get_json()["total"] == 1

    # READ ONE
    uno = client.get(f"/plantas/{plant_id}", headers=auth())
    assert uno.status_code == 200
    assert uno.get_json()["data"]["id"] == plant_id

    # UPDATE
    actualizado = client.put(
        f"/plantas/{plant_id}",
        json={"frecuencia_riego": "Cada 10 dias"},
        headers=auth(),
    )
    assert actualizado.status_code == 200
    assert actualizado.get_json()["data"]["frecuencia_riego"] == "Cada 10 dias"

    # DELETE
    eliminado = client.delete(f"/plantas/{plant_id}", headers=auth())
    assert eliminado.status_code == 200

    # Confirmar que ya no existe
    vacio = client.get("/plantas", headers=auth())
    assert vacio.get_json()["total"] == 0


def test_consultar_planta_inexistente_devuelve_404(client):
    response = client.get("/plantas/9999", headers=auth())
    assert response.status_code == 404


def test_actualizar_planta_inexistente_devuelve_404(client):
    response = client.put("/plantas/9999", json={"nombre": "X"}, headers=auth())
    assert response.status_code == 404


def test_eliminar_planta_inexistente_devuelve_404(client):
    response = client.delete("/plantas/9999", headers=auth())
    assert response.status_code == 404


def test_ids_no_se_duplican(client):
    primera = client.post("/plantas", json=PLANTA_VALIDA, headers=auth())
    segunda = client.post("/plantas", json=PLANTA_VALIDA, headers=auth())
    id1 = primera.get_json()["data"]["id"]
    id2 = segunda.get_json()["data"]["id"]
    assert id1 != id2


# --- Rutas no encontradas --------------------------------------------------

def test_ruta_inexistente_devuelve_404_json(client):
    response = client.get("/ruta-que-no-existe", headers=auth())
    assert response.status_code == 404
    assert response.get_json()["success"] is False
