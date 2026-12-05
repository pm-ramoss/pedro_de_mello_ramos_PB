# Exit Report (TDSP) — Conecta Impacto (entrega final, TP5)

Artefato do estágio **5. Customer Acceptance** do TDSP: o que foi entregue, como atende ao
problema de negócio, o que ficou de fora e como dar continuidade.

## 1. Resumo executivo

O **Conecta Impacto** ajuda doadores, empresas com agenda ESG e OSCs a descobrir e priorizar
projetos sociais alinhados à Agenda 2030. Ao longo de cinco etapas, o projeto percorreu o ciclo
completo de ciência de dados: **coleta** (scraping estático e dinâmico, API do IBGE) →
**preparação** (limpeza, ids estáveis, corpus) → **serviço** (API FastAPI) → **modelagem com IA**
(LLM local para resumo/sentimento; LLM via Groq com memória conversacional) → **insights**
(achados calculados + leitura executiva) → **dashboard interativo** (Streamlit).

## 2. Entregas por etapa

| Etapa | Entrega principal |
|---|---|
| TP1 | Problema, ODS, Project Charter, Data Summary Report (esboço), demo estática |
| TP2 | Interface em abas, scraping BeautifulSoup, cache/sessão, upload/download, Git |
| TP3 | App multipágina, API FastAPI (GET/POST), Selenium, corpus para LLMs |
| TP4 | LLM local (resumo e sentimento) em `POST /processar_texto`, Response Models, erros HTTP |
| **TP5** | **Dashboard Final + Assistente ESG** (memória conversacional com Groq e RAG), `POST /chat`, `POST /insights`, achados automáticos, Model Report, avaliação da recuperação |

## 3. Caminho escolhido no TP5 e justificativa

**Opção 1 — memória conversacional.** Dos três caminhos do enunciado, é o que melhor responde ao
requisito de "interagir com os dados em tempo real": o usuário investiga a base por perguntas
encadeadas ("projetos de educação" → "algum em SP?" → "qual o ODS dele?"), algo que filtros
fixos não fazem. Também fecha o caso de uso de Q&A deixado em aberto no TP3 (`Docs/Project/preparacao_llm.md`).
Resumo e agentes não foram escolhidos: o resumo já existia (TP4) e o agente exigiria uma base
maior para decidir algo com sentido.

## 4. Resultado frente aos KPIs do Project Charter

| Indicador | Meta | Resultado final | Situação |
|---|---|---|---|
| Projetos catalogados | ≥ 100 | 20 curados + cadastros via API/upload | **Não atingida** (limitação de escala da coleta) |
| ODS cobertos | ≥ 8 | 13 de 17 | Atingida |
| UFs representadas | ≥ 10 | 10 | Atingida |
| Fontes integradas | ≥ 3 | 3 externas + API própria | Atingida |
| App funcional e pronto para deploy | — | Multipágina, com contingência sem API | Atingida (URL pública: ver seção 7) |
| Qualidade dos dados | ≥ 90 % completos | 100 % na base curada | Atingida |
| Rotas documentadas | ≥ 2 (GET e POST) | 14 rotas | Atingida |
| LLM integrado | ≥ 1 tarefa | Resumo, sentimento (local) e chat com memória (Groq) | Atingida |
| (novo) Recuperação do chat | Documento certo no top-3 | Hit@3 = 1,00 em 12 perguntas (conjunto pequeno, do autor) | Atingida, com ressalva |
| (novo) Qualidade das respostas do LLM | Roteiro T1–T10 aprovado | Executado em 03/12/2026 na base de 10 projetos: 7 aprovados e 3 parciais (T2, T9, T10); reteste na base ampliada pendente (`Docs/Project/model_report.md`, seção 5.2) | Atingida, com ressalvas |

## 4.1 O que os dados mostram (achados do dashboard)

Calculados por `Code/API/insights.py` sobre a base atual (20 projetos, 5 notícias):

- 13 de 17 ODS têm projeto; **sem cobertura: 9, 13, 14 e 17**.
- O **ODS 17** — o ODS principal do próprio projeto — tem 3 notícias e nenhum projeto catalogado.
- **Centro-Oeste sem projetos**; Norte com 2 de 7 UFs e Nordeste com 4 de 9 (relevante ao ODS 10).
- 10 de 27 UFs cobertas; SP concentra 10 de 20 projetos (50%); entre 18 causas, *Educação* e *Meio Ambiente* lideram, com 2 projetos cada.
- Todos esses números descrevem a **amostra curada**, não o universo de projetos do Brasil.

## 5. Limitações conhecidas

1. Base pequena (20 projetos, 5 notícias): conclusões são ilustrativas.
2. Qualidade das respostas do LLM medida com a Groq real em um roteiro de 10 testes (7 aprovados, 3 parciais); as falhas conhecidas (referência imprecisa no T2 e atribuição indevida ao usuário no T9) estão em `Docs/Project/model_report.md`, seção 6.
3. Memória das conversas só em RAM; reiniciar a API apaga as sessões.
4. Recuperação lexical (BM25) não entende sinônimos.
5. Dados do chat saem para a Groq (públicos, mas ver aviso sobre `POST /projetos`).
6. A API não tem autenticação nem controle de taxa.
7. Persistência em CSV; sem banco de dados.
8. Execução do scraping dinâmico (Selenium) não registrada no Data Summary Report.

## 6. Próximos passos recomendados

1. Ampliar a coleta (scraping agendado) até a meta de 100 projetos e preencher o Centro-Oeste e o Norte.
2. Trocar BM25 por embeddings (busca semântica) e avaliar com um conjunto-ouro maior e independente.
3. Persistir sessões e feedback do usuário em banco de dados.
4. Classificação automática de projetos por ODS e motor de matching doador × projeto (o agente da Opção 3).
5. Autenticação, limite de taxa e monitoramento de custo/tokens.

## 7. Itens a preencher pelo autor antes da entrega

| Item | Onde |
|---|---|
| URL pública do app (Streamlit Community Cloud) e do repositório GitHub | `README.md`, seção 1 |
| Resultados do roteiro T1–T10 com a Groq real | `Docs/Project/model_report.md`, seção 5.2 |
| Tabela de testes dos modelos locais (TP4) | `Docs/Project/escolha_modelo_llm.md`, seção 8 |
| Capturas de tela do dashboard para a apresentação | `Docs/Project/apresentacao_final_tp5.md`, seção 7 |

## 8. Aceite

| Papel | Nome | Data | Aceite |
|---|---|---|---|
| Autor / Data Scientist | pedro_de_mello_ramos | | |
| Professor(a) / patrocinador acadêmico | | | |
