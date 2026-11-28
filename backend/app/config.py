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
