"""Guarda de regressão da recuperação (RAG): roda o conjunto-ouro de Code/Modeling/avaliar_recuperacao.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Code" / "Modeling"))

import avaliar_recuperacao as av  # noqa: E402


def test_recuperacao_acerta_o_conjunto_ouro():
    linhas, resumo = av.avaliar(k=3)
    assert resumo["hit@3"] >= 0.9 and resumo["mrr"] >= 0.8
    assert len(linhas) == len(av.CONJUNTO_OURO)


def test_pergunta_sem_vocabulario_em_comum_nao_recupera_nada():
    linhas, _ = av.avaliar()
    assert next(l for l in linhas if "valor mínimo" in l["pergunta"])["recuperado"] == "(nada)"
