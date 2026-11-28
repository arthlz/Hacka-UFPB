"""Cliente LLM único (OpenRouter, compatível com o SDK `openai`).

Concentra o que o plano pede em §6: semáforo de concorrência, timeout, saída JSON validada por
Pydantic com até N retentativas reenviando o erro ao modelo, backoff e troca para o modelo de
fallback em erro de API, teto de gasto por execução, cache opcional e telemetria por chamada.
"""

import asyncio
import base64
import hashlib
import json
import mimetypes
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template
from time import perf_counter
from typing import TypeVar

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, ValidationError

from .config import Config
from .privacy import vazamentos
from .schemas import Chamada

T = TypeVar("T", bound=BaseModel)
PROMPTS = Path(__file__).parent / "prompts"


class FalhaLLM(Exception):
    pass


class SaidaInvalida(FalhaLLM):
    def __init__(self, papel: str, erros: list[str]):
        super().__init__(f"{papel}: saída inválida após retentativas: {'; '.join(erros)[:600]}")
        self.erros = erros


class OrcamentoEsgotado(FalhaLLM):
    pass


class FalhaForcada(FalhaLLM):
    pass


class VazamentoDados(Exception):
    pass


class _RespostaVazia(Exception):
    """A API respondeu sem `choices` (erro do provedor): tratada como falha transitória."""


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
    """Lê prompts/<nome>.md, descarta o cabeçalho e preenche os $campos."""
    texto = (PROMPTS / f"{nome}.md").read_text(encoding="utf-8")
    if texto.startswith("---"):
        texto = texto.split("---", 2)[2]
    return Template(texto.strip()).substitute(**valores)


def bloco(tag: str, conteudo) -> str:
    if isinstance(conteudo, BaseModel):
        conteudo = conteudo.model_dump_json(exclude_none=True)
    elif not isinstance(conteudo, str):
        conteudo = json.dumps(conteudo, ensure_ascii=False, default=lambda o: o.model_dump(mode="json"))
    return f"<{tag}>\n{conteudo}\n</{tag}>"


def extrair_json(texto: str) -> dict:
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fim < inicio:
        raise ValueError("a resposta não contém um objeto JSON")
    return json.loads(texto[inicio : fim + 1])


def _erros_pydantic(e: ValidationError) -> list[str]:
    return [f"{'.'.join(map(str, err['loc'])) or 'raiz'}: {err['msg']}" for err in e.errors()[:12]]


