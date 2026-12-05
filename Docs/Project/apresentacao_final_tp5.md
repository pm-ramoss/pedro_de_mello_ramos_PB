# Apresentação e argumentação da solução final — Conecta Impacto (TP5)

Roteiro de ~10 minutos. Cada seção responde a uma pergunta que o professor provavelmente fará:
*qual é o problema, por que cada etapa do ciclo importa, o que a IA acrescenta e como isso se liga
a ESG e aos ODS?*

## 1. O problema (1 min)

Organizações da sociedade civil têm dificuldade de mostrar impacto com dados; doadores e empresas
ESG não têm um canal simples para **descobrir, comparar e priorizar** projetos confiáveis. O custo
de coordenação entre quem tem recursos e quem precisa deles reduz a eficiência do investimento
social — **ODS 17** (parcerias), com foco regional no **ODS 10** (desigualdades).

**Pergunta de negócio:** *como identificar, organizar e apresentar informações confiáveis sobre
projetos sociais para facilitar doação, patrocínio e voluntariado?*

## 2. O ciclo de ciência de dados e por que cada etapa importa (3 min)

| Etapa | O que foi feito | Por que importa para o problema |
|---|---|---|
| **Coleta** | Scraping estático (BeautifulSoup) de projetos, causas e notícias; Selenium para a lista dinâmica; API do IBGE | Sem dados reais e rastreáveis (cada registro tem fonte e link), o assistente não teria nada confiável a dizer |
| **Limpeza e preparação** | Padronização, deduplicação, ids estáveis, schema validado (Pydantic) | Id estável permite citar fontes; schema impede dado ruim entrar via `POST /projetos` |
| **Corpus** | Projetos e notícias viram documentos de texto + metadados (`corpus_llm.jsonl`) | É o "conhecimento" do LLM: ele só pode falar do que está aqui |
| **Serviço** | API FastAPI com 14 rotas e erros padronizados | Desacopla dados, IA e interface; qualquer sistema pode consumir |
| **Modelagem com IA** | Recuperação BM25 + LLM (Groq) + memória conversacional + prompts versionados | Transforma consultas manuais em conversa, mantendo respostas ancoradas nos dados |
| **Insights** | Achados calculados em Python + leitura executiva redigida pelo LLM | Números verificáveis primeiro, linguagem depois: a IA não inventa métricas |
| **Dashboard** | Streamlit: ciclo de dados, indicadores, achados e chat | Entrega o resultado a quem decide, sem exigir conhecimento técnico |

## 3. O que a IA acrescenta (2 min)

- **Memória conversacional (Opção 1):** o usuário encadeia perguntas ("projetos de educação" →
  "algum em SP?" → "qual o ODS dele?"). Duas camadas: últimas 6 trocas literais + resumo das
  mais antigas. A memória também melhora a **busca**: perguntas curtas herdam a anterior.
- **Engenharia de prompts:** papel e público, regra de usar só o contexto, citação por id,
  delimitadores XML, regra anti-injeção, few-shot e baixa temperatura (ver `Code/Modeling/prompts_chat.py`).
- **Por que API (Groq) e não só modelo local:** conversa com memória e citação exige um modelo
  maior que a CPU de um notebook; os modelos locais seguem no resumo e no sentimento, onde
  bastam e nenhum dado sai da máquina. Trade-off assumido: pergunta + documentos vão à Groq.

## 4. Dados reais e insights gerados (2 min)

Mostrar a aba **2 · Indicadores e achados** (números da base atual: 20 projetos, 5 notícias):

- 13 de 17 ODS cobertos; **sem projeto: 9, 13, 14 e 17**.
- O **ODS 17**, que é o ODS principal do projeto, aparece em 3 notícias e em **nenhum** projeto.
- **Centro-Oeste sem projetos**; Norte com 2 de 7 UFs; Nordeste com 4 de 9; SP concentra 50% dos projetos.
- *Recomendação gerada:* priorizar coleta/cadastro de OSCs nessas lacunas e usar os filtros
  por região para direcionar apoio a territórios descobertos (ODS 10).
- **Ressalva dita em voz alta:** é uma amostra curada; os achados descrevem a amostra, não o país.

## 5. Alinhamento com ESG e ODS (1 min)

| Dimensão ESG | Contribuição |
|---|---|
| **S — Social** | Conecta recursos a projetos de educação, saúde, renda, gênero e inclusão |
| **G — Governança** | Respostas rastreáveis (fonte citada), prompts versionados, erros explícitos, chave fora do Git |
| **E — Ambiental** | Projetos de saneamento, energia, reciclagem e vida terrestre catalogados; modelos locais evitam chamadas de nuvem onde não são necessárias |

ODS: **17** (principal), **10** (secundário), além dos 12 ODS dos projetos catalogados.

## 6. Roteiro de demonstração (2 min)

1. Abrir **Dashboard Final → 1 · Ciclo de dados** e percorrer as 5 etapas.
2. Aba **2**: apontar a lacuna de ODS e clicar em **Gerar leitura executiva**.
3. Aba **3**: perguntar *"Quais projetos de educação existem?"*, depois *"E algum deles fica em São Paulo?"*
   e *"Qual o ODS dele?"* — o painel **Memória** mostra as trocas.
4. Perguntar algo que não está nos dados (*"Qual o telefone da Associação Sol para Todos?"*) — o
   assistente deve recusar. Expandir **Fontes consultadas**.
5. Mostrar `GET /docs` (Swagger) com `/chat` e o resultado de `pytest tests -q`.

## 7. Evidências a anexar (preencher)

- [ ] Captura: aba 1 (ciclo de dados)
- [ ] Captura: aba 2 (gráficos e achados)
- [ ] Captura: aba 3 com conversa de 3+ turnos e painel de memória
- [ ] Resultado do roteiro T1–T10 (`Docs/Project/model_report.md`, seção 5.2)
- [ ] Link do app publicado e do repositório

## 8. Perguntas que podem surgir

| Pergunta | Resposta curta |
|---|---|
| Como evita que o LLM invente? | Contexto recuperado + regra "só use o contexto" + citação por id + recusa explícita; recuperação avaliada (Hit@3 = 1,00 em 12 perguntas, conjunto pequeno) |
| A memória cresce sem limite? | Não: 6 trocas literais + resumo; a memória só muda se a chamada ao LLM der certo |
| E se a Groq cair ou a chave faltar? | Erros 503/429/502/504 com dica; o restante do dashboard funciona; histórico preservado |
| Por que BM25 e não embeddings? | Corpus de 25 documentos, sem dependências pesadas e explicável; embeddings são o próximo passo |
| Qual a maior limitação? | Base pequena e qualidade do LLM ainda não medida com amostra grande |
