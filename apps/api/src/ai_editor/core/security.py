"""Security utilities."""

import secrets


def generate_id(prefix: str = "") -> str:
    """Generate a unique ID."""
    token = secrets.token_urlsafe(16)
    return f"{prefix}{token}" if prefix else token

