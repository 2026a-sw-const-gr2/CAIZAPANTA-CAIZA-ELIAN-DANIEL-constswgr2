# Guia de sustentacion - Examen Practico de Mantenimiento

**Estudiante:** Elian Caizapanta
**CRUD:** Catalogo de Plantas de Interior (Hogar) - Python + Flask + SQLite

El examen exige demostrar que el CRUD es **robusto, observable y seguro**, con tres
pilares obligatorios: pruebas unitarias, logs estructurados de auditoria y
documentacion estandarizada. La instrumentacion completa esta en
`crud-plantas/CAMBIOS_APLICADOS.md`.

## Como ejecutar

Abrir dos terminales en la carpeta `T. Clase3`.

Terminal 1 - Event Manager (hub):

```bash
cd epn-event-manager
npm install
npm run start:dev
```

Terminal 2 - CRUD de Plantas:

```bash
cd crud-plantas
pip install -r requirements.txt
cp .env.example .env
python crud_plantas.py
```

Enlaces:

```text
http://localhost:4000        # Interfaz web del CRUD
http://localhost:4000/docs   # Documentacion Swagger
http://localhost:4000/health # Health (publico)
```

## Demo de "prueba de vida"

1. **Pruebas unitarias:** en `crud-plantas` correr `pytest -v` -> 15 passed.
2. **CRUD funcional:** en la web crear, listar, editar y eliminar una planta.
3. **Seguridad (API-Key):**
   ```bash
   curl -i http://localhost:4000/plantas                               # 401 sin clave
   curl http://localhost:4000/plantas -H "X-FIS-EPN-KEY: fis-epn-2026" # 200 con clave
   ```
4. **Respuesta a entrada invalida (400):**
   ```bash
   curl -X POST http://localhost:4000/plantas -H "X-FIS-EPN-KEY: fis-epn-2026" \
     -H "Content-Type: application/json" \
     -d '{"nombre":"<script>alert(1)</script>","tipo":"T","frecuencia_riego":"x","luz_requerida":"y"}'
   ```
5. **Logs de auditoria:** `tail -f logs/audit.log` (JSON con niveles y timestamp ISO 8601).
6. **Integracion con el hub:**
   ```text
   http://localhost:3000/events/source/crud-plantas
   http://localhost:3000/events/entity/plant
   http://localhost:3000/stats
   ```

## Speech corto

Buenas tardes. Mi proyecto es un Catalogo de Plantas de Interior construido en
Python con Flask y SQLite, integrado al EPN Event Manager por `POST /events`. Para
el examen lo instrumente para que sea robusto, observable y seguro, aplicando los
cuatro tipos de mantenimiento sobre mi propio CRUD.

**Correctivo:** reemplace los `print()` por logs estructurados con Loguru. Cada
operacion se registra en consola y en `logs/audit.log` en formato JSON, con niveles
INFO/WARNING/ERROR y timestamp ISO 8601, lo que da trazabilidad y auditoria.

**Adaptativo:** adapte el sistema a una nueva regla institucional: la API solo se
consume con la clave `X-FIS-EPN-KEY`; sin ella responde 401. Ademas externalice la
configuracion (puerto, base de datos, URL del hub y clave) a un archivo `.env`.

**Perfectivo:** agregue una suite de 15 pruebas con PyTest y documentacion
estandarizada con OpenAPI/Swagger en `/docs` mas una coleccion Postman. Esto mejora
la mantenibilidad y facilita la revision tecnica sin cambiar el comportamiento.

**Preventivo:** reforce la programacion defensiva con sanitizacion anti XSS y SQL
injection, limites de longitud, consultas parametrizadas y manejo de errores
granular con respuestas 400/401/404/500 uniformes.

Asi cumplo los cuatro tipos: correctivo arregla una debilidad de trazabilidad,
adaptativo responde a una nueva regla externa, perfectivo agrega valor de
mantenibilidad y preventivo reduce riesgos futuros.

## Si solo se ve la terminal

La terminal demuestra que el servidor corre y muestra los logs estructurados en
vivo. Para la parte visual, abrir `http://localhost:4000` (operar el CRUD) y
`http://localhost:4000/docs` (documentacion interactiva). El archivo
`logs/audit.log` queda como evidencia de auditoria con marcas de tiempo.
