"""DTOs públicos de Hub Connect; el callback no es una afirmación del teléfono."""

CONNECTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "status",
        "connected",
        "ready_for_sandbox_payments",
        "environment",
        "expires_at",
    ],
    "properties": {
        "status": {
            "type": "string",
            "enum": ["connected", "disconnected", "reconnect_required"],
        },
        "connected": {"type": "boolean"},
        "ready_for_sandbox_payments": {"type": "boolean"},
        "environment": {"type": "string", "enum": ["sandbox"]},
        "expires_at": {"type": "string", "format": "date-time", "nullable": True},
    },
}
AUTHORIZATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["browser_url", "expires_at"],
    "properties": {
        "browser_url": {
            "type": "string",
            "format": "uri",
            "maxLength": 2048,
            "description": "Handoff de un uso, mismo origen público del API; no guardar ni registrar.",
        },
        "expires_at": {"type": "string", "format": "date-time"},
    },
}


def envelope(data):
    return {
        "type": "object",
        "required": ["success", "data"],
        "additionalProperties": False,
        "properties": {"success": {"type": "boolean", "enum": [True]}, "data": data},
    }
