from __future__ import annotations

from typing import Any

from .config_loader import load_capabilities


def capability_enabled(name: str) -> bool:
    config = load_capabilities()
    capability = config.get("capabilities", {}).get(name, {})
    return bool(capability.get("enabled", False))


def list_capabilities() -> dict[str, Any]:
    return load_capabilities().get("capabilities", {})
