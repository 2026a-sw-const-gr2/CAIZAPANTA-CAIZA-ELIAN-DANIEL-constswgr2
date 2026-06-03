"""
Validacion y sanitizacion del CRUD de Plantas de Interior.

Mantenimiento PREVENTIVO (programacion defensiva): se blindan las entradas antes
de que lleguen a la base de datos.
  - Control estricto de tipos y de valores nulos.
  - Limites de longitud por campo (anti desbordamiento).
  - Lista negra de patrones maliciosos (XSS y SQL injection).

La proteccion contra SQL injection se complementa con consultas parametrizadas en
la capa de datos; aqui se rechaza ademas cualquier carga sospechosa de forma
temprana con un mensaje claro.
"""

import re

# Limite de caracteres por campo.
FIELD_LIMITS = {
    "nombre": 100,
    "tipo": 50,
    "frecuencia_riego": 80,
    "luz_requerida": 80,
    "descripcion": 250,
}

REQUIRED_FIELDS = ["nombre", "tipo", "frecuencia_riego", "luz_requerida"]

# Patrones bloqueados: XSS basico y vectores comunes de SQL injection.
_BLOCKED_PATTERNS = [
    re.compile(r"<\s*script", re.IGNORECASE),
    re.compile(r"<\s*/\s*script\s*>", re.IGNORECASE),
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"on\w+\s*=", re.IGNORECASE),            # onerror=, onclick=, ...
    re.compile(r"<\s*iframe", re.IGNORECASE),
    re.compile(r"<\s*img[^>]*onerror", re.IGNORECASE),
    re.compile(r"\b(drop|delete|truncate|alter)\s+table\b", re.IGNORECASE),
    re.compile(r"\bunion\s+select\b", re.IGNORECASE),
    re.compile(r"\binsert\s+into\b", re.IGNORECASE),
    re.compile(r"(--|;--|/\*|\*/)"),                     # comentarios SQL
    re.compile(r"\bor\s+1\s*=\s*1\b", re.IGNORECASE),
]


def has_blocked_content(value):
    """Devuelve True si el texto contiene un patron malicioso conocido."""
    if not isinstance(value, str):
        return False
    return any(pattern.search(value) for pattern in _BLOCKED_PATTERNS)


def validate_text(data, field, max_length, required=True):
    """Valida un campo de texto: tipo, obligatoriedad, longitud y sanitizacion.

    Returns:
        (valor_limpio, None) si es valido, o (None, mensaje_error) si falla.
    """
    value = data.get(field)

    if value is None:
        if required:
            return None, f"{field} es obligatorio"
        return "", None

    if not isinstance(value, str):
        return None, f"{field} debe ser texto"

    value = value.strip()
    if required and not value:
        return None, f"{field} es obligatorio"

    if len(value) > max_length:
        return None, f"{field} no puede superar {max_length} caracteres"

    if has_blocked_content(value):
        return None, f"{field} contiene contenido no permitido"

    return value, None


def parse_plant_payload(data):
    """Valida el cuerpo completo de una planta.

    Returns:
        (dict_limpio, None) si es valido, o (None, mensaje_error) si falla.
    """
    if not isinstance(data, dict):
        return None, "El cuerpo debe ser un objeto JSON valido"

    parsed = {}
    for field in REQUIRED_FIELDS:
        parsed[field], error = validate_text(data, field, FIELD_LIMITS[field], required=True)
        if error:
            return None, error

    parsed["descripcion"], error = validate_text(
        data, "descripcion", FIELD_LIMITS["descripcion"], required=False
    )
    if error:
        return None, error

    return parsed, None
