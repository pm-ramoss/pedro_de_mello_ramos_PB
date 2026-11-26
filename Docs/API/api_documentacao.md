# Documentação da API — Conecta Impacto (TP3 + TP4 + TP5)

API REST construída com **FastAPI** (`Code/API/main.py`). A documentação interativa
(Swagger UI) é gerada automaticamente em `http://localhost:8000/docs`; este arquivo
resume o contrato e explica **para que serve cada rota e como usá-la**.

## Como executar

```bash
pip install -r requirements.txt
uvicorn main:app --reload --app-dir Code/API --port 8000
```

Arquitetura: `main.py` (rotas) → `schemas.py` (validação/serialização com Pydantic) →
`repositorio.py` (leitura/escrita dos CSVs em `Data/Processed/`). O mesmo
`repositorio.py` é usado pelo app Streamlit quando a API está fora do ar.

## Resumo das rotas

| Método | Rota | Função | Códigos |
|---|---|---|---|
| GET | `/saude` | Verifica se a API está no ar | 200 |
| GET | `/projetos` | Lista projetos com filtros e paginação | 200, 422 |
| GET | `/projetos/{projeto_id}` | Retorna um projeto pelo id | 200, 404 |
| **POST** | `/projetos` | Cadastra um novo projeto | 201, 409, 422 |
| GET | `/noticias` | Lista notícias ESG/Agenda 2030 | 200 |
| GET | `/estatisticas` | Contagens por causa, UF e ODS | 200 |
| GET | `/llm/documentos` | Documentos de texto prontos para LLMs | 200, 422 |
| **POST** | `/processar_texto` | **(TP4)** Resumo ou sentimento com LLM local | 200, 422, 500, 503, 504 |
| GET | `/llm/status` | **(TP4)** Estado dos modelos locais | 200 |
| **POST** | `/chat` | **(TP5)** Mensagem ao Assistente ESG, com memória por sessão | 200, 422, 429, 502, 503, 504 |
| GET | `/chat/{sessao_id}/historico` | **(TP5)** Histórico e estado da memória | 200, 404, 422 |
| DELETE | `/chat/{sessao_id}` | **(TP5)** Esquece a sessão | 204, 404 |
| GET | `/chat/status` | **(TP5)** Modelo e se a chave da Groq está configurada | 200 |
| **POST** | `/insights` | **(TP5)** Leitura executiva redigida pelo LLM | 200, 429, 502, 503, 504 |

## GET /projetos — consulta de dados

**Função:** devolver os projetos sociais (base curada + cadastrados via POST) para
exibição, filtros e análises.

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `causa` | string | Causa exata (ignora maiúsculas), ex.: `Educação` |
| `uf` | string (2) | Sigla da UF, ex.: `SP` |
| `ods` | string | Número (`4`, `ODS 4`) ou parte do nome (`Educação`) |
| `busca` | string | Texto livre em nome, organização, causa e descrição |
| `limite` | int 1–1000 | Itens por página (padrão 50) |
| `offset` | int ≥ 0 | Itens a pular (padrão 0) |

```bash
curl "http://localhost:8000/projetos?uf=SP&ods=4&limite=10"
```

Resposta (resumida):

```json
{
  "total": 1, "limite": 10, "offset": 0,
  "itens": [{
    "id": "73b7ea4f45",
    "nome_projeto": "Escola de Robótica Comunitária",
    "organizacao": "Instituto Aprender Mais",
    "causa": "Educação",
    "ods_relacionado": "ODS 4 - Educação de Qualidade",
    "cidade": "São Paulo", "uf": "SP",
    "descricao": "Oficinas gratuitas de robótica ...",
    "fonte": "Observatório do Terceiro Setor",
    "link": "https://observatorio3setor.org.br/"
  }]
}
```

`total` é o número de registros após os filtros, antes da paginação.

## GET /projetos/{projeto_id}

Retorna um único projeto; o `id` é o campo devolvido por `GET /projetos` (hash estável de
nome + link). Responde **404** se não existir.

