# Registro de testes dos modelos LLM locais (TP4)

Gerado por `Code/Modeling/registrar_testes_llm.py` em 2026-12-03 20:09.

## Ambiente

- Sistema: Windows-11-10.0.26300-SP0 · Python 3.13.3
- CPUs lógicas: 12 · RAM total: 15.9 GB
- API: `http://localhost:8000` · RAM do processo da API antes da 1ª chamada: 109.8 MB
- Status dos modelos (`GET /llm/status`): `{"resumo": {"modelo": "recogna-nlp/ptt5-base-summ", "carregado": true, "ultimo_erro": null}, "sentimento": {"modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student", "carregado": true, "ultimo_erro": null}}`

## Resultados

`Tempo API` é o `tempo_ms` devolvido pela rota; `Tempo total` inclui a rede local. `RAM` é o maior RSS (MB) do processo da API logo após a chamada.

| Notícia | Tarefa | Resultado | Tempo API (ms) | Tempo total (ms) | RAM da API (MB) | Avaliação (adequado? erros?) |
|---|---|---|---|---|---|---|
| 1 | sentimento | positivo (0.82) **(1ª chamada: inclui carga do modelo)** | 46 | 9649 | 964.9 | _preencher_ |
| 1 | resumo | ONU reúne empresas para impulsionar década decisiva da agenda ESG Fórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450 executivos em São … (40 palavras) **(1ª chamada: inclui carga do modelo)** | 2501 | 6300 | 1918.8 | _preencher_ |
| 2 | sentimento | positivo (0.79) | 39 | 2067 | 1918.8 | _preencher_ |
| 2 | resumo | Governo convoca 1a Conferência Nacional dos ODS para debater Agenda 2030. Governo convocou, por meio de portaria, a primeira conferência nacional dedicada aos O… (36 palavras) | 2424 | 4431 | 1925.1 | _preencher_ |
| 3 | sentimento | positivo (0.87) | 25 | 2098 | 1925.1 | _preencher_ |
| 3 | resumo | Práticas ESG estimulam empresas a aderirem à agenda 2030. Especialista da Fundação Dom Cabral destaca como a sustentabilidade corporativa está alinhada aos obje… (28 palavras) | 1788 | 3820 | 1902.7 | _preencher_ |
| 4 | sentimento | negativo (0.78) | 38 | 2084 | 1866.0 | _preencher_ |
| 4 | resumo | Objetivos da Agenda 2030 estão em risco, alerta ONU. Relatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das quase 140 metas avaliadas não a… (35 palavras) | 2638 | 4707 | 1924.1 | _preencher_ |
| 5 | sentimento | positivo (0.72) | 29 | 2088 | 1902.3 | _preencher_ |
| 5 | resumo | Selo-ODS convida universidades para debater implementação da Agenda 2030. Programa Estratégico UnB2030 propõe a construção coletiva de um selo de certificação p… (34 palavras) | 2808 | 4859 | 1924.5 | _preencher_ |

## Respostas brutas

