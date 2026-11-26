"""
Achados analíticos determinísticos sobre a base do Conecta Impacto (TP5).

Esta é a etapa de *análise* do ciclo de ciência de dados: transforma as contagens de
`repositorio.estatisticas()` em achados verificáveis (lacunas de ODS, concentração
regional, descompasso entre notícias e projetos). Nenhuma chamada de rede é feita aqui.

Os mesmos achados alimentam (i) os gráficos do dashboard e (ii) o prompt de
"leitura executiva" enviado ao LLM — assim o modelo escreve sobre números que já foram
calculados e podem ser conferidos, em vez de inventá-los.
"""

from __future__ import annotations

import re

ODS_NOMES = {
    1: "Erradicação da Pobreza", 2: "Fome Zero", 3: "Saúde e Bem-Estar", 4: "Educação de Qualidade",
    5: "Igualdade de Gênero", 6: "Água Potável e Saneamento", 7: "Energia Limpa e Acessível",
    8: "Trabalho Decente", 9: "Indústria, Inovação e Infraestrutura", 10: "Redução das Desigualdades",
    11: "Cidades Sustentáveis", 12: "Consumo Responsável", 13: "Ação Climática", 14: "Vida na Água",
    15: "Vida Terrestre", 16: "Paz, Justiça e Instituições", 17: "Parcerias",
}

REGIOES = {
    "Norte": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MT", "MS"],
    "Sudeste": ["ES", "MG", "RJ", "SP"],
    "Sul": ["PR", "RS", "SC"],
}

_RE_ODS = re.compile(r"ODS\s*(\d{1,2})", re.IGNORECASE)


def _numero_ods(rotulo: str) -> int | None:
    achado = _RE_ODS.search(rotulo)
    if not achado:
        return None
    n = int(achado.group(1))
    return n if 1 <= n <= 17 else None


def matriz_ods(stats: dict) -> list[dict]:
    """17 linhas (um por ODS) com nº de projetos e de notícias — base do gráfico de cobertura."""
    projetos = {n: 0 for n in range(1, 18)}
    noticias = {n: 0 for n in range(1, 18)}
    for rotulo, qtd in stats.get("projetos_por_ods", {}).items():
        n = _numero_ods(rotulo)
        if n:
            projetos[n] += int(qtd)
    for rotulo, qtd in stats.get("noticias_por_ods", {}).items():
        n = _numero_ods(rotulo)
        if n:
            noticias[n] += int(qtd)
    return [
        {"ods": n, "nome": f"ODS {n} - {ODS_NOMES[n]}", "projetos": projetos[n], "noticias": noticias[n]}
        for n in range(1, 18)
    ]


def cobertura_regional(stats: dict) -> list[dict]:
    """Projetos e UFs cobertas por macrorregião (insumo para o olhar de ODS 10)."""
    por_uf = {uf.upper(): int(q) for uf, q in stats.get("projetos_por_uf", {}).items()}
    linhas = []
    for regiao, ufs in REGIOES.items():
        cobertas = [uf for uf in ufs if por_uf.get(uf, 0) > 0]
        linhas.append({
            "regiao": regiao,
            "projetos": sum(por_uf.get(uf, 0) for uf in ufs),
            "ufs_cobertas": len(cobertas),
            "ufs_total": len(ufs),
            "ufs_sem_projeto": [uf for uf in ufs if uf not in cobertas],
        })
    return linhas