## POST /projetos — envio de novos dados

**Função:** permitir que OSCs, o app (formulário ou upload de CSV) ou outros sistemas
cadastrem projetos. Os dados são gravados em `Data/Processed/projetos_enviados.csv` e
**persistem** entre execuções.

Corpo (JSON):

| Campo | Obrigatório | Regras |
|---|---|---|
| `nome_projeto` | sim | 3–200 caracteres |
| `organizacao` | sim | 2–200 caracteres |
| `causa` | sim | 2–100 caracteres |
| `uf` | sim | sigla válida das 27 UFs (convertida para maiúsculas) |
| `ods_relacionado` | não | texto; vários ODS separados por `;` |
| `cidade`, `descricao`, `fonte`, `link` | não | `link`, se informado, deve começar com http:// ou https:// |

```bash
curl -X POST http://localhost:8000/projetos \
  -H "Content-Type: application/json" \
  -d '{"nome_projeto":"Cozinha Solidária do Bairro","organizacao":"Associação Mesa Cheia",
       "causa":"Segurança alimentar","ods_relacionado":"ODS 2 - Fome Zero",
       "cidade":"Recife","uf":"PE"}'
```

Respostas: **201** com o projeto criado (incluindo `id`); **409** se já existir projeto
com o mesmo nome + link; **422** se algum campo for inválido (detalhes por campo).

## GET /noticias

Lista as notícias coletadas por scraping. Filtros: `ods` (número ou nome) e `busca`
(título/resumo). Retorna `id`, `titulo`, `fonte`, `url`, `data_publicacao`, `resumo`,
`ods_relacionado`.

## GET /estatisticas

Totais (`total_projetos`, `total_projetos_enviados`, `total_noticias`, `n_causas`,
`n_ufs`, `n_ods`) e contagens `projetos_por_causa`, `projetos_por_uf`,
`projetos_por_ods`, `noticias_por_ods`. Alimenta a página "Estatísticas e Gráficos".

## GET /llm/documentos

Projetos e notícias convertidos em documentos `{id, tipo, titulo, texto, metadados,
tokens_estimados}`, com filtro opcional `tipo=projeto|noticia`. É a ponte para as tarefas
de LLM do TP4 (ver `Docs/Project/preparacao_llm.md`).

## POST /processar_texto — LLM local (TP4)

**Função:** processar um texto em português com um modelo HuggingFace executado na
máquina local, devolvendo um JSON estruturado (Response Model `ProcessarTextoOut`).

| Campo do corpo | Obrigatório | Regras |
|---|---|---|
| `tarefa` | sim | `"resumo"` ou `"sentimento"` |
| `texto` | sim | 1–20 000 caracteres; para `resumo`, mínimo 200 |
| `max_palavras_resumo` | não | 15–200 (padrão 60); só vale para `resumo` |

```bash
curl -X POST http://localhost:8000/processar_texto -H "Content-Type: application/json" \
  -d '{"tarefa":"sentimento","texto":"O projeto ampliou o acesso à educação e foi muito elogiado."}'
```

A resposta traz `tarefa`, `modelo`, `texto_entrada`, `n_caracteres_entrada`, `tempo_ms` e
`resultado` (com `resumo`/`taxa_compressao` **ou** `rotulo`/`confianca`/`pontuacoes`).
Erros seguem o formato `{"codigo","mensagem","dica"}`: **422** entrada inválida,
**503** modelo indisponível, **504** tempo limite, **500** falha na inferência.
Escolha do modelo, erros e exemplos completos: `Docs/Project/escolha_modelo_llm.md`.

## GET /llm/status

Mostra, para `resumo` e `sentimento`, o id do modelo configurado, se já foi carregado em
memória e o último erro de carga (se houver). Útil para diagnosticar um 503.

## POST /chat — Assistente ESG com memória (TP5)

