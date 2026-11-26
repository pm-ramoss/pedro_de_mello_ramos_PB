"""Testes HTTP das rotas do Assistente ESG (requer fastapi e httpx instalados; Groq simulada)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from chat_service import ServicoChat  # noqa: E402
from helpers_chat import DOCS, STATS, HttpFalso, RespostaFalsa  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_chave_de_teste")
    monkeypatch.setattr(ServicoChat, "_carregar_env", staticmethod(lambda: None))
    srv = ServicoChat(
        http_post=HttpFalso(), fonte_documentos=lambda: DOCS, fonte_estatisticas=lambda: STATS,
        max_trocas=4, timeout_s=2, pausa=lambda s: None,
    )
    monkeypatch.setattr(main, "servico_chat", srv)
    return TestClient(main.app)


def test_chat_cria_sessao_e_mantem_memoria(client):
    r1 = client.post("/chat", json={"mensagem": "Quais projetos de educação existem?"})
    assert r1.status_code == 200
    corpo = r1.json()
    assert corpo["turno"] == 1 and corpo["fontes"][0]["id"] == "projeto-aaa"
    r2 = client.post("/chat", json={"mensagem": "E em SP?", "sessao_id": corpo["sessao_id"]})
    assert r2.json()["turno"] == 2 and r2.json()["memoria"]["trocas_literais"] == 2


def test_historico_e_delete(client):
    sid = client.post("/chat", json={"mensagem": "educação"}).json()["sessao_id"]
    h = client.get(f"/chat/{sid}/historico").json()
    assert [m["papel"] for m in h["mensagens"]] == ["usuario", "assistente"]
    assert client.delete(f"/chat/{sid}").status_code == 204
    assert client.delete(f"/chat/{sid}").status_code == 404
    assert client.get(f"/chat/{sid}/historico").json()["codigo"] == "sessao_nao_encontrada"


def test_validacao_422(client):
    assert client.post("/chat", json={"mensagem": ""}).status_code == 422
    assert client.post("/chat", json={"mensagem": "oi", "sessao_id": "a b/c"}).status_code == 422


def test_sem_chave_503_padronizado(client, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY")
    r = client.post("/chat", json={"mensagem": "educação"})
    assert r.status_code == 503 and r.json()["codigo"] == "chave_groq_ausente" and r.json()["dica"]


def test_status_nao_expoe_a_chave(client):
    corpo = client.get("/chat/status").json()
    assert corpo["chave_configurada"] is True and "gsk_" not in str(corpo)


def test_insights(client, monkeypatch):
    monkeypatch.setattr(main.servico_chat, "_http_post", HttpFalso(RespostaFalsa(texto="Leitura.")))
    r = client.post("/insights")
    assert r.status_code == 200 and r.json()["texto"] == "Leitura." and r.json()["achados"]
