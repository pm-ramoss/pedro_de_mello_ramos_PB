"""
Assistente ESG com memória conversacional (TP5, Opção 1) — LLM via API da Groq.

Fluxo de cada pergunta (ciclo de ciência de dados aplicado):

    dados coletados ──► corpus (repositorio.montar_documentos_llm)
                               │
    pergunta + histórico ──► recuperação BM25 (RAG leve, só stdlib) ──► top-k documentos
                               │
    prompt = sistema + indicadores + resumo da memória + últimas trocas + <contexto>/<pergunta>
                               │
                          Groq (chat completions) ──► resposta com citações de fonte
                               │
                 memória atualizada (janela literal + resumo das trocas antigas)

Memória em duas camadas (padrão "summary buffer"):
  * últimas `max_trocas_literais` trocas pergunta/resposta, enviadas literalmente;
  * quando excedem o limite, o bloco mais antigo é condensado em um RESUMO por uma segunda
    chamada ao LLM (com fallback heurístico se a chamada falhar), mantendo contexto longo
    com custo de tokens limitado.

Configuração por variáveis de ambiente (ou arquivo .env na raiz do projeto):
  GROQ_API_KEY            chave da API (obrigatória para conversar) — nunca versionar
  CONECTA_GROQ_MODELO     padrão: openai/gpt-oss-120b
  CONECTA_GROQ_URL        padrão: https://api.groq.com/openai/v1/chat/completions
  CONECTA_GROQ_TIMEOUT_S  padrão: 30
  CONECTA_CHAT_TROCAS     padrão: 6 (trocas literais mantidas)

A chamada HTTP usa `requests` (já nas dependências) — o endpoint da Groq é compatível com o
formato OpenAI — e pode ser trocada por uma função simulada nos testes.
"""

from __future__ import annotations

import math
import os
import re
import sys
import threading
import time
import unicodedata
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable

import requests

import insights as ins
import repositorio as repo
from llm_service import ServicoLLMError

_MODELING = str(Path(__file__).resolve().parents[1] / "Modeling")
if _MODELING not in sys.path:
    sys.path.insert(0, _MODELING)
import prompts_chat as pc  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
URL_PADRAO = "https://api.groq.com/openai/v1/chat/completions"
MODELO_PADRAO = "openai/gpt-oss-120b"  # llama-3.3-70b-versatile foi desativado na Groq em 16/08/2026
MAX_CARACTERES_PERGUNTA = 2_000
MAX_SESSOES = 200
MAX_MENSAGENS_HISTORICO = 200
TOP_K_PADRAO = 4
_RE_SESSAO = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


# --------------------------------------------------------------------------
# Exceções de domínio (herdam de ServicoLLMError: a API as converte em JSON padronizado)
# --------------------------------------------------------------------------
class ChaveAusenteError(ServicoLLMError):
    codigo_http = 503
    codigo = "chave_groq_ausente"
    dica = (
        "Defina GROQ_API_KEY no arquivo .env (veja .env.example) ou como variável de ambiente "
        "e reinicie a API. Crie a chave em https://console.groq.com/keys."
    )


class ChaveInvalidaError(ServicoLLMError):
    codigo_http = 503
    codigo = "chave_groq_invalida"
    dica = "A Groq recusou a chave. Confira GROQ_API_KEY (sem aspas/espaços) e se ela não foi revogada."


class LimiteTaxaError(ServicoLLMError):
    codigo_http = 429
    codigo = "limite_taxa_groq"
    dica = "Limite de requisições do plano gratuito atingido. Aguarde alguns segundos e tente de novo."


class ProvedorIndisponivelError(ServicoLLMError):
    codigo_http = 502
    codigo = "provedor_indisponivel"
    dica = "A Groq não respondeu como esperado. Tente novamente; se persistir, troque CONECTA_GROQ_MODELO."


class TempoLimiteChatError(ServicoLLMError):
    codigo_http = 504
    codigo = "tempo_limite_groq"
    dica = "A Groq demorou demais. Tente novamente ou aumente CONECTA_GROQ_TIMEOUT_S."


class EntradaChatInvalidaError(ServicoLLMError):
    codigo_http = 422
    codigo = "entrada_invalida"
    dica = "Revise a mensagem (1 a 2000 caracteres) e o identificador de sessão."


class SessaoNaoEncontradaError(ServicoLLMError):
    codigo_http = 404
    codigo = "sessao_nao_encontrada"
    dica = "Inicie uma conversa com POST /chat (sem sessao_id) para criar uma sessão."


