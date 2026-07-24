from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT_DIR / "config"
PROMPTS_DIR = ROOT_DIR / "prompts"


def load_env_file(path: Path | None = None) -> None:
    env_path = path or ROOT_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def save_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        yaml.safe_dump(data, file, allow_unicode=True, sort_keys=False)


def load_child_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "child.yaml")


def save_child_config(data: dict[str, Any]) -> None:
    save_yaml(CONFIG_DIR / "child.yaml", data)


def load_policies() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "policies.yaml")


def load_modes() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "modes.yaml")


def load_model_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "model.yaml")


def load_capabilities() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "capabilities.yaml")


def load_prompt(name: str, language: str = "zh-CN") -> str:
    suffix = ".en.md" if language.lower().startswith("en") else ".md"
    prompt_path = PROMPTS_DIR / f"{name}{suffix}"
    if not prompt_path.exists():
        prompt_path = PROMPTS_DIR / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8").strip()