**Função:** conversar com os dados coletados. A API recupera os documentos mais relevantes
(BM25), monta o prompt (regras + indicadores + resumo da memória + últimas trocas + contexto),
chama o LLM na **Groq** e devolve a resposta com as fontes. Requer `GROQ_API_KEY`
(ver `.env.example`).

| Campo do corpo | Obrigatório | Regras |
|---|---|---|
| `mensagem` | sim | 1–2000 caracteres |
| `sessao_id` | não | `[A-Za-z0-9_-]`, até 64. Omitido → a API cria a sessão e devolve o id; reenvie-o para manter a memória |

```bash
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"mensagem":"Quais projetos de educação existem?"}'
# use o sessao_id devolvido na pergunta seguinte:
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"sessao_id":"<id>","mensagem":"E algum deles fica em São Paulo?"}'
```

Resposta (`ChatOut`): `sessao_id`, `resposta`, `modelo`, `fontes[]` (`id`, `tipo`, `titulo`,
`link`, `score`), `turno`, `memoria` (`trocas_literais`, `trocas_resumidas`,
`max_trocas_literais`, `resumo`), `uso_tokens` e `tempo_ms`.

Erros no formato `{"codigo","mensagem","dica"}`:

| HTTP | `codigo` | Quando |
|---|---|---|
| 422 | `entrada_invalida` | Mensagem vazia/longa demais ou `sessao_id` inválido |
| 429 | `limite_taxa_groq` | Limite de requisições do plano da Groq |
| 502 | `provedor_indisponivel` | Groq respondeu erro (5xx, 400/404 de modelo) ou formato inesperado |
| 503 | `chave_groq_ausente` / `chave_groq_invalida` | Sem `GROQ_API_KEY` ou chave recusada (401/403) |
| 504 | `tempo_limite_groq` | Sem resposta dentro de `CONECTA_GROQ_TIMEOUT_S` (30 s) |
| 404 | `sessao_nao_encontrada` | Só em `GET /chat/{id}/historico` |

Garantias: se a chamada ao LLM falhar, **a memória da sessão não é alterada**; falhas de rede e
5xx têm uma nova tentativa; a chave nunca aparece em respostas nem em `GET /chat/status`.

## GET /chat/{sessao_id}/historico · DELETE /chat/{sessao_id} · GET /chat/status

- **Histórico:** todas as mensagens da sessão (até 200, inclusive as já resumidas na memória),
  com as fontes de cada resposta, e o estado atual da memória.
- **DELETE:** esquece a sessão (204; 404 se não existir).
- **Status:** `{provedor, modelo, chave_configurada, sessoes_ativas, max_trocas_literais}`.

## POST /insights — leitura executiva (TP5)

Sem corpo. A API calcula os achados em Python (`Code/API/insights.py`: lacunas de ODS, cobertura
regional, notícias sem projeto, concentração por UF) e pede ao LLM um parágrafo, três
recomendações e uma ressalva de amostra. Resposta: `texto`, `modelo`, `achados[]`
(`id`, `titulo`, `detalhe`), `uso_tokens`, `tempo_ms`. Mesmos erros de `/chat` (exceto 404/422).

## Como o app usa a API

`app_utils.py` consulta `GET /saude`; se a API responder, todas as páginas usam os
endpoints acima, e a barra lateral mostra "API online". Caso contrário, o app lê os mesmos
arquivos via `repositorio.py` e exibe "API offline". Cadastros feitos pelo app usam
`POST /projetos` (ou gravação local equivalente na contingência). No TP5, o chat e a
leitura executiva também funcionam **sem a API**: o app chama o mesmo serviço (`chat_service`)
dentro do processo do Streamlit; nesse caso a memória vive no processo do app.

## Limitações

- Sem autenticação nem controle de taxa (uso acadêmico/local).
- O chat guarda sessões em RAM (até 200, as mais antigas são descartadas) e não limita a taxa por cliente; o limite real é o da Groq.
- O LLM local atende **uma inferência por vez** (um único worker); requisições simultâneas ficam em fila.
- Persistência em CSV (sem transações; gravações são serializadas por um *lock* dentro de
  um único processo).