# --------------------------------------------------------------------------
# Recuperação (RAG leve): BM25 sobre os documentos coletados
# --------------------------------------------------------------------------
STOPWORDS = frozenset(
    "a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sobre entre "
    "e ou mas que se como qual quais quem onde quando quanto quantos quantas ha ja so mais menos "
    "muito muita muitos muitas ao aos pelo pela pelos pelas ser sao foi era tem ter tenho "
    "existe existem tambem isso isto esse essa esses essas este esta estes estas aquele aquela "
    "me meu minha seu sua nos voce voces eu ele ela eles elas quero gostaria poderia pode "
    "favor sobre acerca projeto projetos".split()
)

UF_POR_NOME = {
    "acre": "ac", "alagoas": "al", "amapa": "ap", "amazonas": "am", "bahia": "ba", "ceara": "ce",
    "distrito federal": "df", "espirito santo": "es", "goias": "go", "maranhao": "ma",
    "mato grosso do sul": "ms", "mato grosso": "mt", "minas gerais": "mg",
    "paraiba": "pb", "parana": "pr", "pernambuco": "pe", "piaui": "pi", "rio de janeiro": "rj",
    "rio grande do norte": "rn", "rio grande do sul": "rs", "rondonia": "ro", "roraima": "rr",
    "santa catarina": "sc", "sao paulo": "sp", "sergipe": "se", "tocantins": "to",
}


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sem_acento.lower()


# Palavras que apontam para o turno anterior ("algum deles fica em SP?", "esse projeto").
REFERENCIAS = frozenset(
    "dele dela deles delas desse dessa desses dessas neste nesta nesse nessa esse essa esses essas".split()
)
_ID_CITADO = re.compile(r"(?:projeto|noticia)-[0-9a-f]+")


def tem_referencia(texto: str) -> bool:
    """True se a pergunta se refere ao que foi dito antes (pronome/demonstrativo)."""
    return bool(REFERENCIAS & set(re.findall(r"[a-z]+", normalizar(texto))))


def tokenizar(texto: str, expandir_ufs: bool = False) -> list[str]:
    """Minúsculas, sem acento, sem stopwords e com radical aproximado (6 primeiras letras)."""
    base = normalizar(texto)
    extras: list[str] = []
    if expandir_ufs:
        # "Pará" só é reconhecido com acento: sem ele colide com a preposição "para".
        if re.search(r"\bpar[á]\b", texto.lower()):
            extras.append("pa")
        # Nomes mais longos primeiro e removidos após o casamento ("mato grosso do sul" ≠ "mato grosso").
        for nome in sorted(UF_POR_NOME, key=len, reverse=True):
            if re.search(rf"\b{nome}\b", base):
                extras.append(UF_POR_NOME[nome])
                base = re.sub(rf"\b{nome}\b", " ", base)
    fichas = [t for t in re.findall(r"[a-z0-9]+", base) if t not in STOPWORDS]
    radicais = [t[:6] if len(t) > 6 else (t[:-1] if len(t) > 4 and t.endswith("s") else t) for t in fichas]
    return radicais + extras


class Recuperador:
    """Índice BM25 em memória (k1=1,5; b=0,75). Reconstruído quando o conjunto de documentos muda."""

    def __init__(self, documentos: list[dict], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.documentos = documentos
        # O título entra duas vezes: casar com o nome do projeto vale mais que casar com a descrição.
        self._tokens = [tokenizar(f"{d['titulo']} {d['titulo']} {d['texto']}") for d in documentos]
        n = max(len(documentos), 1)
        self._tam_medio = sum(len(t) for t in self._tokens) / n or 1.0
        df: dict[str, int] = {}
        for toks in self._tokens:
            for t in set(toks):
                df[t] = df.get(t, 0) + 1
        self._idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def buscar(self, consulta: str, k: int = TOP_K_PADRAO) -> list[tuple[dict, float]]:
        termos = tokenizar(consulta, expandir_ufs=True)
        if not termos:
            return []
        resultados: list[tuple[dict, float]] = []
        for doc, toks in zip(self.documentos, self._tokens):
            freq: dict[str, int] = {}
            for t in toks:
                freq[t] = freq.get(t, 0) + 1
            score = 0.0
            for t in termos:
                f = freq.get(t, 0)
                if not f:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * len(toks) / self._tam_medio)
                score += self._idf.get(t, 0.0) * f * (self.k1 + 1) / denom
            if score > 0:
                resultados.append((doc, score))
        resultados.sort(key=lambda par: par[1], reverse=True)
        return resultados[:k]