```json
[
  {
    "noticia": 1,
    "tarefa": "sentimento",
    "http": 200,
    "total_ms": 9649,
    "ram_api_mb": 964.9,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "ONU reúne empresas para impulsionar década decisiva da agenda ESG\n\nFórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450\nexecutivos em São Paulo para debater transição energética, inteligência\nartificial, economia circular e o futuro do trabalho. O objetivo do encontro\nfoi transformar compromissos ESG em resultados concretos, com apresentação de\nnovas metas empresariais alinhadas à Agenda 2030 e destaque para o papel do\nsetor privado brasileiro na cooperação internacional e na inovação\nsustentável.",
      "n_caracteres_entrada": 525,
      "tempo_ms": 46,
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
    "total_ms": 6300,
    "ram_api_mb": 1918.8,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "ONU reúne empresas para impulsionar década decisiva da agenda ESG\n\nFórum Ambição 2030, promovido pelo Pacto Global da ONU, reuniu cerca de 450\nexecutivos em São Paulo para debater transição energética, inteligência\nartificial, economia circular e o futuro do trabalho. O objetivo do encontro\nfoi transformar compromissos ESG em resultados concretos, com apresentação de\nnovas metas empresariais alinhadas à Agenda 2030 e destaque para o papel do\nsetor privado brasileiro na cooperação internacional e na inovação\nsustentável.",
      "n_caracteres_entrada": 525,
      "tempo_ms": 2501,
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
    "total_ms": 2067,
    "ram_api_mb": 1918.8,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Governo convoca 1ª Conferência Nacional dos ODS para debater Agenda 2030\n\nO governo federal convocou, por meio de portaria, a primeira conferência\nnacional dedicada aos Objetivos de Desenvolvimento Sustentável, marcada para\nocorrer em Brasília entre junho e julho de 2026. O evento pretende mobilizar a\nsociedade civil, avaliar a implementação dos ODS no país, identificar\ndesafios regionais e propor políticas públicas voltadas ao desenvolvimento\nsocialmente justo e ambientalmente responsável.",
      "n_caracteres_entrada": 495,
      "tempo_ms": 39,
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
    "total_ms": 4431,
    "ram_api_mb": 1925.1,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Governo convoca 1ª Conferência Nacional dos ODS para debater Agenda 2030\n\nO governo federal convocou, por meio de portaria, a primeira conferência\nnacional dedicada aos Objetivos de Desenvolvimento Sustentável, marcada para\nocorrer em Brasília entre junho e julho de 2026. O evento pretende mobilizar a\nsociedade civil, avaliar a implementação dos ODS no país, identificar\ndesafios regionais e propor políticas públicas voltadas ao desenvolvimento\nsocialmente justo e ambientalmente responsável.",
      "n_caracteres_entrada": 495,
      "tempo_ms": 2424,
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
    "total_ms": 2098,
    "ram_api_mb": 1925.1,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Práticas ESG estimulam empresas a aderirem à agenda 2030\n\nEspecialista da Fundação Dom Cabral destaca como a sustentabilidade\ncorporativa está alinhada aos objetivos de desenvolvimento sustentável da\nONU. O conjunto de práticas ESG (ambiental, social e governança) ganha\nespaço como ferramenta de avaliação da sustentabilidade das empresas,\nimpulsionado pelas crises recentes enfrentadas por grandes corporações em\ntodo o mundo.",
      "n_caracteres_entrada": 428,
      "tempo_ms": 25,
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
    "total_ms": 3820,
    "ram_api_mb": 1902.7,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Práticas ESG estimulam empresas a aderirem à agenda 2030\n\nEspecialista da Fundação Dom Cabral destaca como a sustentabilidade\ncorporativa está alinhada aos objetivos de desenvolvimento sustentável da\nONU. O conjunto de práticas ESG (ambiental, social e governança) ganha\nespaço como ferramenta de avaliação da sustentabilidade das empresas,\nimpulsionado pelas crises recentes enfrentadas por grandes corporações em\ntodo o mundo.",
      "n_caracteres_entrada": 428,
      "tempo_ms": 1788,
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
    "total_ms": 2084,
    "ram_api_mb": 1866.0,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Objetivos de Desenvolvimento Sustentável da Agenda 2030 estão em risco, alerta ONU\n\nRelatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das\nquase 140 metas avaliadas não avançaram ou até retrocederam desde 2015,\nenquanto cerca de metade apresenta desvio moderado ou grave em relação à\ntrajetória esperada. O secretário-geral António Guterres pede ação imediata\ndos países-membros para evitar o fracasso da agenda global.",
      "n_caracteres_entrada": 440,
      "tempo_ms": 38,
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
    "total_ms": 4707,
    "ram_api_mb": 1924.1,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Objetivos de Desenvolvimento Sustentável da Agenda 2030 estão em risco, alerta ONU\n\nRelatório da ONU aponta que, na metade do caminho até 2030, mais de 30% das\nquase 140 metas avaliadas não avançaram ou até retrocederam desde 2015,\nenquanto cerca de metade apresenta desvio moderado ou grave em relação à\ntrajetória esperada. O secretário-geral António Guterres pede ação imediata\ndos países-membros para evitar o fracasso da agenda global.",
      "n_caracteres_entrada": 440,
      "tempo_ms": 2638,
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
    "ram_api_mb": 1902.3,
    "resposta": {
      "tarefa": "sentimento",
      "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
      "texto_entrada": "Selo-ODS convida universidades brasileiras para debater implementação da Agenda 2030\n\nO Programa Estratégico UnB2030, em parceria com outras iniciativas, propõe a\nconstrução coletiva de um selo de certificação para instituições de ensino\nsuperior brasileiras alinhadas aos 17 Objetivos de Desenvolvimento\nSustentável. Consultas regionais reúnem a comunidade acadêmica para discutir\nos desafios de implementação da Agenda 2030 nos territórios do país.",
      "n_caracteres_entrada": 450,
      "tempo_ms": 29,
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
    "total_ms": 4859,
    "ram_api_mb": 1924.5,
    "resposta": {
      "tarefa": "resumo",
      "modelo": "recogna-nlp/ptt5-base-summ",
      "texto_entrada": "Selo-ODS convida universidades brasileiras para debater implementação da Agenda 2030\n\nO Programa Estratégico UnB2030, em parceria com outras iniciativas, propõe a\nconstrução coletiva de um selo de certificação para instituições de ensino\nsuperior brasileiras alinhadas aos 17 Objetivos de Desenvolvimento\nSustentável. Consultas regionais reúnem a comunidade acadêmica para discutir\nos desafios de implementação da Agenda 2030 nos territórios do país.",
      "n_caracteres_entrada": 450,
      "tempo_ms": 2808,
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
