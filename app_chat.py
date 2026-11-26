"""
Componente de chat do Assistente ESG (TP5), reutilizado pelo Dashboard Final.

Mostra o histórico da conversa, o estado da memória (trocas literais x resumo) e as fontes
(documentos do corpus) citadas em cada resposta. O id da sessão fica em `st.session_state`
e é reenviado a cada mensagem — é ele que faz a API lembrar a conversa.
"""

from __future__ import annotations

import streamlit as st

import app_utils as utils

SUGESTOES = [
    "Quais projetos de educação existem?",
    "E algum deles fica em São Paulo?",
    "Quais ODS ainda não têm projeto na base?",
    "O que as notícias dizem sobre a Agenda 2030?",
]


def _iniciar() -> None:
    st.session_state.setdefault("chat_sessao_id", None)
    st.session_state.setdefault("chat_msgs", [])
    st.session_state.setdefault("chat_memoria", None)


def _nova_conversa() -> None:
    utils.limpar_conversa(st.session_state.chat_sessao_id)
    st.session_state.chat_sessao_id = None
    st.session_state.chat_msgs = []
    st.session_state.chat_memoria = None


def _mostrar_fontes(fontes: list[dict]) -> None:
    if not fontes:
        st.caption("Nenhum documento relevante foi recuperado para esta pergunta.")
        return
    with st.expander(f"📎 Fontes consultadas ({len(fontes)})"):
        for f in fontes:
            ref = f"[{f['titulo']}]({f['link']})" if f.get("link") else f["titulo"]
            st.markdown(f"- `{f['id']}` · {f['tipo']} · {ref} · relevância {f['score']}")


def _painel_memoria(col) -> None:
    mem = st.session_state.chat_memoria
    with col:
        st.markdown("**🧠 Memória da conversa**")
        if not mem:
            st.caption("Vazia. A memória se forma a partir da primeira pergunta.")
        else:
            st.metric("Trocas literais", f"{mem['trocas_literais']} / {mem['max_trocas_literais']}")
            st.metric("Trocas resumidas", mem["trocas_resumidas"])
            st.caption(f"Sessão `{st.session_state.chat_sessao_id}`")
            if mem["resumo"]:
                with st.expander("Resumo acumulado"):
                    st.write(mem["resumo"])
            else:
                st.caption("O resumo aparece quando a janela de trocas literais estoura.")
        st.button("🧹 Nova conversa", on_click=_nova_conversa, key="chat_nova")


def renderizar_chat() -> None:
    _iniciar()
    status, origem = utils.status_chat()
    st.caption(
        f"Modelo `{status['modelo']}` (Groq) · {utils.rotulo_origem(origem)} · "
        "respostas ancoradas nos projetos e notícias coletados."
    )
    if not status["chave_configurada"]:
        st.warning(
            "A chave da Groq não está configurada. Copie `.env.example` para `.env`, preencha "
            "`GROQ_API_KEY` (crie em console.groq.com/keys) e reinicie. No Streamlit Cloud, use "
            "*Secrets*. O restante do dashboard funciona sem a chave."
        )

    col_chat, col_mem = st.columns([3, 1])
    _painel_memoria(col_mem)

    with col_chat:
        if not st.session_state.chat_msgs:
            st.info("Faça uma pergunta ou use uma sugestão. Tente encadear perguntas: o assistente lembra das anteriores.")
        for m in st.session_state.chat_msgs:
            with st.chat_message("user" if m["papel"] == "usuario" else "assistant"):
                st.markdown(m["conteudo"])
                if m["papel"] == "assistente":
                    _mostrar_fontes(m.get("fontes", []))
                    if m.get("meta"):
                        st.caption(m["meta"])

        sugerida = None
        colunas = st.columns(len(SUGESTOES))
        for i, (col, texto) in enumerate(zip(colunas, SUGESTOES)):
            if col.button(texto, key=f"chat_sug_{i}", use_container_width=True):
                sugerida = texto
        pergunta = st.chat_input("Pergunte sobre projetos, ODS, regiões ou notícias…", key="chat_entrada") or sugerida

        if pergunta:
            with st.chat_message("user"):
                st.markdown(pergunta)
            with st.chat_message("assistant"):
                with st.spinner("Consultando os dados e o modelo…"):
                    ok, resposta, origem_resp = utils.conversar(pergunta, st.session_state.chat_sessao_id)
                if not ok:
                    st.error(resposta)
                    return
            uso = resposta["uso_tokens"]["total_tokens"]
            st.session_state.chat_sessao_id = resposta["sessao_id"]
            st.session_state.chat_memoria = resposta["memoria"]
            st.session_state.chat_msgs.append({"papel": "usuario", "conteudo": pergunta})
            st.session_state.chat_msgs.append({
                "papel": "assistente",
                "conteudo": resposta["resposta"],
                "fontes": resposta["fontes"],
                "meta": f"{resposta['modelo']} · {resposta['tempo_ms']} ms · {uso} tokens · turno {resposta['turno']}",
            })
            st.rerun()