# --------------------------------------------------------------------------
# Memória conversacional
# --------------------------------------------------------------------------
class MemoriaConversacional:
    """Janela de trocas literais + resumo acumulado das trocas antigas."""

    def __init__(self, max_trocas_literais: int = 6) -> None:
        self.max_trocas_literais = max(2, max_trocas_literais)
        self.trocas: list[tuple[str, str]] = []
        self.resumo: str = ""
        self.trocas_resumidas: int = 0

    def mensagens(self) -> list[dict]:
        saida: list[dict] = []
        for pergunta, resposta in self.trocas:
            saida.append({"role": "user", "content": pergunta})
            saida.append({"role": "assistant", "content": resposta})
        return saida

    def ultima_pergunta(self) -> str | None:
        return self.trocas[-1][0] if self.trocas else None

    def adicionar(self, pergunta: str, resposta: str) -> None:
        self.trocas.append((pergunta, resposta))

    def ids_citados_na_ultima_resposta(self) -> list[str]:
        """Ids [projeto-…]/[noticia-…] citados na última resposta (aceita [ ], 【 】 e hífen não separável)."""
        if not self.trocas:
            return []
        texto = self.trocas[-1][1].replace("\u2011", "-")
        return list(dict.fromkeys(_ID_CITADO.findall(texto)))

    def bloco_para_resumir(self) -> list[tuple[str, str]]:
        """
        Se a janela estourou, remove e devolve o bloco mais antigo (metade da janela).
        Resumir em blocos (e não a cada troca) reduz as chamadas extras ao LLM.
        """
        if len(self.trocas) <= self.max_trocas_literais:
            return []
        tamanho = max(1, self.max_trocas_literais // 2)
        bloco, self.trocas = self.trocas[:tamanho], self.trocas[tamanho:]
        return bloco

    def registrar_resumo(self, novo_resumo: str, n_trocas: int) -> None:
        self.resumo = novo_resumo.strip()
        self.trocas_resumidas += n_trocas

    @staticmethod
    def resumo_heuristico(resumo_atual: str, bloco: list[tuple[str, str]], limite: int = 900) -> str:
        """Contingência sem LLM: acumula as perguntas antigas, truncando o início se passar do limite."""
        linhas = [f"- Usuário perguntou: {p[:140]}" for p, _ in bloco]
        texto = (resumo_atual + "\n" if resumo_atual else "") + "\n".join(linhas)
        return texto if len(texto) <= limite else "…" + texto[-(limite - 1):]


class Sessao:
    def __init__(self, sessao_id: str, max_trocas: int) -> None:
        self.id = sessao_id
        self.memoria = MemoriaConversacional(max_trocas)
        self.historico: list[dict] = []  # tudo o que a UI mostra (inclui o que já foi resumido)
        self.criada_em = time.time()
        self.lock = threading.Lock()


# --------------------------------------------------------------------------
# Serviço
# --------------------------------------------------------------------------
HttpPost = Callable[..., Any]


class ServicoChat:
    def __init__(
        self,
        http_post: HttpPost | None = None,
        fonte_documentos: Callable[[], list[dict]] | None = None,
        fonte_estatisticas: Callable[[], dict] | None = None,
        max_trocas: int | None = None,
        timeout_s: float | None = None,
        pausa: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http_post = http_post or requests.post
        self._fonte_documentos = fonte_documentos or repo.montar_documentos_llm
        self._fonte_estatisticas = fonte_estatisticas or repo.estatisticas
        self.max_trocas = max_trocas or int(os.environ.get("CONECTA_CHAT_TROCAS", "6"))
        self.timeout_s = timeout_s or float(os.environ.get("CONECTA_GROQ_TIMEOUT_S", "30"))
        self._pausa = pausa
        self._sessoes: OrderedDict[str, Sessao] = OrderedDict()
        self._trava_sessoes = threading.Lock()
        self._recuperador: Recuperador | None = None
        self._assinatura: tuple | None = None

    # ------------------------------------------------------------ configuração
    @staticmethod
    def _carregar_env() -> None:
        try:
            from dotenv import load_dotenv

            load_dotenv(RAIZ / ".env", override=False)
        except ImportError:  # python-dotenv é opcional
            pass

    def _chave(self) -> str:
        self._carregar_env()
        return os.environ.get("GROQ_API_KEY", "").strip().strip('"').strip("'")

    @staticmethod
    def nome_modelo() -> str:
        return os.environ.get("CONECTA_GROQ_MODELO", MODELO_PADRAO)

    def status(self) -> dict:
        return {
            "provedor": "Groq",
            "modelo": self.nome_modelo(),
            "chave_configurada": bool(self._chave()),
            "sessoes_ativas": len(self._sessoes),
            "max_trocas_literais": self.max_trocas,
        }

    # ------------------------------------------------------------ sessões
    def _obter_sessao(self, sessao_id: str | None, criar: bool = True) -> Sessao:
        with self._trava_sessoes:
            if sessao_id is None:
                sessao_id = uuid.uuid4().hex[:12]
            elif not _RE_SESSAO.match(sessao_id):
                raise EntradaChatInvalidaError("Identificador de sessão inválido (use letras, números, _ ou -).")
            sessao = self._sessoes.get(sessao_id)
            if sessao is None:
                if not criar:
                    raise SessaoNaoEncontradaError(f"Sessão {sessao_id!r} não encontrada.")
                sessao = Sessao(sessao_id, self.max_trocas)
                self._sessoes[sessao_id] = sessao
                while len(self._sessoes) > MAX_SESSOES:
                    self._sessoes.popitem(last=False)
            self._sessoes.move_to_end(sessao_id)
            return sessao

    def historico(self, sessao_id: str) -> dict:
        sessao = self._obter_sessao(sessao_id, criar=False)
        return {"sessao_id": sessao.id, "mensagens": list(sessao.historico), "memoria": self._estado_memoria(sessao)}

    def limpar(self, sessao_id: str) -> bool:
        with self._trava_sessoes:
            return self._sessoes.pop(sessao_id, None) is not None

    @staticmethod
    def _estado_memoria(sessao: Sessao) -> dict:
        m = sessao.memoria
        return {
            "trocas_literais": len(m.trocas),
            "trocas_resumidas": m.trocas_resumidas,
            "max_trocas_literais": m.max_trocas_literais,
            "resumo": m.resumo,
        }

    # ------------------------------------------------------------ recuperação
    def _recuperar(self, consulta: str, k: int) -> list[tuple[dict, float]]:
        docs = self._fonte_documentos()
        assinatura = tuple((d["id"], len(d["texto"])) for d in docs)
        if self._recuperador is None or assinatura != self._assinatura:
            self._recuperador = Recuperador(docs)
            self._assinatura = assinatura
        return self._recuperador.buscar(consulta, k)

    @staticmethod
    def _consulta_de_recuperacao(pergunta: str, memoria: MemoriaConversacional) -> str:
        """
        Perguntas curtas ("e em SP?") só fazem sentido com o turno anterior; nesse caso a
        consulta de busca inclui a pergunta anterior — é aqui que a memória melhora a recuperação.
        """
        anterior = memoria.ultima_pergunta()
        if anterior and (len(tokenizar(pergunta)) < 4 or tem_referencia(pergunta)):
            return f"{anterior} {pergunta}"
        return pergunta

    def _incluir_citados_anteriores(
        self, achados: list[tuple[dict, float]], pergunta: str, memoria: MemoriaConversacional, k: int
    ) -> list[tuple[dict, float]]:
        """
        "Algum deles…?" refere-se aos projetos citados na resposta anterior. Como a busca é lexical,
        eles podem não voltar sozinhos; então entram primeiro no contexto (sem estourar k, salvo os próprios citados).
        """
        if not tem_referencia(pergunta):
            return achados
        por_id = {d["id"]: d for d in self._fonte_documentos()}
        anteriores = [(por_id[i], 0.0) for i in memoria.ids_citados_na_ultima_resposta() if i in por_id][:k]
        ids = {d["id"] for d, _ in anteriores}
        restantes = [(d, sc) for d, sc in achados if d["id"] not in ids]
        return (anteriores + restantes)[: max(k, len(anteriores))]

    @staticmethod
    def _formatar_contexto(achados: list[tuple[dict, float]]) -> str:
        if not achados:
            return pc.CONTEXTO_VAZIO
        blocos = []
        for doc, _ in achados:
            meta = doc.get("metadados", {})
            link = meta.get("link") or meta.get("url") or ""
            extra = f" Link: {link}" if link else ""
            blocos.append(f"[{doc['id']}] ({doc['tipo']}) {doc['texto'][:700]}{extra}")
        return "\n".join(blocos)

    @staticmethod
    def _formatar_indicadores(stats: dict) -> str:
        def top(d: dict, n: int = 8) -> str:
            itens = sorted(d.items(), key=lambda kv: kv[1], reverse=True)[:n]
            return "; ".join(f"{k}: {v}" for k, v in itens) or "—"

        return pc.TEMPLATE_INDICADORES.format(
            total_projetos=stats.get("total_projetos", 0),
            total_noticias=stats.get("total_noticias", 0),
            n_causas=stats.get("n_causas", 0),
            n_ufs=stats.get("n_ufs", 0),
            n_ods=stats.get("n_ods", 0),
            projetos_por_causa=top(stats.get("projetos_por_causa", {})),
            projetos_por_uf=top(stats.get("projetos_por_uf", {})),
            projetos_por_ods=top(stats.get("projetos_por_ods", {}), 17),
        )

    # ------------------------------------------------------------ chamada ao provedor
    def _chamar_groq(self, mensagens: list[dict], temperatura: float = 0.2, max_tokens: int = 700) -> dict:
        chave = self._chave()
        if not chave:
            raise ChaveAusenteError("GROQ_API_KEY não configurada.")
        modelo = self.nome_modelo()
        url = os.environ.get("CONECTA_GROQ_URL", URL_PADRAO)
        corpo = {"model": modelo, "messages": mensagens, "temperature": temperatura, "max_tokens": max_tokens}
        if modelo.startswith("openai/gpt-oss"):
            # Modelos de raciocínio gastam parte de max_tokens "pensando": esforço baixo evita resposta vazia.
            corpo["reasoning_effort"] = "low"
            corpo["max_tokens"] = max_tokens * 3
        cabecalhos = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}

        ultima: Exception | None = None
        for tentativa in range(2):  # 1 nova tentativa só para falhas transitórias (rede / 5xx)
            try:
                resp = self._http_post(url, headers=cabecalhos, json=corpo, timeout=self.timeout_s)
            except requests.Timeout as exc:
                ultima = TempoLimiteChatError(f"Sem resposta da Groq em {self.timeout_s:.0f}s.")
                ultima.__cause__ = exc
            except requests.RequestException as exc:
                ultima = ProvedorIndisponivelError(
                    f"Falha de rede ao chamar a Groq: {exc}",
                    dica="Não foi possível alcançar a Groq. Verifique sua conexão com a internet "
                         "(ou proxy/firewall) e tente novamente.",
                )
                ultima.__cause__ = exc
            else:
                status = resp.status_code
                if status == 200:
                    return self._interpretar(resp, modelo)
                if status in (401, 403):
                    raise ChaveInvalidaError(f"A Groq respondeu {status}.")
                if status == 429:
                    espera = resp.headers.get("retry-after") if hasattr(resp, "headers") else None
                    raise LimiteTaxaError(
                        "Limite de requisições da Groq atingido." + (f" Tente em {espera}s." if espera else "")
                    )
                detalhe = self._detalhe_erro(resp)
                if status >= 500:
                    ultima = ProvedorIndisponivelError(f"A Groq respondeu {status}: {detalhe}")
                else:  # 400/404: requisição ou modelo inválido — repetir não adianta
                    raise ProvedorIndisponivelError(f"A Groq respondeu {status}: {detalhe}")
            if tentativa == 0:
                self._pausa(1.0)
        assert ultima is not None
        raise ultima

    @staticmethod
    def _detalhe_erro(resp: Any) -> str:
        try:
            return str(resp.json().get("error", {}).get("message", ""))[:300] or "sem detalhes"
        except (ValueError, AttributeError):
            return "sem detalhes"

    @staticmethod
    def _interpretar(resp: Any, modelo: str) -> dict:
        try:
            dados = resp.json()
            texto = dados["choices"][0]["message"]["content"].strip()
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProvedorIndisponivelError("Resposta da Groq em formato inesperado.") from exc
        if not texto:
            raise ProvedorIndisponivelError("A Groq devolveu uma resposta vazia.")
        uso = dados.get("usage") or {}
        return {
            "texto": texto,
            "modelo": dados.get("model", modelo),
            "uso": {
                "prompt_tokens": int(uso.get("prompt_tokens", 0)),
                "completion_tokens": int(uso.get("completion_tokens", 0)),
                "total_tokens": int(uso.get("total_tokens", 0)),
            },
        }

    # ------------------------------------------------------------ conversar
    def responder(self, mensagem: str, sessao_id: str | None = None, k: int = TOP_K_PADRAO) -> dict:
        mensagem = (mensagem or "").strip()
        if not mensagem:
            raise EntradaChatInvalidaError("A mensagem está vazia.")
        if len(mensagem) > MAX_CARACTERES_PERGUNTA:
            raise EntradaChatInvalidaError(f"A mensagem tem mais de {MAX_CARACTERES_PERGUNTA} caracteres.")
        inicio = time.perf_counter()
        sessao = self._obter_sessao(sessao_id)

        with sessao.lock:
            memoria = sessao.memoria
            achados = self._recuperar(self._consulta_de_recuperacao(mensagem, memoria), k)
            achados = self._incluir_citados_anteriores(achados, mensagem, memoria, k)
            sistema = pc.PROMPT_SISTEMA + "\n" + self._formatar_indicadores(self._fonte_estatisticas())
            mensagens: list[dict] = [{"role": "system", "content": sistema}]
            if memoria.resumo:
                mensagens.append({"role": "system", "content": pc.TEMPLATE_RESUMO_MEMORIA.format(resumo=memoria.resumo)})
            mensagens += memoria.mensagens()
            mensagens.append({
                "role": "user",
                "content": pc.TEMPLATE_PERGUNTA.format(contexto=self._formatar_contexto(achados), pergunta=mensagem),
            })

            resultado = self._chamar_groq(mensagens)  # se falhar, a memória NÃO é alterada
            resposta = resultado["texto"]
            fontes = [
                {
                    "id": d["id"], "tipo": d["tipo"], "titulo": d["titulo"],
                    "link": d.get("metadados", {}).get("link") or d.get("metadados", {}).get("url") or "",
                    "score": round(score, 3),
                }
                for d, score in achados
            ]

            memoria.adicionar(mensagem, resposta)
            sessao.historico.append({"papel": "usuario", "conteudo": mensagem})
            sessao.historico.append({"papel": "assistente", "conteudo": resposta, "fontes": fontes})
            del sessao.historico[:-MAX_MENSAGENS_HISTORICO]
            self._comprimir_memoria(memoria)

            return {
                "sessao_id": sessao.id,
                "resposta": resposta,
                "modelo": resultado["modelo"],
                "fontes": fontes,
                "turno": sum(1 for m in sessao.historico if m["papel"] == "usuario"),
                "memoria": self._estado_memoria(sessao),
                "uso_tokens": resultado["uso"],
                "tempo_ms": int((time.perf_counter() - inicio) * 1000),
            }

    def _comprimir_memoria(self, memoria: MemoriaConversacional) -> None:
        bloco = memoria.bloco_para_resumir()
        if not bloco:
            return
        trocas = "\n".join(f"Usuário: {p}\nAssistente: {r[:600]}" for p, r in bloco)
        prompt = pc.PROMPT_RESUMIR_MEMORIA.format(resumo_atual=memoria.resumo or "(vazio)", trocas=trocas)
        try:
            novo = self._chamar_groq([{"role": "user", "content": prompt}], temperatura=0.0, max_tokens=300)["texto"]
        except ServicoLLMError:
            novo = MemoriaConversacional.resumo_heuristico(memoria.resumo, bloco)
        memoria.registrar_resumo(novo, len(bloco))

    # ------------------------------------------------------------ leitura executiva
    def gerar_insights(self) -> dict:
        """Uma chamada sem memória: o LLM redige a leitura sobre achados JÁ calculados em Python."""
        inicio = time.perf_counter()
        stats = self._fonte_estatisticas()
        achados = ins.calcular_achados(stats)
        prompt = pc.PROMPT_INSIGHTS.format(
            indicadores=self._formatar_indicadores(stats), achados=ins.achados_como_texto(achados)
        )
        resultado = self._chamar_groq([{"role": "user", "content": prompt}], temperatura=0.3, max_tokens=500)
        return {
            "texto": resultado["texto"],
            "modelo": resultado["modelo"],
            "achados": achados,
            "uso_tokens": resultado["uso"],
            "tempo_ms": int((time.perf_counter() - inicio) * 1000),
        }


servico = ServicoChat()
