from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependência opcional
    load_dotenv = None

import yaml

if load_dotenv is not None:
    load_dotenv()  # carrega variáveis de ambiente de um eventual arquivo .env


def _ensure_sequence(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [str(value).strip()]


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        return os.path.expandvars(value)
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    if isinstance(value, dict):
        return {key: _expand_env(val) for key, val in value.items()}
    return value


@dataclass
class SearchCriteria:
    """Agrupa parâmetros de busca para uma determinada consulta."""

    query: str
    location: str
    easy_apply_only: Optional[bool] = None
    experience_levels: Sequence[str] = field(default_factory=list)
    job_types: Sequence[str] = field(default_factory=list)
    workplace_types: Sequence[str] = field(default_factory=list)
    distance_km: int = 25
    max_results: int = 75
    posted_within_days: Optional[int] = None

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "SearchCriteria":
        query = raw.get("query")
        if not query:
            keywords = _ensure_sequence(raw.get("keywords"))
            query = " ".join(keywords)
        location = raw.get("location")
        if not location:
            raise ValueError("Cada bloco em 'searches' precisa ter o campo 'location'.")
        return cls(
            query=query,
            location=location,
            easy_apply_only=raw.get("easy_apply_only"),
            experience_levels=_ensure_sequence(raw.get("experience_levels")),
            job_types=_ensure_sequence(raw.get("job_types")),
            workplace_types=_ensure_sequence(raw.get("workplace_types")),
            distance_km=int(raw.get("distance_km", 25)),
            max_results=int(raw.get("max_results", 75)),
            posted_within_days=raw.get("posted_within_days"),
        )


@dataclass
class BotConfig:
    email: str
    password: str
    phone_number: Optional[str] = None
    headless: bool = False
    easy_apply_only: bool = True
    max_applications: int = 15
    wait_between_actions: Tuple[float, float] = (2.5, 5.0)
    blacklist_companies: Sequence[str] = field(default_factory=list)
    searches: Sequence[SearchCriteria] = field(default_factory=list)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "BotConfig":
        email = raw.get("email") or os.getenv("LINKEDIN_EMAIL")
        password = raw.get("password") or os.getenv("LINKEDIN_PASSWORD")
        if not email or not password:
            raise ValueError(
                "Informe email e senha via arquivo de configuração, CLI ou variáveis "
                "LINKEDIN_EMAIL / LINKEDIN_PASSWORD."
            )

        search_entries = raw.get("searches") or []
        searches = [SearchCriteria.from_dict(entry) for entry in search_entries]
        if not searches:
            query = raw.get("query") or raw.get("keywords")
            location = raw.get("location")
            if query and location:
                searches = [
                    SearchCriteria(
                        query=" ".join(_ensure_sequence(query)),
                        location=location,
                        easy_apply_only=raw.get("easy_apply_only"),
                    )
                ]
            else:
                raise ValueError(
                    "Nenhuma busca configurada. Use 'searches' ou flags '--keyword/--location'."
                )

        wait_cfg = raw.get("wait_between_actions") or [2.5, 5.0]
        if not isinstance(wait_cfg, (list, tuple)) or len(wait_cfg) != 2:
            raise ValueError("O campo 'wait_between_actions' deve ser uma lista/tupla com 2 valores.")

        return cls(
            email=email,
            password=password,
            phone_number=raw.get("phone_number") or os.getenv("LINKEDIN_PHONE"),
            headless=bool(raw.get("headless", False)),
            easy_apply_only=bool(raw.get("easy_apply_only", True)),
            max_applications=int(raw.get("max_applications", 15)),
            wait_between_actions=(float(wait_cfg[0]), float(wait_cfg[1])),
            blacklist_companies=_ensure_sequence(raw.get("blacklist_companies")),
            searches=searches,
        )


def _read_config_file(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {path}")
    if path.suffix.lower() in (".yaml", ".yml"):
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    # tenta YAML por padrão
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return json.loads(path.read_text(encoding="utf-8"))


def load_config(config_path: Optional[str], overrides: Optional[Dict[str, Any]] = None) -> BotConfig:
    raw: Dict[str, Any] = {}
    if config_path:
        raw = _expand_env(_read_config_file(Path(config_path)))

    overrides = overrides or {}
    merged = {**raw, **{k: v for k, v in overrides.items() if v is not None}}

    if overrides.get("keywords"):
        merged.setdefault("searches", [])
        merged["searches"] = [
            {
                "keywords": overrides["keywords"],
                "location": overrides.get("location") or raw.get("location"),
                "easy_apply_only": merged.get("easy_apply_only"),
            }
        ]
    elif overrides.get("location") and not merged.get("searches"):
        merged["searches"] = [
            {
                "keywords": overrides.get("keywords") or raw.get("keywords"),
                "location": overrides["location"],
            }
        ]

    return BotConfig.from_dict(merged)


__all__ = ["BotConfig", "SearchCriteria", "load_config"]
