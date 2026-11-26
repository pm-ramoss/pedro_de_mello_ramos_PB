"""Dashboard Final (TP5) — do dado ao insight, com o Assistente ESG (memória conversacional)."""

import pandas as pd
import streamlit as st

import app_chat
import app_utils as utils
import insights as ins

st.title("📈 Dashboard Final — do dado ao insight")
st.caption(
    "Ciclo completo de ciência de dados do **Conecta Impacto**: coleta → preparação → corpus → "
    "modelagem com IA → insights e conversa sobre os dados."
)

stats, origem = utils.obter_estatisticas()
st.caption(utils.rotulo_origem(origem))

aba_ciclo, aba_ind, aba_chat = st.tabs(["1 · Ciclo de dados", "2 · Indicadores e achados", "3 · Assistente ESG (IA)"])

# ------------------------------------------------------------------ 1. ciclo
with aba_ciclo:
    etapas = utils.resumo_pipeline()
    cols = st.columns(len(etapas))
    for col, e in zip(cols, etapas):
        with col:
            st.markdown(f"**{e['etapa']}**")
            st.caption(e["o_que"])
            st.markdown(f"`{e['volume']}`")
    st.dataframe(
        pd.DataFrame(etapas).rename(columns={"etapa": "Etapa", "o_que": "O que acontece", "artefato": "Artefato", "volume": "Volume"}),
        hide_index=True,
    )
    st.info(
        "**Como a IA entra no ciclo:** os documentos preparados na etapa 3 são recuperados por relevância (BM25) "
        "e enviados ao LLM como contexto; o modelo só pode responder com esses dados e cita os ids dos documentos. "
        "Na etapa 5, os achados são calculados em Python e o LLM apenas os redige em linguagem executiva."
    )
    st.code(
        "Pergunta ──► recuperação BM25 (corpus) ──► prompt [regras + indicadores + memória + contexto]\n"
        "                                              │\n"
        "                                    LLM (Groq) ──► resposta + fontes\n"
        "                                              │\n"
        "                        memória: últimas trocas + resumo das antigas",
        language="text",
    )

# ------------------------------------------------------------------ 2. indicadores
with aba_ind:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Projetos", stats["total_projetos"])
    m2.metric("ODS cobertos", f"{stats['n_ods']} / 17")
    m3.metric("UFs com projeto", f"{stats['n_ufs']} / 27")
    m4.metric("Notícias", stats["total_noticias"])

    matriz = pd.DataFrame(ins.matriz_ods(stats))
    regional = pd.DataFrame(ins.cobertura_regional(stats))

    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Cobertura dos 17 ODS: projetos × notícias**")
        graf = matriz.assign(ODS=matriz["ods"].map(lambda n: f"{n:02d}")).set_index("ODS")[["projetos", "noticias"]]
        st.bar_chart(graf)
        st.caption("ODS com barra zerada em *projetos* são lacunas da base.")
    with g2:
        st.markdown("**Projetos por macrorregião**")
        st.bar_chart(regional.set_index("regiao")["projetos"])
        st.caption("Regiões sem barra não têm projeto catalogado (relevante ao ODS 10).")

    st.subheader("Achados calculados")
    for a in ins.calcular_achados(stats):
        st.markdown(f"- **{a['titulo']}.** {a['detalhe']}")

    st.subheader("Leitura executiva com IA")
    st.caption("O LLM redige recomendações a partir dos achados acima — ele não calcula os números.")
    if st.button("✨ Gerar leitura executiva", type="primary"):
        with st.spinner("Gerando com o modelo…"):
            ok, resp, _ = utils.obter_insights()
        if ok:
            st.session_state["insights_ia"] = resp
        else:
            st.session_state.pop("insights_ia", None)
            st.error(resp)
    if st.session_state.get("insights_ia"):
        resp = st.session_state["insights_ia"]
        st.markdown(resp["texto"])
        st.caption(f"{resp['modelo']} · {resp['tempo_ms']} ms · {resp['uso_tokens']['total_tokens']} tokens")

    st.subheader("Explorar os projetos")
    f1, f2 = st.columns(2)
    causa = f1.selectbox("Causa", ["(todas)", *sorted(stats["projetos_por_causa"])])
    uf = f2.selectbox("UF", ["(todas)", *sorted(stats["projetos_por_uf"])])
    projetos, _ = utils.obter_projetos(
        causa=None if causa == "(todas)" else causa, uf=None if uf == "(todas)" else uf
    )
    st.dataframe(
        projetos[["nome_projeto", "organizacao", "causa", "ods_relacionado", "cidade", "uf"]], hide_index=True
    )

# ------------------------------------------------------------------ 3. chat
with aba_chat:
    st.subheader("💬 Converse com os dados")
    app_chat.renderizar_chat()
