"""
Funções compartilhadas pelas páginas do app Streamlit (TP3).

Estratégia "API primeiro, arquivos como contingência":
  1. Se a API FastAPI estiver no ar (CONECTA_API_URL), os dados vêm dela.
  2. Se não estiver, o app lê os mesmos CSVs diretamente (via `repositorio`),
     o que mantém a demo funcionando no Streamlit Community Cloud, onde a API
     não é iniciada junto com o app.
Cada função devolve também a ORIGEM dos dados ("API" ou "arquivos locais"), que
as páginas exibem para o usuário.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from pydantic import ValidationError

ROOT_DIR = Path(__file__).resolve().parent
for sub in ("Code/API", "Code/DataPreparation", "Code/Modeling"):
    caminho = str(ROOT_DIR / sub)
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

import repositorio as repo  # noqa: E402

API_URL = os.environ.get("CONECTA_API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT_S = 3
COLUNAS_PROJETO = repo.COLUNAS_PROJETO
ORIGEM_API = "API"
ORIGEM_LOCAL = "arquivos locais"


# --------------------------------------------------------------------------
# Cliente HTTP
# --------------------------------------------------------------------------
@st.cache_data(ttl=10, show_spinner=False)
def status_api() -> dict | None:
    """Resposta de GET /saude ou None se a API estiver fora do ar."""
    try:
        resposta = requests.get(f"{API_URL}/saude", timeout=1.5)
        resposta.raise_for_status()
        return resposta.json()
    except requests.RequestException:
        return None


def chamar_api(metodo: str, caminho: str, **kwargs) -> requests.Response:
    """Chamada genérica (usada também pelo console de testes da página API)."""
    kwargs.setdefault("timeout", TIMEOUT_S)
    return requests.request(metodo, f"{API_URL}{caminho}", **kwargs)


def _api_ativa() -> bool:
    return status_api() is not None


# --------------------------------------------------------------------------
# Leitura de dados
# --------------------------------------------------------------------------
@st.cache_data(ttl=20, show_spinner=False)
def obter_projetos(
    causa: str | None = None, uf: str | None = None, ods: str | None = None, busca: str | None = None
) -> tuple[pd.DataFrame, str]:
    if _api_ativa():
        try:
            params = {k: v for k, v in dict(causa=causa, uf=uf, ods=ods, busca=busca).items() if v}
            r = chamar_api("GET", "/projetos", params={**params, "limite": 1000})
            r.raise_for_status()
            itens = r.json()["itens"]
            return pd.DataFrame(itens, columns=["id", *COLUNAS_PROJETO]), ORIGEM_API
        except (requests.RequestException, KeyError, ValueError):
            pass
    df = repo.filtrar_projetos(repo.carregar_projetos(), causa=causa, uf=uf, ods=ods, busca=busca)
    return df.reset_index(drop=True), ORIGEM_LOCAL


@st.cache_data(ttl=20, show_spinner=False)
def obter_noticias(ods: str | None = None, busca: str | None = None) -> tuple[pd.DataFrame, str]:
    if _api_ativa():
        try:
            params = {k: v for k, v in dict(ods=ods, busca=busca).items() if v}
            r = chamar_api("GET", "/noticias", params=params)
            r.raise_for_status()
            return pd.DataFrame(r.json(), columns=["id", *repo.COLUNAS_NOTICIA]), ORIGEM_API
        except (requests.RequestException, ValueError):
            pass
    df = repo.filtrar_noticias(repo.carregar_noticias(), ods=ods, busca=busca)
    return df.reset_index(drop=True), ORIGEM_LOCAL


@st.cache_data(ttl=20, show_spinner=False)
def obter_estatisticas() -> tuple[dict, str]:
    if _api_ativa():
        try:
            r = chamar_api("GET", "/estatisticas")
            r.raise_for_status()
            return r.json(), ORIGEM_API
        except (requests.RequestException, ValueError):
            pass
    return repo.estatisticas(), ORIGEM_LOCAL


@st.cache_data(ttl=20, show_spinner=False)
def obter_documentos_llm() -> tuple[list[dict], str]:
    if _api_ativa():
        try:
            r = chamar_api("GET", "/llm/documentos")
            r.raise_for_status()
            return r.json(), ORIGEM_API
        except (requests.RequestException, ValueError):
            pass
    return repo.montar_documentos_llm(), ORIGEM_LOCAL


# --------------------------------------------------------------------------
# Escrita
# --------------------------------------------------------------------------
def enviar_projeto(registro: dict) -> tuple[bool, str]:
    """Cadastra um projeto (POST /projetos ou gravação local). Retorna (ok, mensagem)."""
    registro = {k: ("" if pd.isna(v) else str(v)) for k, v in registro.items()}
    if _api_ativa():
        try:
            r = chamar_api("POST", "/projetos", json=registro)
            if r.status_code == 201:
                st.cache_data.clear()
                return True, f"Cadastrado via API (id {r.json()['id']})."
            if r.status_code == 409:
                return False, r.json().get("detail", "Projeto já cadastrado.")
            if r.status_code == 422:
                erros = "; ".join(
                    f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in r.json().get("detail", [])
                )
                return False, f"Dados inválidos — {erros}"
            return False, f"A API respondeu {r.status_code}."
        except requests.RequestException:
            pass  # cai na gravação local
    try:
        from schemas import ProjetoIn

        validado = ProjetoIn(**registro).model_dump()
        novo = repo.adicionar_projeto(validado)
        st.cache_data.clear()
        return True, f"Cadastrado nos arquivos locais (id {novo['id']}) — API fora do ar."
    except repo.ProjetoDuplicadoError as exc:
        return False, str(exc)
    except ValidationError as exc:
        erros = "; ".join(f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}" for e in exc.errors())
        return False, f"Dados inválidos — {erros}"


# --------------------------------------------------------------------------
# LLM local (via API) — TP4
# --------------------------------------------------------------------------
TIMEOUT_LLM_S = 120  # a primeira chamada carrega o modelo em memória


def processar_texto(tarefa: str, texto: str, max_palavras_resumo: int = 60) -> tuple[bool, dict | str]:
    """Chama POST /processar_texto. Retorna (True, resposta_json) ou (False, mensagem_de_erro)."""
    if not _api_ativa():
        return False, (
            "A API está fora do ar. Inicie-a com: "
            "`uvicorn main:app --reload --app-dir Code/API --port 8000`."
        )
    try:
        r = chamar_api(
            "POST", "/processar_texto",
            json={"tarefa": tarefa, "texto": texto, "max_palavras_resumo": max_palavras_resumo},
            timeout=TIMEOUT_LLM_S,
        )
    except requests.Timeout:
        return False, "A API demorou demais para responder (o modelo pode estar sendo carregado). Tente de novo."
    except requests.RequestException as exc:
        return False, f"Não foi possível falar com a API: {exc}"

    if r.status_code == 200:
        return True, r.json()
    try:
        corpo = r.json()
    except ValueError:
        return False, f"A API respondeu {r.status_code}."
    if "codigo" in corpo:  # erro padronizado do serviço de LLM
        return False, f"{corpo['mensagem']} — {corpo['dica']}"
    if isinstance(corpo.get("detail"), list):  # validação do FastAPI (422)
        return False, "Dados inválidos — " + "; ".join(
            f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in corpo["detail"]
        )
    return False, f"A API respondeu {r.status_code}: {corpo.get('detail', corpo)}"


def status_llm() -> dict | None:
    """GET /llm/status ou None se a API estiver fora do ar."""
    if not _api_ativa():
        return None
    try:
        r = chamar_api("GET", "/llm/status")
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError):
        return None


# --------------------------------------------------------------------------
# Assistente ESG (chat com memória) e insights — TP5
#   API primeiro (POST /chat); se a API estiver fora do ar, chama o mesmo serviço
#   dentro do processo do Streamlit (útil no Streamlit Community Cloud). A memória
#   fica onde a conversa foi processada: ao trocar de API para local no meio da
#   conversa, a memória recomeça (o histórico exibido na tela é mantido).
# --------------------------------------------------------------------------
TIMEOUT_CHAT_S = 90


def _segredos_para_env() -> None:
    """Lê GROQ_API_KEY de st.secrets (Streamlit Cloud) para o ambiente, se ainda não estiver definida."""
    if os.environ.get("GROQ_API_KEY"):
        return
    try:
        chave = st.secrets.get("GROQ_API_KEY")
    except Exception:  # sem arquivo secrets.toml
        chave = None
    if chave:
        os.environ["GROQ_API_KEY"] = str(chave)


def _mensagem_de_erro(r: requests.Response) -> str:
    try:
        corpo = r.json()
    except ValueError:
        return f"A API respondeu {r.status_code}."
    if "codigo" in corpo:
        return f"{corpo['mensagem']} — {corpo['dica']}"
    if isinstance(corpo.get("detail"), list):
        return "Dados inválidos — " + "; ".join(
            f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in corpo["detail"]
        )
    return f"A API respondeu {r.status_code}: {corpo.get('detail', corpo)}"


def _servico_chat_local():
    import chat_service  # noqa: PLC0415 — importado só quando a API está fora do ar

    return chat_service


def conversar(mensagem: str, sessao_id: str | None = None) -> tuple[bool, dict | str, str]:
    """Envia uma mensagem ao Assistente ESG. Retorna (ok, resposta_json | mensagem_de_erro, origem)."""
    if _api_ativa():
        try:
            r = chamar_api(
                "POST", "/chat", json={"mensagem": mensagem, "sessao_id": sessao_id}, timeout=TIMEOUT_CHAT_S
            )
        except requests.Timeout:
            return False, "A API demorou demais para responder. Tente novamente.", ORIGEM_API
        except requests.RequestException:
            pass  # cai no serviço local
        else:
            return (True, r.json(), ORIGEM_API) if r.status_code == 200 else (False, _mensagem_de_erro(r), ORIGEM_API)
    cs = _servico_chat_local()
    try:
        return True, cs.servico.responder(mensagem, sessao_id), ORIGEM_LOCAL
    except cs.ServicoLLMError as exc:
        return False, f"{exc} — {exc.dica}", ORIGEM_LOCAL


def obter_insights() -> tuple[bool, dict | str, str]:
    """Leitura executiva (POST /insights ou serviço local). Retorna (ok, resposta | erro, origem)."""
    if _api_ativa():
        try:
            r = chamar_api("POST", "/insights", timeout=TIMEOUT_CHAT_S)
        except requests.Timeout:
            return False, "A API demorou demais para responder. Tente novamente.", ORIGEM_API
        except requests.RequestException:
            pass
        else:
            return (True, r.json(), ORIGEM_API) if r.status_code == 200 else (False, _mensagem_de_erro(r), ORIGEM_API)
    cs = _servico_chat_local()
    try:
        return True, cs.servico.gerar_insights(), ORIGEM_LOCAL
    except cs.ServicoLLMError as exc:
        return False, f"{exc} — {exc.dica}", ORIGEM_LOCAL


def status_chat() -> tuple[dict, str]:
    """Modelo e presença da chave da Groq (nunca o valor da chave)."""
    if _api_ativa():
        try:
            r = chamar_api("GET", "/chat/status")
            r.raise_for_status()
            return r.json(), ORIGEM_API
        except (requests.RequestException, ValueError):
            pass
    return _servico_chat_local().servico.status(), ORIGEM_LOCAL


def limpar_conversa(sessao_id: str | None) -> None:
    """Esquece a memória da sessão na API e no serviço local (silencioso se não existir)."""
    if not sessao_id:
        return
    if _api_ativa():
        try:
            chamar_api("DELETE", f"/chat/{sessao_id}")
        except requests.RequestException:
            pass
    try:
        _servico_chat_local().servico.limpar(sessao_id)
    except ImportError:
        pass


@st.cache_data(ttl=20, show_spinner=False)
def resumo_pipeline() -> list[dict]:
    """Registros em cada etapa do ciclo de dados (lidos dos arquivos do projeto)."""
    raiz = repo.ROOT_DIR

    def linhas(caminho: Path) -> int:
        try:
            return len(pd.read_csv(caminho))
        except (OSError, ValueError, pd.errors.EmptyDataError):
            return 0

    raw = raiz / "Data" / "Raw"
    proc = raiz / "Data" / "Processed"
    txts = len(list((raw / "noticias_txt").glob("*.txt"))) if (raw / "noticias_txt").exists() else 0
    docs, _ = obter_documentos_llm()
    tokens = sum(int(d.get("tokens_estimados", 0)) for d in docs)
    return [
        {"etapa": "1. Coleta", "o_que": "Web scraping (BeautifulSoup/Selenium) e API do IBGE",
         "artefato": "Data/Raw/*.csv, noticias_txt/",
         "volume": f"{linhas(raw / 'projetos_observatorio.csv') + linhas(raw / 'noticias_esg_ods.csv') + linhas(raw / 'causas_observatorio.csv') + txts} registros/arquivos"},
        {"etapa": "2. Preparação", "o_que": "Limpeza, padronização, deduplicação, ids estáveis",
         "artefato": "Data/Processed/*.csv",
         "volume": f"{linhas(proc / 'projetos_sociais.csv') + linhas(proc / 'noticias_processadas.csv') + linhas(proc / 'projetos_enviados.csv')} registros"},
        {"etapa": "3. Corpus para IA", "o_que": "Documentos de texto + metadados (RAG)",
         "artefato": "corpus_llm.jsonl / GET /llm/documentos", "volume": f"{len(docs)} documentos"},
        {"etapa": "4. Modelagem (IA)", "o_que": "Recuperação BM25 + LLM Groq com memória; HF local (TP4)",
         "artefato": "chat_service.py, llm_service.py", "volume": f"≈{tokens} tokens de contexto"},
        {"etapa": "5. Insights", "o_que": "Achados calculados + leitura executiva do LLM",
         "artefato": "insights.py, POST /insights", "volume": "achados + leitura executiva"},
    ]


# --------------------------------------------------------------------------
# Estado de sessão compartilhado entre as páginas
# --------------------------------------------------------------------------
def iniciar_estado() -> None:
    _segredos_para_env()
    if "favoritos" not in st.session_state:
        st.session_state.favoritos = set()
    if "projetos_extras" not in st.session_state:
        st.session_state.projetos_extras = pd.DataFrame(columns=COLUNAS_PROJETO)


def rotulo_origem(origem: str) -> str:
    return "🟢 dados via **API**" if origem == ORIGEM_API else "🟠 dados lidos de **arquivos locais** (API fora do ar)"
