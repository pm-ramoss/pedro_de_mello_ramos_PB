"""
Avaliação OFFLINE da etapa de recuperação (RAG) do Assistente ESG — TP5.

Não chama LLM nem rede: mede se a busca BM25 (`chat_service.Recuperador`) traz o documento
certo para perguntas escritas à mão, cada uma com o(s) título(s) esperado(s). Como a resposta
do LLM só é tão boa quanto o contexto recebido, essa é a primeira camada de avaliação
(a segunda, com a Groq, está no roteiro de testes de `Docs/Project/model_report.md`).

Métricas: Hit@1, Hit@3, MRR (posição do 1º documento esperado) e, para perguntas SEM
resposta nos dados, a taxa de "abstenção" (nenhum documento recuperado).

Uso (na raiz do projeto):
    python Code/Modeling/avaliar_recuperacao.py [--salvar Docs/Project/avaliacao_recuperacao.csv]
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "Code" / "API"))

import chat_service as cs  # noqa: E402
import repositorio as repo  # noqa: E402

# (pergunta, [trechos de título esperados])  —  lista vazia = a base NÃO tem resposta
CONJUNTO_OURO: list[tuple[str, list[str]]] = [
    ("Quais projetos de educação existem?", ["Escola de Robótica", "Alfabetização"]),
    ("Tem algum projeto sobre energia solar?", ["Energia Solar"]),
    ("Existe projeto de saneamento no Amazonas?", ["Água Limpa"]),
    ("Quero apoiar a igualdade de gênero", ["Mulheres na Tecnologia"]),
    ("Algum projeto em Pernambuco?", ["Mulheres na Tecnologia"]),
    ("Projetos de reciclagem em Minas Gerais", ["Reciclagem Solidária"]),
    ("Tem projeto para idosos e inclusão digital?", ["Inclusão Digital"]),
    ("Saúde mental para jovens no Rio Grande do Sul", ["Saúde Mental"]),
    ("Quais projetos geram renda para mulheres artesãs?", ["Renda Extra"]),
    ("Hortas comunitárias contra a fome", ["Horta Urbana"]),
    ("O que as notícias dizem sobre a conferência nacional dos ODS?", ["Conferência Nacional"]),
    ("Selo ODS universidades", ["Selo-ODS"]),
    ("Qual é o valor mínimo de doação para apoiar um projeto?", []),
    ("Qual o telefone da Associação Sol para Todos?", []),
]


def avaliar(k: int = 3) -> tuple[list[dict], dict]:
    rec = cs.Recuperador(repo.montar_documentos_llm())
    linhas: list[dict] = []
    for pergunta, esperados in CONJUNTO_OURO:
        achados = rec.buscar(pergunta, k)
        titulos = [d["titulo"] for d, _ in achados]
        posicoes = [i for i, t in enumerate(titulos, 1) if any(e.lower() in t.lower() for e in esperados)]
        linhas.append({
            "pergunta": pergunta,
            "esperado": " | ".join(esperados) or "(sem resposta na base)",
            "recuperado": " | ".join(titulos) or "(nada)",
            "posicao_1o_correto": posicoes[0] if posicoes else 0,
            "tem_resposta": bool(esperados),
        })
    com = [l for l in linhas if l["tem_resposta"]]
    sem = [l for l in linhas if not l["tem_resposta"]]
    resumo = {
        "perguntas_com_resposta": len(com),
        "hit@1": sum(l["posicao_1o_correto"] == 1 for l in com) / len(com),
        f"hit@{k}": sum(l["posicao_1o_correto"] > 0 for l in com) / len(com),
        "mrr": sum(1 / l["posicao_1o_correto"] for l in com if l["posicao_1o_correto"]) / len(com),
        "perguntas_sem_resposta": len(sem),
        "abstencao": sum(l["recuperado"] == "(nada)" for l in sem) / len(sem) if sem else None,
    }
    return linhas, resumo


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--salvar", type=Path, help="CSV de saída com o detalhe por pergunta")
    args = ap.parse_args()
    linhas, resumo = avaliar(args.k)
    for l in linhas:
        marca = "✓" if l["posicao_1o_correto"] else ("·" if not l["tem_resposta"] and l["recuperado"] == "(nada)" else "✗")
        print(f"{marca} {l['pergunta']}\n    esperado: {l['esperado']}\n    recuperado: {l['recuperado']}")
    print("\nResumo:")
    for chave, valor in resumo.items():
        print(f"  {chave}: {valor:.2f}" if isinstance(valor, float) else f"  {chave}: {valor}")
    if args.salvar:
        args.salvar.parent.mkdir(parents=True, exist_ok=True)
        with args.salvar.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)
        print(f"\nDetalhe salvo em {args.salvar}")


if __name__ == "__main__":
    main()