def _imagem(caminho: Path) -> dict:
    mime = mimetypes.guess_type(caminho.name)[0] or "image/png"
    dados = base64.b64encode(caminho.read_bytes()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{dados}"}}


class LLM:
    def __init__(self, cfg: Config, *, protegidos: Sequence[str] = (), forcar_falha: Sequence[str] = (),
                 usar_cache: bool = True):
        self.cfg = cfg
        self.protegidos = list(protegidos)
        self.forcar_falha = set(forcar_falha)
        self.usar_cache = usar_cache
        self.chamadas: list[Chamada] = []
        self.t0 = perf_counter()
        self._semaforo = asyncio.Semaphore(cfg.max_concurrency)
        cabecalhos = {"X-Title": "PEI Sandbox - Hacka UFPB"}
        self._cliente = AsyncOpenAI(base_url=cfg.llm_base_url, api_key=cfg.llm_api_key or "sem-chave",
                                    max_retries=0, default_headers=cabecalhos)
        self._cliente_fallback = AsyncOpenAI(
            base_url=cfg.fallback_base_url or cfg.llm_base_url,
            api_key=cfg.fallback_api_key or cfg.llm_api_key or "sem-chave",
            max_retries=0, default_headers=cabecalhos,
        )

    @property
    def custo_total(self) -> float:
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
        imagens: Sequence[Path] = (),
        temperatura: float = 0.2,
        raciocinio: str | None = None,
        max_tokens: int = 4000,
        timeout: float | None = None,
        validar: Callable[[T], list[str]] | None = None,
        max_retries: int | None = None,
        cache: bool = False,
    ) -> T:
        """Chama o modelo e devolve `schema` validado. `raciocinio` = None desliga o thinking;
        "low"/"medium"/"high" liga com esse esforço."""
        modelo = modelo or self.cfg.fast_model
        inicio = self.agora_ms()
        registro = Chamada(papel=papel, modelo=modelo, inicio_ms=inicio, fim_ms=inicio)
        try:
            if papel in self.forcar_falha or papel.split(":")[-1] in self.forcar_falha:
                raise FalhaForcada(f"{papel}: falha forçada pelo teste")
            if self.custo_total >= self.cfg.llm_budget_usd:
                raise OrcamentoEsgotado(f"teto de US$ {self.cfg.llm_budget_usd:.2f} atingido")
            vazou = vazamentos(sistema + usuario, self.protegidos)
            if vazou:
                raise VazamentoDados(f"{papel}: texto ainda contém nome protegido ({len(vazou)} ocorrência(s))")
            regras = (
                "\n\nResponda APENAS com um objeto JSON válido, sem markdown, que siga este JSON Schema:\n"
                + json.dumps(schema.model_json_schema(), ensure_ascii=False, separators=(",", ":"))
            )
            conteudo = [{"type": "text", "text": usuario}, *(_imagem(p) for p in imagens)] if imagens else usuario
            mensagens = [{"role": "system", "content": sistema + regras}, {"role": "user", "content": conteudo}]
            chave = self._chave(modelo, mensagens, imagens, temperatura, raciocinio)
            if cache and self.usar_cache and (salvo := self._ler_cache(chave, schema)):
                registro.cache = True
                return salvo
            erros: list[str] = []
            for tentativa in range(1 + (self.cfg.llm_max_retries if max_retries is None else max_retries)):
                registro.tentativas = tentativa + 1
                bruto = await self._com_fallback(papel, modelo, mensagens, temperatura, raciocinio, max_tokens,
                                                 timeout or self.cfg.llm_timeout_s, registro)
                try:
                    if bruto.truncado:
                        raise ValueError("a resposta foi cortada por tamanho; seja mais conciso")
                    objeto = schema.model_validate(extrair_json(bruto.texto))
                    erros = validar(objeto) if validar else []
                except ValidationError as e:
                    erros = _erros_pydantic(e)
                except ValueError as e:
                    erros = [str(e)]
                if not erros:
                    if cache and self.usar_cache:
                        self._gravar_cache(chave, objeto)
                    return objeto
                mensagens += [
                    {"role": "assistant", "content": bruto.texto or "(vazio)"},
                    {"role": "user", "content": "Sua resposta não passou na validação:\n- " + "\n- ".join(erros)
                     + "\nCorrija só o necessário e devolva o JSON completo."},
                ]
            raise SaidaInvalida(papel, erros)
        except Exception as e:
            registro.erro = f"{type(e).__name__}: {e}"[:300]
            raise
        finally:
            registro.fim_ms = self.agora_ms()
            self.chamadas.append(registro)

    async def _com_fallback(self, papel, modelo, mensagens, temperatura, raciocinio, max_tokens, timeout,
                            registro: Chamada) -> Bruto:
        espera = self.cfg.llm_backoff_s
        rotas = [(self._cliente, modelo, 0), (self._cliente, modelo, espera)]
        if self.cfg.fallback_model and self.cfg.fallback_model != modelo:
            rotas.append((self._cliente_fallback, self.cfg.fallback_model, espera / 3))
        ultimo: Exception | None = None
        for cliente, alvo, pausa in rotas:
            await asyncio.sleep(pausa)
            try:
                bruto = await self._completar(papel, cliente, alvo, mensagens, temperatura, raciocinio, max_tokens, timeout)
            except (TimeoutError, APITimeoutError, APIConnectionError, _RespostaVazia) as e:
                ultimo = e
                continue
            except APIStatusError as e:
                if e.status_code not in (408, 429) and e.status_code < 500:
                    raise FalhaLLM(f"{papel}: erro {e.status_code} da API: {str(e)[:300]}") from e
                ultimo = e
                continue
            registro.fallback = registro.fallback or alvo != modelo
            registro.modelo = alvo
            registro.tokens_entrada += bruto.tokens_entrada
            registro.tokens_saida += bruto.tokens_saida
            registro.tokens_raciocinio += bruto.tokens_raciocinio
            registro.custo_usd = round(registro.custo_usd + bruto.custo_usd, 6)
            return bruto
        raise FalhaLLM(f"{papel}: API indisponível após retentativa e fallback ({type(ultimo).__name__}: {ultimo})")

    async def _completar(self, papel, cliente, modelo, mensagens, temperatura, raciocinio, max_tokens, timeout) -> Bruto:
        """Única função que fala com a rede (os testes substituem só ela)."""
        corpo = {"reasoning": {"enabled": True, "effort": raciocinio} if raciocinio else {"enabled": False}}
        async with self._semaforo:
            resp = await asyncio.wait_for(
                cliente.chat.completions.create(
                    model=modelo, messages=mensagens, temperature=temperatura, max_tokens=max_tokens,
                    response_format={"type": "json_object"}, extra_body=corpo, timeout=timeout,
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
            custo_usd=float(extra.get("cost") or 0),
            truncado=resp.choices[0].finish_reason == "length",
        )

    def _chave(self, modelo, mensagens, imagens, temperatura, raciocinio) -> str:
        texto = json.dumps([modelo, temperatura, raciocinio, mensagens[0]["content"],
                            mensagens[1]["content"] if not imagens else mensagens[1]["content"][0]["text"],
                            [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in imagens]], ensure_ascii=False)
        return hashlib.sha256(texto.encode()).hexdigest()[:32]

    def _ler_cache(self, chave: str, schema: type[T]) -> T | None:
        arquivo = self.cfg.out_dir / "cache" / f"{chave}.json"
        try:
            return schema.model_validate_json(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValidationError):
            return None

    def _gravar_cache(self, chave: str, objeto: BaseModel) -> None:
        pasta = self.cfg.out_dir / "cache"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{chave}.json").write_text(objeto.model_dump_json(), encoding="utf-8")
