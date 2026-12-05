# Data Summary Report — Conecta Impacto (Versão final — TP5)

Este documento relaciona as fontes de dados do projeto **Conecta Impacto**, com o tipo
de dado, formato, forma de coleta e objetivo de uso, e apresenta o Data Quality Report
das coletas executadas até o TP3. **Novidades do TP3** estão marcadas nas tabelas e
resumidas na seção 5; a **seção 7 (TP5)** mostra como os dados coletados foram integrados e
usados ao longo de todo o ciclo, da coleta ao insight gerado por IA.

## 1. Fontes de dados

| # | Fonte | Tipo de dado | Formato | Forma de coleta | Objetivo de uso |
|---|---|---|---|---|---|
| 1 | [Observatório do Terceiro Setor — Projetos Sociais](https://observatorio3setor.org.br/carrossel/lista-conheca-projetos-sociais-de-15-causas-diferentes/) | Catálogo de projetos sociais por causa (nome, causa, organização, descrição, link) | HTML (página web) | Web Scraping (`BeautifulSoup`/`requests`) — `Code/DataAcquisition/scraping_observatorio.py` | Base principal de projetos sociais a serem catalogados e classificados por ODS |
| 2 | Observatório do Terceiro Setor — Lista de causas sociais | Lista numerada de 15 causas sociais (taxonomia) | HTML (página web) | Web Scraping (`BeautifulSoup`) — `Code/DataAcquisition/scraping_causas_sociais.py` **(novo — TP2)** | Padronizar a taxonomia de causas usada para classificar os projetos |
| 3 | Portais de notícias sobre ESG / Agenda 2030 (ex.: Portal Tela, Atlas Público, Radar Digital Brasília, Folha de Pernambuco, SECOM UnB) | Notícias e artigos sobre ESG, ODS e Agenda 2030 no Brasil | HTML (página web) | Web Scraping (`BeautifulSoup`) — `Code/DataAcquisition/scraping_noticias_esg.py` **(novo — TP2)** | Alimentar a aba de notícias, gerar nuvem de palavras e estatísticas básicas de texto |
| 4 | API do IBGE — Localidades / SIDRA | Indicadores socioeconômicos por município/UF (ex.: população estimada) | JSON (API REST) | Requisição HTTP (`requests`) — `Code/DataAcquisition/coleta_ibge.py` | Contextualizar geograficamente os projetos sociais e apoiar priorização por regiões com maior desigualdade (ODS 10) |
| 5 | Dados internos gerados pelo projeto (dataset consolidado) | Projetos sociais + notícias, já limpos e padronizados | CSV | Gerado por `Code/DataPreparation/preparar_dados.py` | Alimentar as abas "Projetos Sociais" e "Notícias & Nuvem de Palavras" da aplicação |
| 6 | Upload de CSV / cadastro pelo próprio usuário **(TP2; persistente no TP3)** | Projetos sociais adicionais, no mesmo schema da base | CSV | Upload ou formulário no app → `POST /projetos` → `Data/Processed/projetos_enviados.csv` | Complementar a base de projetos sem alterar código e sem perder os dados ao fim da sessão |
| 7 | Observatório do Terceiro Setor — lista de causas, **renderizada dinamicamente** **(novo — TP3)** | Mesma taxonomia de 15 causas, agora com o conteúdo carregado por JavaScript | HTML renderizado (DOM final) | Web Scraping dinâmico (`Selenium` + Chrome headless; parser BeautifulSoup reaproveitado) — `Code/DataAcquisition/scraping_dinamico_selenium.py` | Completar as 8 causas que o scraping estático não alcança; script opcional (ver seção 4) |
| 8 | API do próprio projeto (FastAPI) **(novo — TP3)** | Visão unificada dos dados de projetos, notícias, estatísticas e documentos para LLM | JSON (API REST) | `Code/API/main.py`, lendo os CSVs de `Data/Processed/` | Fonte única consumida pelo app Streamlit e por clientes externos |
| 9 | Corpus para LLMs **(novo — TP3)** | Projetos + notícias convertidos em documentos de texto com metadados e estimativa de tokens | JSON Lines | `Code/DataPreparation/preparar_corpus_llm.py` → `Data/Processed/corpus_llm.jsonl` | Insumo dos casos de uso de LLM do TP4; **no TP5 é o conhecimento do Assistente ESG** (recuperação BM25 → contexto do prompt) |

## 2. Data Quality Report (coletas executadas até o TP3)

| Dataset | Arquivo | Registros | Colunas essenciais sem valores faltantes | Observações |
|---|---|---|---|---|
| Projetos sociais (base curada) | `Data/Processed/projetos_sociais.csv` | 20 (10 do TP1 + 10 da etapa final) | 100% (`nome_projeto`, `causa`, `uf`) | Os 10 primeiros vêm da amostra do TP1 e servem de entrada do pipeline `preparar_dados.py`. Os 10 acrescentados na etapa final (um por causa das 15 ainda sem cobertura) são organizações reais, **pesquisadas manualmente na web** (não coletadas por scraping); cada linha traz a `fonte` e o `link` consultados. Mapeamento causa → projeto na seção 2.1. |
| Causas sociais (scraping) | `Data/Raw/causas_observatorio.csv` | 7 de 15 esperadas | 100% | A página do Observatório limita a exibição inicial da lista numerada; os 7 primeiros itens foram extraídos com sucesso. O script cai em lista de contingência (`CAUSAS_FALLBACK`) caso a página fique indisponível. |
| Notícias ESG/ODS (scraping) | `Data/Raw/noticias_esg_ods.csv` + `Data/Raw/noticias_txt/*.txt` | 5 | 100% (`titulo`, `resumo`, `url`) | Coletadas de 5 fontes distintas; corpus de texto usado para nuvem de palavras tem 321 palavras (196 únicas). |
| Notícias processadas | `Data/Processed/noticias_processadas.csv` | 5 | 100% | Gerado por `preparar_dados.py noticias`, com deduplicação por `titulo`+`url` e normalização de data. |
| Projetos enviados via API/upload **(TP3)** | `Data/Processed/projetos_enviados.csv` | 0 na entrega (arquivo criado no primeiro `POST`) | 100% por construção | O schema Pydantic exige nome, organização, causa e UF válida; link, se informado, deve ser http(s); duplicados (nome + link) retornam 409. |
| Corpus para LLMs **(TP3)** | `Data/Processed/corpus_llm.jsonl` | 25 documentos (20 projetos + 5 notícias), ≈ 2 057 tokens estimados | 100% | Estimativa de ~4 caracteres/token (aproximação; depende do tokenizador). Corpus pequeno: suficiente para testar pipelines, não para avaliar qualidade de modelos. |
| Causas (scraping dinâmico) **(TP3)** | `Data/Raw/causas_observatorio_dinamico.csv` | **15 de 15** (executado em 03/12/2026) | 100% | O Selenium obteve as 15 causas que o scraping estático não alcançou (7). A execução devolveu 16 linhas: a 1ª era um bloco com a lista inteira concatenada e deslocava a numeração; foi removida, a ordem refeita de 1 a 15 e `extrair_causas` ganhou um filtro para ignorar esse bloco (testado em HTML sintético; não reexecutado no site). |

### 2.1 Uso das 15 causas na ampliação da base

As 15 causas de `Data/Raw/causas_observatorio_dinamico.csv` orientaram a ampliação: cada causa sem projeto
recebeu um. Os projetos novos usam o **nome exato da causa** na coluna `causa`; os 10 do TP1 mantêm os
rótulos antigos (por isso a base tem 18 valores distintos de `causa`).

| # | Causa (taxonomia do Observatório) | Projeto(s) na base |
|---|---|---|
| 1 | Combate ao abuso infantil e apoio às vítimas | Programa Na Mão Certa (Childhood Brasil) — **novo** |
| 2 | Educação de crianças e jovens | Escola de Robótica Comunitária; Alfabetização de Jovens e Adultos (TP1) |
| 3 | Crianças desaparecidas | Rede de apoio a famílias de desaparecidos (Mães da Sé) — **novo** |
| 4 | Apoio a mulheres vítimas de violência | Formação de multiplicadoras contra a violência doméstica (Instituto Maria da Penha) — **novo** |
| 5 | Empoderamento feminino | Mulheres na Tecnologia (TP1) |
| 6 | Combate à desigualdade racial | Geledés – Instituto da Mulher Negra — **novo** |
| 7 | Apoio a pessoas em situação de rua | Vila Reencontro (AVSI Brasil) — **novo** |
| 8 | Combate à pobreza | Renda Extra para Artesãs (TP1) |
| 9 | Inclusão de refugiados | Abraço Cultural (Adus e Atados) — **novo** |
| 10 | Inclusão de pessoas com deficiência | Serviço de Apoio à Inclusão e cursos profissionalizantes (Fundação Dorina Nowill) — **novo** |
| 11 | Apoio a dependentes químicos | Comunidade terapêutica Fazenda da Esperança — **novo** |
| 12 | Acolhimento e melhora da qualidade de vida de idosos | Inclusão Digital na Terceira Idade (TP1) |
| 13 | Defesa dos direitos indígenas | Hutukara Associação Yanomami — **novo** |
| 14 | Preservação do meio ambiente | Horta Urbana Sustentável; Reciclagem Solidária (TP1) |
| 15 | Ajuda a animais abandonados | Abrigos e feiras de adoção Cão Sem Dono — **novo** |

Os projetos de Saneamento, Saúde e Energia do TP1 não correspondem a nenhuma das 15 causas e foram mantidos.
Os ODS dos projetos novos são atribuídos pelo autor a partir da descrição; para animais abandonados não há meta
de ODS específica e o vínculo com o ODS 15 é por analogia.

## 3. Amostra utilizada na aplicação

A aplicação usa, por padrão, `Data/Processed/projetos_sociais.csv` (gerado a partir da
amostra do TP1 pelo pipeline de preparação) e cai de volta para
`SampleData/projetos_sociais_sample.csv` caso o arquivo processado não exista — o que
mantém a aplicação funcional mesmo antes de rodar os scripts de coleta. Estrutura de
colunas do dataset de projetos:

| Coluna | Descrição |
|---|---|
| `nome_projeto` | Nome do projeto social |
| `organizacao` | Organização/OSC responsável |
| `causa` | Causa social principal (ex.: educação, meio ambiente, saúde) |
| `ods_relacionado` | ODS(s) da Agenda 2030 relacionado(s) ao projeto |
| `cidade` | Cidade de atuação |
| `uf` | Unidade federativa |
| `descricao` | Descrição curta do projeto |
| `fonte` | Fonte de onde o dado foi obtido |
| `link` | Link para mais informações |

E do dataset de notícias:

| Coluna | Descrição |
|---|---|
| `titulo` | Título da notícia |
| `fonte` | Nome do veículo/portal |
| `url` | Link para a notícia original |
| `data_publicacao` | Data de publicação (normalizada) |
| `resumo` | Resumo de poucas frases (paráfrase, não reprodução literal do texto original) |
| `ods_relacionado` | ODS associado ao conteúdo da notícia |

## 4. Decisão sobre o uso de Selenium

O enunciado do TP3 pede avaliar se o Selenium é realmente necessário. Decisão:

- **Onde não é necessário:** notícias e projetos continuam sendo coletados com
  `requests` + BeautifulSoup, pois o HTML relevante já vem na resposta inicial.
- **Onde se justifica:** a lista de causas do Observatório mostrou-se incompleta (7 de 15)
  no scraping estático. O Selenium foi adotado apenas para essa página, em um script
  isolado que reaproveita o parser do TP2. **Resultado:** executado em 03/12/2026, obteve as
  15 causas (seção 2).
- **Custo:** exige Chrome instalado e é mais lento/frágil — por isso o app **não depende**
  dele e a taxonomia continua protegida pela lista de contingência (`CAUSAS_FALLBACK`).

## 5. Alterações de dados no TP3

- Nova camada de acesso (`Code/API/repositorio.py`) usada pela API e pelo app, com **id
  estável** (hash de nome + link) para cada projeto/notícia.
- Dados enviados pelo usuário passam a ser **persistentes** (arquivo próprio, sem alterar
  a base curada).
- Notícias e projetos ganharam representação em **documentos de texto** para LLMs.

## 6. Observações e limitações conhecidas

- Os dados de Web Scraping dependem da estrutura HTML atual dos sites-fonte, que pode
  mudar sem aviso — os parsers serão revisados a cada execução relevante; scripts
  possuem fallback para não quebrar o pipeline.
- A API do IBGE fornece dados agregados por município/UF, não por projeto individual; o
  cruzamento com os projetos sociais será feito por localização (cidade/UF) em etapa
  futura de modelagem.
- Os resumos de notícias são escritos como paráfrase curta do conteúdo original (não
  reprodução literal), respeitando direitos autorais dos veículos de origem; o link
  para a fonte original é sempre preservado.
- Dados cadastrados via API/upload persistente ficam em arquivo CSV local; em hospedagens
  com disco efêmero eles podem ser perdidos em reinícios. Um banco de dados é a evolução
  natural. Registros marcados "apenas sessão" continuam vivendo só em `st.session_state`.
- A base de projetos ainda é pequena (20 registros curados): números como "13 ODS" e
  "10 UFs" descrevem essa amostra, não o universo de projetos sociais do país.
- Uso de licença/termos de uso de cada fonte deve ser respeitado; os dados são coletados
  para fins acadêmicos e não comerciais.

## 7. Integração dos dados no ciclo completo (TP5)

### 7.1 Linhagem: da fonte ao insight

| Fonte | Coleta (script) | Dado bruto | Preparação | Dado processado | Onde é usado |
|---|---|---|---|---|---|
| Observatório do Terceiro Setor (projetos) | `scraping_observatorio.py` (BeautifulSoup) | `Data/Raw/projetos_observatorio.csv` (20) | `preparar_dados.py` | `Data/Processed/projetos_sociais.csv` (20) | API `/projetos`, páginas Projetos/Estatísticas, corpus, chat, achados |
| Observatório (causas) | `scraping_causas_sociais.py`; `scraping_dinamico_selenium.py` (opcional) | `Data/Raw/causas_observatorio.csv` (7 de 15); `causas_observatorio_dinamico.csv` (15 de 15) | taxonomia de causas | — | Padronização de causas |
| Portais de notícias ESG/ODS | `scraping_noticias_esg.py` | `Data/Raw/noticias_esg_ods.csv` (5) + `noticias_txt/` (5) | `preparar_dados.py noticias` (dedup, datas) | `Data/Processed/noticias_processadas.csv` (5) | Página Notícias, nuvem de palavras, sentimento (TP4), corpus, chat |
| API do IBGE | `coleta_ibge.py` | indicadores por UF/município | cruzamento por localização (futuro) | — | Contexto regional (ODS 10) |
| Usuários (formulário/upload/API) | `POST /projetos` | — | validação Pydantic | `projetos_enviados.csv` | Mesmos usos dos projetos curados |
| **Corpus (TP3)** | `preparar_corpus_llm.py` | projetos + notícias processados | texto + metadados + id estável | `corpus_llm.jsonl` (25 documentos, ≈ 2 057 tokens) | **RAG do Assistente ESG** e página Preparação para LLMs |
| **Estatísticas (TP3)** | `repositorio.estatisticas()` | projetos + notícias | contagens por causa/UF/ODS | `GET /estatisticas` | Dashboard, bloco `<indicadores>` do prompt, achados |

### 7.2 Como cada dado alimenta a IA

1. **Corpus → contexto do LLM.** A cada pergunta, o BM25 (`Recuperador`) escolhe até 4
   documentos; o texto, o id e o link entram no bloco `<contexto>` do prompt. O modelo é
   instruído a responder só com isso e a citar os ids.
2. **Estatísticas → indicadores.** Os totais e contagens entram no bloco `<indicadores>` do
   prompt de sistema, para perguntas agregadas ("quais ODS não têm projeto?") que nenhum
   documento individual responde.
3. **Estatísticas → achados → leitura executiva.** `insights.py` calcula lacunas de ODS,
   cobertura regional e descompasso notícias × projetos; esses achados (e só eles) vão no
   prompt de `POST /insights`. Assim, os números são verificáveis e o LLM apenas os redige.
4. **Notícias → sentimento e resumo (TP4).** Os modelos locais processam as mesmas notícias
   (`POST /processar_texto`).
5. **Dados enviados pelo usuário** entram no corpus na chamada seguinte (o índice é
   reconstruído quando o conjunto de documentos muda), sem reiniciar a API.

### 7.3 Qualidade dos dados usados pela IA

| Verificação | Resultado |
|---|---|
| Campos essenciais (nome, causa, UF) nos projetos | 100 % (20/20) |
| Documentos com id estável e link da fonte | 25/25 |
| Notícias duplicadas | 0 (deduplicação por título + URL) |
| Cobertura de ODS pelos projetos | 13 de 17 (sem: 9, 13, 14, 17) |
| Cobertura de UFs | 10 de 27; SP concentra 10 de 20 projetos; Centro-Oeste sem projetos |
| Recuperação sobre o corpus (offline) | Hit@3 = 1,00 em 12 perguntas (`avaliar_recuperacao.py`) |

### 7.4 Dados novos gerados no TP5

| Dado | Persistência | Observação |
|---|---|---|
| Conversas e memória do chat | **Somente RAM** (por sessão; até 200 sessões) | Não são gravadas em disco; reiniciar a API as apaga |
| Respostas do LLM | Não persistidas | Cada resposta traz as fontes recuperadas para conferência |
| `Docs/Project/avaliacao_recuperacao.csv` | Arquivo versionado | Detalhe da avaliação offline da recuperação |

### 7.5 Limitações específicas do TP5

- O corpus é pequeno (25 documentos): o chat funciona como prova de conceito do ciclo; a
  qualidade das respostas com bases maiores não foi avaliada.
- Os achados regionais e por ODS descrevem a **amostra curada**, não o universo de projetos do país.
- Pergunta e documentos recuperados são enviados à Groq; os dados do corpus são públicos, mas
  projetos cadastrados pelos usuários também podem ser enviados — orientar a não incluir dados pessoais.

