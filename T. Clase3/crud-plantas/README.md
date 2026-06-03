# Catalogo de Plantas de Interior - CRUD EPN FIS

**Examen Practico:** Mantenimiento de Software
**Tema:** Catalogo de Plantas de Interior (Hogar)
**Stack:** Python 3 + Flask + SQLite
**Integracion:** EPN Event Manager Hub por `POST /events`
**Seguridad:** API-Key obligatoria `X-FIS-EPN-KEY`

Este CRUD fue instrumentado para ser **robusto, observable y seguro** segun los
requisitos del examen: pruebas unitarias, logs estructurados de auditoria y
documentacion estandarizada.

## Instalacion y ejecucion

```bash
cd "T. Clase3/crud-plantas"
pip install -r requirements.txt
cp .env.example .env          # ajustar puerto / API-Key si se desea
python crud_plantas.py
```

Disponible en:

- Interfaz web: `http://localhost:4000`
- Documentacion Swagger: `http://localhost:4000/docs`
- Health check (publico): `http://localhost:4000/health`

Para la integracion completa, levantar tambien el hub:

```bash
cd ../epn-event-manager
npm install
npm run start:dev
```

## Configuracion externa (.env)

| Variable | Default | Descripcion |
| --- | --- | --- |
| `PORT` | 4000 | Puerto del CRUD |
| `DB_PATH` | plantas.db | Ruta del SQLite |
| `EVENT_MANAGER_URL` | http://localhost:3000 | URL del hub |
| `API_KEY_HEADER` | X-FIS-EPN-KEY | Cabecera de seguridad |
| `FIS_EPN_API_KEY` | fis-epn-2026 | Clave esperada |
| `REQUIRE_API_KEY` | true | Exigir API-Key en la API |
| `LOG_FILE_PATH` | logs/audit.log | Archivo de auditoria |
| `LOG_LEVEL` | INFO | Nivel minimo de log |
| `SEND_EVENTS` | true | Enviar eventos al hub |

## Seguridad por API-Key

Todos los endpoints de datos exigen la cabecera `X-FIS-EPN-KEY`. Las rutas
publicas son `/`, `/health`, `/openapi.json` y `/docs`.

```bash
# Sin clave -> 401 Unauthorized
curl -i http://localhost:4000/plantas

# Con clave -> 200 OK
curl http://localhost:4000/plantas -H "X-FIS-EPN-KEY: fis-epn-2026"
```

## Entidad: Planta de Interior

| Campo | Tipo | Requerido | Limite |
| --- | --- | --- | --- |
| `id` | int | auto | - |
| `nombre` | string | si | 100 |
| `tipo` | string | si | 50 |
| `frecuencia_riego` | string | si | 80 |
| `luz_requerida` | string | si | 80 |
| `descripcion` | string | no | 250 |
| `created_at` | ISO date | auto | - |
| `updated_at` | ISO date | auto | - |

## Endpoints

| Metodo | Ruta | Evento al hub | Descripcion |
| --- | --- | --- | --- |
| GET | `/plantas` | QUERY | Listar todas |
| GET | `/plantas/<id>` | QUERY | Obtener una |
| POST | `/plantas` | CREATE | Crear |
| PUT | `/plantas/<id>` | UPDATE | Actualizar |
| DELETE | `/plantas/<id>` | DELETE | Eliminar |
| GET | `/health` | - | Estado (publico) |
| GET | `/docs` | - | Swagger UI (publico) |

### Ejemplo: crear planta

```bash
curl -X POST http://localhost:4000/plantas \
  -H "X-FIS-EPN-KEY: fis-epn-2026" \
  -H "Content-Type: application/json" \
  -d '{"nombre":"Pothos Dorado","tipo":"Tropical","frecuencia_riego":"Cada 7 dias","luz_requerida":"Luz indirecta","descripcion":"Ideal para interiores"}'
```

## Logs estructurados de auditoria

Cada operacion se registra con Loguru en consola y en `logs/audit.log` (JSON, una
linea por evento) con niveles INFO / WARNING / ERROR y timestamp ISO 8601.

```bash
tail -f logs/audit.log
```

## Pruebas unitarias

```bash
pip install -r requirements.txt
pytest -v
```

Cubren: seguridad por API-Key, validacion de campos, sanitizacion anti XSS/SQLi,
ciclo CRUD completo, integridad de IDs y respuestas 404.

## Documentacion de la API

- **Swagger / OpenAPI:** `http://localhost:4000/docs` (spec en `docs/openapi.json`)
- **Coleccion Postman:** `postman/crud-plantas.postman_collection.json`

## Verificar integracion con el hub

```bash
curl http://localhost:3000/events/source/crud-plantas
curl http://localhost:3000/events/entity/plant
curl http://localhost:3000/stats
```
