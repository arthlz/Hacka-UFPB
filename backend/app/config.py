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
    # Latência sintética por chamada do provider mock; 0 responde na hora.
    mock_latency_ms: int = 0
    max_concurrent_agents: int = 8
    # Motor agêntico DeepSeek (OpenRouter) em todos os contextos.
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_api_key: str = ""
    fast_model: str = "deepseek/deepseek-v4.1-flash-1017"
    vision_model: str = "deepseek/deepseek-v4.1-flash-1017"
    judge_model: str = "deepseek/deepseek-v4.1-flash-1017"
    judge_reasoning: bool = True
    judge_reasoning_effort: str = "medium"
    fallback_model: str = "deepseek/deepseek-v4.1-flash"
    fallback_base_url: str = ""
    fallback_api_key: str = ""
    llm_timeout_s: float = 60.0
    judge_timeout_s: float = 180.0
    llm_max_retries: int = 2
    llm_backoff_s: float = 1.5
    llm_budget_usd: float = 0.50
    teto_minutos_professor: int = 20
