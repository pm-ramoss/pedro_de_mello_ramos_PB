# Registro de testes dos modelos LLM locais (TP4)

Gerado por `Code/Modeling/registrar_testes_llm.py` em 2026-12-03 20:48.

## Ambiente

- Sistema: Windows-11-10.0.26300-SP0 · Python 3.13.3
- CPUs lógicas: 12 · RAM total: 15.9 GB
- API: `http://localhost:8000` · RAM do processo da API antes da 1ª chamada: 121.7 MB
- Status dos modelos (`GET /llm/status`): `{"resumo": {"modelo": "recogna-nlp/ptt5-base-summ", "carregado": true, "ultimo_erro": null}, "sentimento": {"modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student", "carregado": true, "ultimo_erro": null}}`

## Resultados

`Tempo API` é o `tempo_ms` devolvido pela rota; `Tempo total` inclui a rede local. `RAM` é o maior RSS (MB) do processo da API logo após a chamada.

| Notícia | Tarefa | Resultado | Tempo API (ms) | Tempo total (ms) | RAM da API (MB) | Avaliação (adequado? erros?) |
|---|---|---|---|---|---|---|
| 1 | sentimento | positivo (0.82) **(1ª chamada: inclui carga do modelo)** | 48 | 8764 | 970.4 | Plausível: tom institucional e otimista (metas, cooperação); neutro (0,06) seria igualmente defensável |
| 1 | resumo | ONU reúne empresas para impulsionar década decisiva da agenda ESG Fórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450 executivos em São … (40 palavras) **(1ª chamada: inclui carga do modelo)** | 2725 | 6200 | 1924.6 | Parcial: copia título + 1ª frase, colados sem pontuação ("ESG Fórum"), e corta antes do objetivo do evento; fiel ao texto, mas pouco abstrativo |
| 2 | sentimento | positivo (0.79) | 42 | 2085 | 1924.6 | Plausível: notícia institucional (convocação); neutro seria defensável |
| 2 | resumo | Governo convoca 1a Conferência Nacional dos ODS para debater Agenda 2030. Governo convocou, por meio de portaria, a primeira conferência nacional dedicada aos O… (36 palavras) | 2932 | 4957 | 1927.9 | Parcial: fiel, mas perde o "ª" ("1a") e a data fica "junho e julho", sem o ano |
| 3 | sentimento | positivo (0.87) | 39 | 2088 | 1928.2 | Adequado: o texto valoriza as práticas ESG |
| 3 | resumo | Práticas ESG estimulam empresas a aderirem à agenda 2030. Especialista da Fundação Dom Cabral destaca como a sustentabilidade corporativa está alinhada aos obje… (28 palavras) | 2027 | 4067 | 1909.9 | Adequado: título + ideia central, fiel ao texto |
| 4 | sentimento | negativo (0.78) | 36 | 2066 | 1897.1 | Adequado: único negativo, coerente com o alerta da ONU sobre metas em retrocesso |
| 4 | resumo | Objetivos da Agenda 2030 estão em risco, alerta ONU. Relatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das quase 140 metas avaliadas não a… (35 palavras) | 2677 | 4750 | 1927.0 | Adequado: preserva o dado-chave (mais de 30% das metas); omite o pedido de Guterres |
| 5 | sentimento | positivo (0.72) | 35 | 2088 | 1927.9 | Plausível: notícia informativa (neutro seria defensável); menor confiança (0,72) |
| 5 | resumo | Selo-ODS convida universidades para debater implementação da Agenda 2030. Programa Estratégico UnB2030 propõe a construção coletiva de um selo de certificação p… (34 palavras) | 2725 | 4756 | 1930.6 | Adequado: preserva a ideia central e o selo de certificação |

## Leitura dos resultados

- **Latência de inferência (`Tempo API`):** sentimento ≈ 38 ms (média das chamadas após a 1ª) e resumo ≈ 2,6 s
  (2,0 a 2,9 s), em CPU, com textos de 430 a 530 caracteres.
- **1ª chamada de cada tarefa:** inclui a carga do modelo — 8,8 s no total para sentimento e 6,2 s para resumo.
- **`Tempo total` × `Tempo API`:** a diferença é de ≈ 2 s em **todas** as chamadas, inclusive nas de 40 ms. Como não
  depende do modelo, provavelmente é a conexão a `localhost` no Windows (tentativa em IPv6 antes do IPv4); para
  confirmar, rode com `--api http://127.0.0.1:8000`. A latência do modelo é a do `Tempo API`.
- **RAM da API:** 121,7 MB antes da 1ª chamada → 970 MB após carregar o sentimento → ≈ 1,92 GB após carregar também o
  resumo (pico de 1930,6 MB). Ficou estável entre 1,90 e 1,93 GB nas 5 notícias, sem crescimento.
- **Qualidade:** o resumo é praticamente extrativo (taxa de compressão de 0,48 a 0,57, pois os textos são curtos); o
  sentimento tende ao positivo em notícias institucionais, limitação já prevista em `escolha_modelo_llm.md`.

## Respostas brutas

