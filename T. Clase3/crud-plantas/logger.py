"""
Logs estructurados de auditoria para el CRUD de Plantas de Interior.

Mantenimiento CORRECTIVO (instrumentacion): se reemplazan los ``print()`` por un
logger profesional (Loguru) con:
  - Niveles formales INFO / WARNING / ERROR.
  - Timestamp ISO 8601 UTC en cada entrada.
  - Salida simultanea a consola (legible) y a archivo JSON (logs/audit.log).

Cada operacion CRUD y cada decision de seguridad queda trazada, de modo que la
"prueba de vida" puede mostrar el archivo de auditoria con marcas de tiempo.
"""

import os
import sys
from datetime import datetime, timezone

from loguru import logger


def _iso_now():
    """Timestamp ISO 8601 en UTC con milisegundos y sufijo Z."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def setup_logger(log_file_path, level="INFO"):
    """Configura los sumideros de Loguru (consola + archivo JSON rotado)."""
    logger.remove()

    # Consola: formato legible para la demostracion en vivo.
    logger.add(
        sys.stdout,
        level=level,
        colorize=True,
        format=(
            "<green>{extra[timestamp]}</green> | <level>{level: <8}</level> | "
            "<cyan>{extra[action]}</cyan> | {message}"
        ),
        filter=_ensure_extra,
        backtrace=False,
        diagnose=False,
    )

    # Archivo: JSON estructurado (una linea por evento) con rotacion y retencion.
    os.makedirs(os.path.dirname(log_file_path) or ".", exist_ok=True)
    logger.add(
        log_file_path,
        level=level,
        serialize=True,
        rotation="1 MB",
        retention="7 days",
        enqueue=True,
        filter=_ensure_extra,
    )

    return logger


def _ensure_extra(record):
    """Garantiza que ``timestamp`` y ``action`` existan siempre en el registro."""
    record["extra"].setdefault("timestamp", _iso_now())
    record["extra"].setdefault("action", "GENERAL")
    return True


def log_event(level, action, message, **fields):
    """Registra un evento de auditoria estructurado.

    Args:
        level: INFO, WARNING o ERROR.
        action: codigo de la accion (CREATE, UPDATE, AUTH_DENIED, ...).
        message: descripcion legible.
        **fields: campos adicionales (id, ip, count, error, ...).
    """
    logger.bind(action=action, timestamp=_iso_now(), **fields).log(level, message)
