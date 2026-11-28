"""Cliente LLM para o DeepSeek via OpenRouter, com validação estruturada, retry e Privacy Gate."""

import asyncio
import base64
import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template
from time import perf_counter
from typing import TypeVar

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.observability.metrics import metrics
from app.privacy_gate.anonymizer import ensure_safe

from .schemas import ChamadaLLM

T = TypeVar("T", bound=BaseModel)
PROMPTS = Path(__file__).parent / "prompts"


class FalhaLLM(Exception):
    pass


class SaidaInvalida(FalhaLLM):
    def __init__(self, papel: str, erros: list[str]):
        super().__init__(
            f"{papel}: saída inválida após retentativas: {'; '.join(erros)[:600]}"
        )
        self.erros = erros


class OrcamentoEsgotado(FalhaLLM):
    pass


class _RespostaVazia(Exception):
    pass


@dataclass
class ImagemMemoria:
    mime_type: str
    dados: bytes


@dataclass
class Bruto:
    texto: str
    modelo: str
    tokens_entrada: int = 0
    tokens_saida: int = 0
    tokens_raciocinio: int = 0
    custo_usd: float = 0.0
    truncado: bool = False


def carregar_prompt(nome: str, **valores) -> str:
    texto = (PROMPTS / f"{nome}.md").read_text(encoding="utf-8")
    if texto.startswith("---"):
        texto = texto.split("---", 2)[2]
    return Template(texto.strip()).substitute(**valores)


def bloco(tag: str, conteudo) -> str:
    if isinstance(conteudo, BaseModel):
        conteudo = conteudo.model_dump_json(exclude_none=True)
    elif not isinstance(conteudo, str):
        conteudo = json.dumps(
            conteudo,
            ensure_ascii=False,
            default=lambda o: (
                o.model_dump(mode="json") if isinstance(o, BaseModel) else str(o)
            ),
        )
    return f"<{tag}>\n{conteudo}\n</{tag}>"


def extrair_json(texto: str) -> dict:
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fim < inicio:
        raise ValueError("a resposta não contém um objeto JSON")
    return json.loads(texto[inicio : fim + 1])


def _erros_pydantic(e: ValidationError) -> list[str]:
    return [
        f"{'.'.join(map(str, err['loc'])) or 'raiz'}: {err['msg']}"
        for err in e.errors()[:12]
    ]


def _parte_imagem(img: ImagemMemoria) -> dict:
    b64 = base64.b64encode(img.dados).decode("ascii")
    return {
        "type": "image_url",
        "image_url": {"url": f"data:{img.mime_type};base64,{b64}"},
    }


