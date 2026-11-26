# Organização do Projeto: CRISP-DM x TDSP

## 1. Por que usar os dois frameworks?

- **CRISP-DM** (Cross-Industry Standard Process for Data Mining) fornece o ciclo
  conceitual do trabalho analítico: entendimento do negócio → entendimento dos dados →
  preparação → modelagem → avaliação → implantação. É usado aqui como **guia
  metodológico** do raciocínio analítico.
- **TDSP** (Team Data Science Process, Microsoft) fornece a **estrutura operacional de
  projeto**: papéis, artefatos padronizados (Project Charter, Data Summary Report,
  Model Report), organização de diretórios e ciclo de vida com fases iterativas. É usado
  aqui como o **framework de execução e organização** do repositório.

Na prática, cada fase do CRISP-DM é executada dentro de uma fase equivalente do TDSP,
que por sua vez determina onde os artefatos ficam versionados neste repositório.

## 2. Mapeamento de fases

| CRISP-DM | TDSP (ciclo de vida) | Artefato(s) TDSP | Neste projeto |
|---|---|---|---|
| Business Understanding | 1. Business Understanding | Project Charter | `Docs/Project/project_charter.md` |
| Data Understanding | 2. Data Acquisition & Understanding | Data Summary Report, Data Quality Report | `Docs/DataReport/data_summary_report.md` |
| Data Preparation | 2. Data Acquisition & Understanding | Scripts de ETL/limpeza | `Code/DataAcquisition/`, `Code/DataPreparation/` |
| Modeling | 3. Modeling | Feature sets, Model Report | `Docs/Project/model_report.md`; `Code/API/chat_service.py` (TP5: RAG + memória + Groq), `llm_service.py` (TP4: resumo/sentimento locais), prompts em `Code/Modeling/prompts_chat.py` e `prompts_llm.py` |
| Evaluation | 3. Modeling | Model Performance Report | `Code/Modeling/avaliar_recuperacao.py` (Hit@k, MRR), `tests/`, roteiro T1–T10 em `model_report.md` |
| Deployment | 4. Deployment | App + API implantáveis | `app.py` + `app_pages/` (Streamlit multipágina; **Dashboard Final** no TP5), `Code/API/` (FastAPI), `.env.example` |
| — | 5. Customer Acceptance | Exit Report | `Docs/Project/exit_report.md` e `apresentacao_final_tp5.md` (TP5) |

## 3. Papéis TDSP aplicados ao projeto (trabalho individual/acadêmico)

Como o projeto é conduzido academicamente (possivelmente por um aluno ou pequeno grupo),
os papéis do TDSP — *Group Manager, Team Lead, Project Lead, Data Scientist* — são
acumulados pelo(s) responsável(is) pelo projeto, mas as responsabilidades de cada papel
seguem sendo observadas nos artefatos correspondentes:

- **Project Lead:** mantém o Project Charter e o cronograma atualizados.
- **Data Scientist:** responsável pela coleta (`Code/DataAcquisition`), preparação
  (`Code/DataPreparation`), modelagem (`Code/Modeling`) e pelo Data Summary Report.

## 4. Estado do ciclo de vida (entrega final — TP5)

- ✅ Business Understanding — Project Charter revisado no TP3 (problema reavaliado com
  FastAPI/Selenium).
- ✅ Data Acquisition & Understanding — scraping estático e dinâmico, API própria e
  corpus para LLMs; Data Summary Report revisado.
- ✅ Modeling — TP4: resumo e sentimento locais; **TP5: Assistente ESG com memória conversacional** (BM25 + Groq), prompts versionados e Model Report. Pendente: medir a qualidade das respostas com a Groq real (roteiro T1–T10) e classificação por ODS.
- ✅ Deployment — **Dashboard Final** + API FastAPI, com contingência sem API; URL pública a preencher pelo autor.
- ✅ Customer Acceptance — Exit Report e roteiro de apresentação (TP5); campo de aceite a assinar.

## 5. Ciclo de dados no TP5 (visão ponta a ponta)

| Fase TDSP | Etapa do ciclo | Artefato / código |
|---|---|---|
| Business Understanding | Problema e ODS | `project_charter.md` (seções 2, 5 e 11) |
| Data Acquisition & Understanding | Coleta (API, scraping) e relatório | `Code/DataAcquisition/`, `data_summary_report.md` (seção 7) |
| Data Preparation | Limpeza, ids, corpus | `Code/DataPreparation/`, `corpus_llm.jsonl` |
| Modeling | Recuperação + LLM + memória + prompts | `chat_service.py`, `prompts_chat.py`, `model_report.md` |
| Evaluation | Recuperação medida; roteiro do LLM | `avaliar_recuperacao.py`, `model_report.md` (5.1–5.3) |
| Deployment | API + dashboard | `main.py`, `app_pages/dashboard_final.py` |
| Customer Acceptance | Argumentação e aceite | `exit_report.md`, `apresentacao_final_tp5.md` |

