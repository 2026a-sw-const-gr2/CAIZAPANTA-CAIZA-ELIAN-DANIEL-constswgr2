"""
Configuracion externa del CRUD de Plantas de Interior.

Mantenimiento ADAPTATIVO: todas las variables criticas (puerto, rutas de base de
datos, URL del hub, API-Key) se leen desde variables de entorno / archivo .env y
ya no estan incrustadas en el codigo. Esto permite portar el CRUD entre los
servidores de la facultad sin tocar el fuente.
"""

import os

from dotenv import load_dotenv

# Carga el archivo .env si existe (no falla si no esta presente).
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _as_bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def build_config(overrides=None):
    """Construye la configuracion a partir del entorno con overrides opcionales.

    El parametro ``overrides`` permite a las pruebas inyectar una base de datos
    temporal y una API-Key conocida sin depender del entorno real.
    """
    config = {
        "PORT": int(os.getenv("PORT", "4000")),
        "DB_PATH": os.getenv("DB_PATH", os.path.join(BASE_DIR, "plantas.db")),
        "EVENT_MANAGER_URL": os.getenv("EVENT_MANAGER_URL", "http://localhost:3000"),
        "API_KEY_HEADER": os.getenv("API_KEY_HEADER", "X-FIS-EPN-KEY"),
        "FIS_EPN_API_KEY": os.getenv("FIS_EPN_API_KEY", "fis-epn-2026"),
        "REQUIRE_API_KEY": _as_bool("REQUIRE_API_KEY", True),
        "LOG_FILE_PATH": os.getenv("LOG_FILE_PATH", os.path.join(BASE_DIR, "logs", "audit.log")),
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
        "SEND_EVENTS": _as_bool("SEND_EVENTS", True),
    }

    if overrides:
        config.update(overrides)

    return config
