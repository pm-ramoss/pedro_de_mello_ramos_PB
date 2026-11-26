"""Testes dos achados analíticos (determinísticos, sem rede)."""

import insights as ins
import repositorio as repo

STATS = {
    "total_projetos": 4,
    "projetos_por_uf": {"SP": 2, "PE": 1, "AM": 1},
    "projetos_por_causa": {"Educação": 2, "Saúde": 1, "Energia": 1},
    "projetos_por_ods": {"ODS 4 - Educação de Qualidade": 2, "ODS 3 - Saúde e Bem-Estar": 1, "ODS 7 - Energia": 1},
    "noticias_por_ods": {"ODS 17 - Parcerias": 3, "ODS 4 - Educação de Qualidade": 1},
}


def test_matriz_tem_17_linhas_e_soma_certa():
    m = ins.matriz_ods(STATS)
    assert len(m) == 17
    assert next(x for x in m if x["ods"] == 4) == {"ods": 4, "nome": "ODS 4 - Educação de Qualidade", "projetos": 2, "noticias": 1}
    assert next(x for x in m if x["ods"] == 17)["projetos"] == 0


def test_cobertura_regional():
    por = {r["regiao"]: r for r in ins.cobertura_regional(STATS)}
    assert por["Sudeste"]["projetos"] == 2 and por["Nordeste"]["ufs_cobertas"] == 1
    assert por["Sul"]["projetos"] == 0 and por["Centro-Oeste"]["ufs_sem_projeto"] == ["DF", "GO", "MT", "MS"]


def test_achados_principais():
    ids = {a["id"] for a in ins.calcular_achados(STATS)}
    assert {"lacuna_ods", "descompasso_ods_17", "concentracao_uf", "regioes_sem_projeto", "amostra_pequena"} <= ids
    conc = next(a for a in ins.calcular_achados(STATS) if a["id"] == "concentracao_uf")
    assert conc["titulo"].startswith("SP concentra 2 de 4 projetos (50%)")


def test_base_vazia():
    assert ins.calcular_achados({"total_projetos": 0})[0]["id"] == "base_vazia"


def test_com_dados_reais_do_projeto():
    achados = ins.calcular_achados(repo.estatisticas())
    lacuna = next(a for a in achados if a["id"] == "lacuna_ods")
    assert lacuna["titulo"].startswith("12 de 17 ODS")
