from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[1]
CASOS = RAIZ / "data" / "casos"
BNCC = RAIZ / "data" / "bncc"


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")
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
    max_concurrency: int = 5
    llm_timeout_s: float = 60
    judge_timeout_s: float = 180
    # Retentativas por saída inválida (JSON, schema ou validação de domínio).
    llm_max_retries: int = 2
    # Espera antes de repetir uma chamada que falhou na API (o fallback espera um terço).
    llm_backoff_s: float = 1.5
    llm_budget_usd: float = 0.50
    # Soma de minutos_professor das micro-adaptações de uma aula.
    teto_minutos_professor: int = 20
    out_dir: Path = RAIZ / "out"
