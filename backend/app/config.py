from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / "backend/.env", extra="ignore")
    database_path: Path = ROOT / "data/simulador.sqlite"
    llm_provider: Literal["mock"] = "mock"
    frontend_origin: str = "http://localhost:3000"
    student_portal_origin: str = "http://127.0.0.1:8010"
    practice_teacher_key: SecretStr | None = Field(None, min_length=32)
    llm_usd_to_brl: float = 5.60
    rate_limit_per_min: int = 60
    upload_rate_limit_per_min: int = 10
    # Latência sintética por chamada do provider mock; 0 responde na hora.
    mock_latency_ms: int = 0
    max_concurrent_agents: int = 8
    # Modelo do Whisper local para o relato falado (extra `audio`).
    transcriber_model: str = "small"

    @field_validator("student_portal_origin")
    @classmethod
    def secure_portal_origin(cls, value):
        url = urlsplit(value)
        local = url.hostname in {"localhost", "127.0.0.1", "::1"}
        if (
            not url.hostname
            or url.username is not None
            or url.password is not None
            or url.path not in ("", "/")
            or url.query
            or url.fragment
            or (url.scheme != "https" and not (local and url.scheme == "http"))
        ):
            raise ValueError("Use uma origem HTTPS (HTTP apenas em loopback).")
        return value.rstrip("/")