class DeepSeekClient:
    """Cliente assíncrono único do motor agêntico (DeepSeek em todos os papéis)."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.chamadas: list[ChamadaLLM] = []
        self.t0 = perf_counter()
        self._semaforo = asyncio.Semaphore(settings.max_concurrent_agents)
        headers = {"X-Title": "Simulador Sala de Aula - Hacka UFPB"}
        self._cliente = AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key or "sem-chave",
            max_retries=0,
            default_headers=headers,
        )
        self._cliente_fallback = AsyncOpenAI(
            base_url=settings.fallback_base_url or settings.llm_base_url,
            api_key=settings.fallback_api_key or settings.llm_api_key or "sem-chave",
            max_retries=0,
            default_headers=headers,
        )

    @property
    def custo_total_usd(self) -> float:
        return round(sum(c.custo_usd for c in self.chamadas), 6)

    def agora_ms(self) -> float:
        return round((perf_counter() - self.t0) * 1000, 1)

    async def gerar(
        self,
        schema: type[T],
        *,
        papel: str,
        sistema: str,
        usuario: str,
        modelo: str | None = None,
        imagens: Sequence[ImagemMemoria] = (),
        temperatura: float = 0.2,
        raciocinio: str | None = None,
        max_tokens: int = 4500,
        timeout: float | None = None,
        validar: Callable[[T], list[str]] | None = None,
        max_retries: int | None = None,
    ) -> T:
        alvo = modelo or self.settings.fast_model
        inicio = self.agora_ms()
        registro = ChamadaLLM(papel=papel, modelo=alvo, inicio_ms=inicio, fim_ms=inicio)
        try:
            if not self.settings.llm_api_key:
                raise FalhaLLM(
                    "Chave da API OpenRouter (LLM_API_KEY) não configurada no backend."
                )
            if self.custo_total_usd >= self.settings.llm_budget_usd:
                raise OrcamentoEsgotado(
                    f"Teto de US$ {self.settings.llm_budget_usd:.2f} por execução atingido."
                )
            ensure_safe(sistema)
            ensure_safe(usuario)
            regras = (
                "\n\nResponda APENAS com um objeto JSON válido, sem markdown, seguindo este JSON Schema:\n"
                + json.dumps(
                    schema.model_json_schema(),
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
            )
            conteudo: str | list[dict] = (
                [
                    {"type": "text", "text": usuario},
                    *(_parte_imagem(i) for i in imagens),
                ]
                if imagens
                else usuario
            )
            mensagens = [
                {"role": "system", "content": sistema + regras},
                {"role": "user", "content": conteudo},
            ]
            tentativas = 1 + (
                self.settings.llm_max_retries if max_retries is None else max_retries
            )
            erros: list[str] = []
            for tentativa in range(tentativas):
                registro.tentativas = tentativa + 1
                bruto = await self._com_fallback(
                    papel,
                    alvo,
                    mensagens,
                    temperatura,
                    raciocinio,
                    max_tokens,
                    timeout or self.settings.llm_timeout_s,
                    registro,
                )
                try:
                    if bruto.truncado:
                        raise ValueError(
                            "a resposta foi cortada por tamanho; seja mais conciso"
                        )
                    objeto = schema.model_validate(extrair_json(bruto.texto))
                    ensure_safe(objeto.model_dump_json())
                    erros = validar(objeto) if validar else []
                except ValidationError as e:
                    erros = _erros_pydantic(e)
                except ValueError as e:
                    erros = [str(e)]
                if not erros:
                    return objeto
                mensagens += [
                    {"role": "assistant", "content": bruto.texto or "(vazio)"},
                    {
                        "role": "user",
                        "content": "Sua resposta não passou na validação:\n- "
                        + "\n- ".join(erros)
                        + "\nCorrija apenas o necessário e devolva o JSON completo.",
                    },
                ]
            raise SaidaInvalida(papel, erros)
        except Exception as e:
            registro.erro = f"{type(e).__name__}: {e}"[:300]
            raise
        finally:
            registro.fim_ms = self.agora_ms()
            self.chamadas.append(registro)
            metrics.inc("llm_call_total", {"tier": "deepseek"})
            metrics.observe(
                "llm_call_latency_ms",
                registro.fim_ms - registro.inicio_ms,
                {"tier": "deepseek"},
            )
            metrics.inc(
                "llm_tokens_total",
                {"tier": "deepseek"},
                registro.tokens_entrada + registro.tokens_saida,
            )
            metrics.inc("llm_cost_usd_total", value=registro.custo_usd)

    async def _com_fallback(
        self,
        papel: str,
        modelo: str,
        mensagens: list[dict],
        temperatura: float,
        raciocinio: str | None,
        max_tokens: int,
        timeout: float,
        registro: ChamadaLLM,
    ) -> Bruto:
        espera = self.settings.llm_backoff_s
        rotas = [(self._cliente, modelo, 0.0), (self._cliente, modelo, espera)]
        if self.settings.fallback_model and self.settings.fallback_model != modelo:
            rotas.append(
                (self._cliente_fallback, self.settings.fallback_model, espera / 3)
            )
        ultimo: Exception | None = None
        for cliente, alvo, pausa in rotas:
            if pausa:
                await asyncio.sleep(pausa)
            try:
                bruto = await self._completar(
                    papel,
                    cliente,
                    alvo,
                    mensagens,
                    temperatura,
                    raciocinio,
                    max_tokens,
                    timeout,
                )
            except (
                APITimeoutError,
                APIConnectionError,
                TimeoutError,
                _RespostaVazia,
            ) as e:
                ultimo = e
                continue
            except APIStatusError as e:
                if e.status_code not in (408, 429) and e.status_code < 500:
                    raise FalhaLLM(
                        f"{papel}: erro {e.status_code} da API: {str(e)[:280]}"
                    ) from e
                ultimo = e
                continue
            registro.fallback = registro.fallback or alvo != modelo
            registro.modelo = alvo
            registro.tokens_entrada += bruto.tokens_entrada
            registro.tokens_saida += bruto.tokens_saida
            registro.tokens_raciocinio += bruto.tokens_raciocinio
            registro.custo_usd = round(registro.custo_usd + bruto.custo_usd, 6)
            return bruto
        raise FalhaLLM(
            f"{papel}: API indisponível após retentativa e fallback ({type(ultimo).__name__}: {ultimo})"
        )

    async def _completar(
        self,
        papel: str,
        cliente: AsyncOpenAI,
        modelo: str,
        mensagens: list[dict],
        temperatura: float,
        raciocinio: str | None,
        max_tokens: int,
        timeout: float,
    ) -> Bruto:
        corpo = {
            "reasoning": {"enabled": True, "effort": raciocinio}
            if raciocinio
            else {"enabled": False}
        }
        async with self._semaforo:
            resp = await asyncio.wait_for(
                cliente.chat.completions.create(
                    model=modelo,
                    messages=mensagens,
                    temperature=temperatura,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                    extra_body=corpo,
                    timeout=timeout,
                ),
                timeout + 5,
            )
        if not resp.choices:
            raise _RespostaVazia(f"resposta sem choices: {getattr(resp, 'error', '')}")
        uso = resp.usage
        detalhes = getattr(uso, "completion_tokens_details", None)
        extra = (getattr(uso, "model_extra", None) or {}) if uso else {}
        return Bruto(
            texto=resp.choices[0].message.content or "",
            modelo=modelo,
            tokens_entrada=getattr(uso, "prompt_tokens", 0) or 0,
            tokens_saida=getattr(uso, "completion_tokens", 0) or 0,
            tokens_raciocinio=getattr(detalhes, "reasoning_tokens", 0) or 0,
            custo_usd=float(extra.get("cost") or 0.0),
            truncado=resp.choices[0].finish_reason == "length",
        )