def calcular_achados(stats: dict) -> list[dict]:
    """
    Lista de achados {id, titulo, detalhe}. Só afirma o que os números sustentam; com base
    pequena (poucos projetos) os achados descrevem a *amostra*, não o universo do país.
    """
    achados: list[dict] = []
    total = int(stats.get("total_projetos", 0))
    if total == 0:
        return [{"id": "base_vazia", "titulo": "Base sem projetos",
                 "detalhe": "Não há projetos cadastrados; rode a coleta ou cadastre projetos via API."}]

    # 1) Lacunas de ODS
    matriz = matriz_ods(stats)
    sem_projeto = [m for m in matriz if m["projetos"] == 0]
    cobertos = 17 - len(sem_projeto)
    if sem_projeto:
        lista = "; ".join(f"ODS {m['ods']} ({ODS_NOMES[m['ods']]})" for m in sem_projeto)
        achados.append({
            "id": "lacuna_ods",
            "titulo": f"{cobertos} de 17 ODS têm projetos; {len(sem_projeto)} estão sem cobertura",
            "detalhe": f"ODS sem projeto na base: {lista}.",
        })

    # 2) Notícias sem projeto correspondente (atenção sem oferta)
    descompasso = [m for m in matriz if m["noticias"] > 0 and m["projetos"] == 0]
    for m in descompasso:
        achados.append({
            "id": f"descompasso_ods_{m['ods']}",
            "titulo": f"ODS {m['ods']} tem {m['noticias']} notícia(s) e nenhum projeto",
            "detalhe": (
                f"O tema {ODS_NOMES[m['ods']]} aparece na cobertura coletada, mas não há projeto "
                "catalogado — oportunidade de coleta ou de cadastro de OSCs."
            ),
        })

    # 3) Concentração por UF
    por_uf = {uf.upper(): int(q) for uf, q in stats.get("projetos_por_uf", {}).items()}
    if por_uf:
        uf_top, q_top = max(por_uf.items(), key=lambda kv: kv[1])
        achados.append({
            "id": "concentracao_uf",
            "titulo": f"{uf_top} concentra {q_top} de {total} projetos ({q_top / total:.0%})",
            "detalhe": f"{len(por_uf)} das 27 UFs têm ao menos um projeto na base.",
        })

    # 4) Regiões sem cobertura
    regioes = cobertura_regional(stats)
    vazias = [r["regiao"] for r in regioes if r["projetos"] == 0]
    if vazias:
        achados.append({
            "id": "regioes_sem_projeto",
            "titulo": f"Sem projetos em: {', '.join(vazias)}",
            "detalhe": "Lacuna relevante para ODS 10 (redução das desigualdades regionais).",
        })
    fracas = [r for r in regioes if 0 < r["projetos"] and r["ufs_cobertas"] < r["ufs_total"] / 2]
    if fracas:
        achados.append({
            "id": "regioes_cobertura_parcial",
            "titulo": "Cobertura parcial: " + ", ".join(
                f"{r['regiao']} ({r['ufs_cobertas']}/{r['ufs_total']} UFs)" for r in fracas
            ),
            "detalhe": "Menos da metade das UFs dessas regiões tem projeto catalogado.",
        })

    # 5) Causa predominante
    por_causa = {c: int(q) for c, q in stats.get("projetos_por_causa", {}).items()}
    if por_causa:
        causa, q = max(por_causa.items(), key=lambda kv: kv[1])
        empatadas = [c for c, v in por_causa.items() if v == q]
        if len(empatadas) == 1:
            titulo = f"Causa mais frequente: {causa} ({q} de {total})"
        else:
            titulo = f"Causas mais frequentes (empate com {q}): {', '.join(sorted(empatadas))}"
        achados.append({
            "id": "causa_predominante",
            "titulo": titulo,
            "detalhe": f"A base tem {len(por_causa)} causas distintas; as demais aparecem com menos projetos.",
        })

    # 6) Ressalva de amostra
    if total < 30:
        achados.append({
            "id": "amostra_pequena",
            "titulo": f"Amostra pequena ({total} projetos)",
            "detalhe": "Percentuais e rankings descrevem esta amostra curada e não o universo de projetos do país.",
        })
    return achados


def achados_como_texto(achados: list[dict]) -> str:
    return "\n".join(f"- {a['titulo']}. {a['detalhe']}" for a in achados)
