from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / "backend/.env", extra="ignore")
    database_path: Path = ROOT / "data/simulador.sqlite"
    llm_provider: Literal["mock"] = "mock"
    frontend_origin: str = "http://localhost:3000"
    llm_usd_to_brl: float = 5.60
    rate_limit_per_min: int = 60
    upload_rate_limit_per_min: int = 10
    # Custo do PBKDF2 das contas; a suíte usa um valor baixo para não pesar.
    password_iterations: int = 600_000
    session_ttl_days: int = 30
    # Latência sintética por chamada do provider mock; 0 responde na hora.
    mock_latency_ms: int = 0
    max_concurrent_agents: int = 8
    # Modelo do Whisper local para o relato falado (extra `audio`).
    transcriber_model: str = "small"