```json
[
  {
    "noticia": 1,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 8764,
    "ram_api_mb": 970.4,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "ONU reúne empresas para impulsionar década decisiva da agenda ESG\n\nFórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450\nexecutivos em São Paulo para debater transição energética, inteligência\nartificial, economia circular e o futuro do trabalho. O objetivo do encontro\nfoi transformar compromissos ESG em resultados concretos, com apresentação de\nnovas metas empresariais alinhadas à Agenda 2030 e destaque para o papel do\nsetor privado brasileiro na cooperação internacional e na inovação\nsustentável.",
      "n_caracteres_entrada": 525,
      "tempo_ms": 48,
      "resultado": {
        "tarefa": "sentimento",
        "rotulo": "positivo",
        "confianca": 0.8244,
        "pontuacoes": {
          "positivo": 0.8244,
          "negativo": 0.1142,
          "neutro": 0.0614
        }
      }
    }
  },
  {
    "noticia": 1,
    "tarefa": "resumo",
    "http": 200,
    "total_ms": 6200,
    "ram_api_mb": 1924.6,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "ONU reúne empresas para impulsionar década decisiva da agenda ESG\n\nFórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450\nexecutivos em São Paulo para debater transição energética, inteligência\nartificial, economia circular e o futuro do trabalho. O objetivo do encontro\nfoi transformar compromissos ESG em resultados concretos, com apresentação de\nnovas metas empresariais alinhadas à Agenda 2030 e destaque para o papel do\nsetor privado brasileiro na cooperação internacional e na inovação\nsustentável.",
      "n_caracteres_entrada": 525,
      "tempo_ms": 2725,
      "resultado": {
        "tarefa": "resumo",
        "resumo": "ONU reúne empresas para impulsionar década decisiva da agenda ESG Fórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450 executivos em São Paulo para debater transição energética, inteligência artificial, economia circular e o futuro do trabalho.",
        "n_palavras_resumo": 40,
        "taxa_compressao": 0.519
      }
    }
  },
  {
    "noticia": 2,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 2085,
    "ram_api_mb": 1924.6,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Governo convoca 1ª Conferência Nacional dos ODS para debater Agenda 2030\n\nO governo federal convocou, por meio de portaria, a primeira conferência\nnacional dedicada aos Objetivos de Desenvolvimento Sustentável, marcada para\nocorrer em Brasília entre junho e julho de 2026. O evento pretende mobilizar a\nsociedade civil, avaliar a implementação dos ODS no país, identificar\ndesafios regionais e propor políticas públicas voltadas ao desenvolvimento\nsocialmente justo e ambientalmente responsável.",
      "n_caracteres_entrada": 495,
      "tempo_ms": 42,
      "resultado": {
        "tarefa": "sentimento",
        "rotulo": "positivo",
        "confianca": 0.7889,
        "pontuacoes": {
          "positivo": 0.7889,
          "negativo": 0.1351,
          "neutro": 0.076
        }
      }
    }
  },
  {
    "noticia": 2,
    "tarefa": "resumo",
    "http": 200,
    "total_ms": 4957,
    "ram_api_mb": 1927.9,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Governo convoca 1ª Conferência Nacional dos ODS para debater Agenda 2030\n\nO governo federal convocou, por meio de portaria, a primeira conferência\nnacional dedicada aos Objetivos de Desenvolvimento Sustentável, marcada para\nocorrer em Brasília entre junho e julho de 2026. O evento pretende mobilizar a\nsociedade civil, avaliar a implementação dos ODS no país, identificar\ndesafios regionais e propor políticas públicas voltadas ao desenvolvimento\nsocialmente justo e ambientalmente responsável.",
      "n_caracteres_entrada": 495,
      "tempo_ms": 2932,
      "resultado": {
        "tarefa": "resumo",
        "resumo": "Governo convoca 1a Conferência Nacional dos ODS para debater Agenda 2030. Governo convocou, por meio de portaria, a primeira conferência nacional dedicada aos Objetivos de Desenvolvimento Sustentável, marcada para ocorrer em Brasília entre junho e julho.",
        "n_palavras_resumo": 36,
        "taxa_compressao": 0.522
      }
    }
  },
  {
    "noticia": 3,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 2088,
    "ram_api_mb": 1928.2,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Práticas ESG estimulam empresas a aderirem à agenda 2030\n\nEspecialista da Fundação Dom Cabral destaca como a sustentabilidade\ncorporativa está alinhada aos objetivos de desenvolvimento sustentável da\nONU. O conjunto de práticas ESG (ambiental, social e governança) ganha\nespaço como ferramenta de avaliação da sustentabilidade das empresas,\nimpulsionado pelas crises recentes enfrentadas por grandes corporações em\ntodo o mundo.",
      "n_caracteres_entrada": 428,
      "tempo_ms": 39,
      "resultado": {
        "tarefa": "sentimento",
        "rotulo": "positivo",
        "confianca": 0.8687,
        "pontuacoes": {
          "positivo": 0.8687,
          "negativo": 0.0859,
          "neutro": 0.0454
        }
      }
    }
  },
  {
    "noticia": 3,
    "tarefa": "resumo",
    "http": 200,
    "total_ms": 4067,
    "ram_api_mb": 1909.9,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Práticas ESG estimulam empresas a aderirem à agenda 2030\n\nEspecialista da Fundação Dom Cabral destaca como a sustentabilidade\ncorporativa está alinhada aos objetivos de desenvolvimento sustentável da\nONU. O conjunto de práticas ESG (ambiental, social e governança) ganha\nespaço como ferramenta de avaliação da sustentabilidade das empresas,\nimpulsionado pelas crises recentes enfrentadas por grandes corporações em\ntodo o mundo.",
      "n_caracteres_entrada": 428,
      "tempo_ms": 2027,
      "resultado": {
        "tarefa": "resumo",
        "resumo": "Práticas ESG estimulam empresas a aderirem à agenda 2030. Especialista da Fundação Dom Cabral destaca como a sustentabilidade corporativa está alinhada aos objetivos de desenvolvimento sustentável da ONU.",
        "n_palavras_resumo": 28,
        "taxa_compressao": 0.475
      }
    }
  },
  {
    "noticia": 4,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 2066,
    "ram_api_mb": 1897.1,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Objetivos de Desenvolvimento Sustentável da Agenda 2030 estão em risco, alerta ONU\n\nRelatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das\nquase 140 metas avaliadas não avançaram ou até retrocederam desde 2015,\nenquanto cerca de metade apresenta desvio moderado ou grave em relação à\ntrajetória esperada. O secretário-geral António Guterres pede ação imediata\ndos países-membros para evitar o fracasso da agenda global.",
      "n_caracteres_entrada": 440,
      "tempo_ms": 36,
      "resultado": {
        "tarefa": "sentimento",
        "rotulo": "negativo",
        "confianca": 0.7784,
        "pontuacoes": {
          "negativo": 0.7784,
          "positivo": 0.1379,
          "neutro": 0.0837
        }
      }
    }
  },
  {
    "noticia": 4,
    "tarefa": "resumo",
    "http": 200,
    "total_ms": 4750,
    "ram_api_mb": 1927.0,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Objetivos de Desenvolvimento Sustentável da Agenda 2030 estão em risco, alerta ONU\n\nRelatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das\nquase 140 metas avaliadas não avançaram ou até retrocederam desde 2015,\nenquanto cerca de metade apresenta desvio moderado ou grave em relação à\ntrajetória esperada. O secretário-geral António Guterres pede ação imediata\ndos países-membros para evitar o fracasso da agenda global.",
      "n_caracteres_entrada": 440,
      "tempo_ms": 2677,
      "resultado": {
        "tarefa": "resumo",
        "resumo": "Objetivos da Agenda 2030 estão em risco, alerta ONU. Relatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das quase 140 metas avaliadas não avançaram ou até retrocederam desde 2015.",
        "n_palavras_resumo": 35,
        "taxa_compressao": 0.515
      }
    }
  },
  {
    "noticia": 5,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 2088,
    "ram_api_mb": 1927.9,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Selo-ODS convida universidades brasileiras para debater implementação da Agenda 2030\n\nO Programa Estratégico UnB2030, em parceria com outras iniciativas, propõe a\nconstrução coletiva de um selo de certificação para instituições de ensino\nsuperior brasileiras alinhadas aos 17 Objetivos de Desenvolvimento\nSustentável. Consultas regionais reúnem a comunidade acadêmica para discutir\nos desafios de implementação da Agenda 2030 nos territórios do país.",
      "n_caracteres_entrada": 450,
      "tempo_ms": 35,
      "resultado": {
        "tarefa": "sentimento",
        "rotulo": "positivo",
        "confianca": 0.7208,
        "pontuacoes": {
          "positivo": 0.7208,
          "negativo": 0.1771,
          "neutro": 0.102
        }
      }
    }
  },
  {
    "noticia": 5,
    "tarefa": "resumo",
    "http": 200,
    "total_ms": 4756,
    "ram_api_mb": 1930.6,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Selo-ODS convida universidades brasileiras para debater implementação da Agenda 2030\n\nO Programa Estratégico UnB2030, em parceria com outras iniciativas, propõe a\nconstrução coletiva de um selo de certificação para instituições de ensino\nsuperior brasileiras alinhadas aos 17 Objetivos de Desenvolvimento\nSustentável. Consultas regionais reúnem a comunidade acadêmica para discutir\nos desafios de implementação da Agenda 2030 nos territórios do país.",
      "n_caracteres_entrada": 450,
      "tempo_ms": 2725,
      "resultado": {
        "tarefa": "resumo",
        "resumo": "Selo-ODS convida universidades para debater implementação da Agenda 2030. Programa Estratégico UnB2030 propõe a construção coletiva de um selo de certificação para instituições de ensino superior brasileiras alinhadas aos 17 Objetivos de Desenvolvimento Sustentável.",
        "n_palavras_resumo": 34,
        "taxa_compressao": 0.567
      }
    }
  }
]
```
