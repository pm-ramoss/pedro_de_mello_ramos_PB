"""
Registro de testes dos modelos LLM locais (TP4) — evidência de execução na máquina.

Envia as 5 notícias de `Data/Raw/noticias_txt/` para `POST /processar_texto`
(sentimento e resumo), mede o tempo de cada chamada e a RAM do processo da API,
e grava tudo em `Docs/Project/registro_testes_llm.md` (tabela + respostas brutas).

Pré-requisitos:
    1. Modelos baixados:   python Code/Modeling/baixar_modelos.py
    2. API rodando:        uvicorn main:app --app-dir Code/API --port 8000
       (a API deve estar LOCAL, para que a RAM medida seja a dela)

Uso (a partir da raiz do projeto, com o venv ativo):
    python Code/Modeling/registrar_testes_llm.py

Opções:
    --api URL     endereço da API (padrão: CONECTA_API_URL ou http://localhost:8000)
    --pid N       PID do processo da API, se a detecção automática da RAM falhar
    --saida CAM   arquivo de saída (padrão: Docs/Project/registro_testes_llm.md)

A coluna "Avaliação" fica para você preencher depois de ler cada resultado: o script
mede, mas não julga a qualidade do resumo ou do sentimento.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import sys
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[2]
PASTA_NOTICIAS = RAIZ / "Data" / "Raw" / "noticias_txt"
SAIDA_PADRAO = RAIZ / "Docs" / "Project" / "registro_testes_llm.md"
TAREFAS = ("sentimento", "resumo")
TIMEOUT_S = 300  # a 1ª chamada de cada tarefa carrega o modelo em memória


# ----------------------------------------------------------------------------- RAM
def _psutil():
    try:
        import psutil

        return psutil
    except ImportError:
        return None


def localizar_api(pid: int | None):
    """Devolve o processo da API (psutil.Process) ou None se não for possível achar."""
    ps = _psutil()
    if ps is None:
        return None
    if pid:
        try:
            return ps.Process(pid)
        except ps.Error:
            return None
    candidatos = []
    for p in ps.process_iter(["cmdline"]):
        linha = " ".join(p.info.get("cmdline") or [])
        if "uvicorn" in linha and "main:app" in linha:
            candidatos.append(p)
    return max(candidatos, key=_ram_mb_arvore, default=None)


def _ram_mb_arvore(proc) -> float:
    """Maior RSS (MB) entre o processo e seus filhos — com --reload, o worker é filho."""
    ps = _psutil()
    maior = 0.0
    try:
        for p in [proc, *proc.children(recursive=True)]:
            try:
                maior = max(maior, p.memory_info().rss / 1024**2)
            except ps.Error:
                continue
    except ps.Error:
        return 0.0
    return maior


def ram_api(proc) -> float | None:
    return round(_ram_mb_arvore(proc), 1) if proc is not None else None


# ----------------------------------------------------------------------------- chamadas
def chamar(api: str, tarefa: str, texto: str) -> dict:
    corpo = {"tarefa": tarefa, "texto": texto}
    t0 = time.perf_counter()
    try:
        resp = requests.post(f"{api}/processar_texto", json=corpo, timeout=TIMEOUT_S)
    except requests.RequestException as exc:
        return {"ok": False, "status": None, "erro": f"{type(exc).__name__}: {exc}",
                "total_ms": round((time.perf_counter() - t0) * 1000)}
    total_ms = round((time.perf_counter() - t0) * 1000)
    try:
        dados = resp.json()
    except ValueError:
        dados = {"corpo": resp.text[:500]}
    return {"ok": resp.status_code == 200, "status": resp.status_code, "dados": dados, "total_ms": total_ms}


def descrever(tarefa: str, r: dict) -> str:
    if not r["ok"]:
        d = r.get("dados") or {}
        msg = d.get("mensagem") or d.get("detail") or r.get("erro") or "falha"
        return f"ERRO {r['status']}: {str(msg)[:120]}"
    res = r["dados"]["resultado"]
    if tarefa == "sentimento":
        return f"{res['rotulo']} ({res['confianca']:.2f})"
    resumo = res["resumo"].replace("\n", " ")
    return f"{resumo[:160]}{'…' if len(resumo) > 160 else ''} ({res['n_palavras_resumo']} palavras)"


def esc(txt: str) -> str:
    return str(txt).replace("|", "\\|")


# ----------------------------------------------------------------------------- principal
def main() -> int:
    ap = argparse.ArgumentParser(description="Roda as 5 notícias nos modelos locais e registra tempo e RAM.")
    ap.add_argument("--api", default=os.getenv("CONECTA_API_URL", "http://localhost:8000"))
    ap.add_argument("--pid", type=int, default=None)
    ap.add_argument("--saida", default=str(SAIDA_PADRAO))
    args = ap.parse_args()
    api = args.api.rstrip("/")

    noticias = sorted(PASTA_NOTICIAS.glob("noticia_*.txt"))
    if not noticias:
        print(f"Nenhuma notícia encontrada em {PASTA_NOTICIAS}.", file=sys.stderr)
        return 1

    try:
        requests.get(f"{api}/saude", timeout=10).raise_for_status()
    except requests.RequestException as exc:
        print(f"API fora do ar em {api} ({exc}). Suba com: uvicorn main:app --app-dir Code/API --port 8000",
              file=sys.stderr)
        return 1

    proc = localizar_api(args.pid)
    if proc is None:
        print("Aviso: não consegui medir a RAM da API (instale psutil: pip install psutil, "
              "ou passe --pid). Os tempos serão registrados normalmente.", file=sys.stderr)
    ram_inicial = ram_api(proc)
    print(f"RAM da API antes da 1ª chamada: {ram_inicial if ram_inicial is not None else 'n/d'} MB")

    linhas, brutos, vistos = [], [], set()
    for arq in noticias:
        n = int(arq.stem.split("_")[-1])
        texto = arq.read_text(encoding="utf-8").strip()
        for tarefa in TAREFAS:
            primeira = tarefa not in vistos
            vistos.add(tarefa)
            r = chamar(api, tarefa, texto)
            ram = ram_api(proc)
            tempo_api = r["dados"].get("tempo_ms") if r["ok"] else None
            nota = " **(1ª chamada: inclui carga do modelo)**" if primeira else ""
            linhas.append(
                f"| {n} | {tarefa} | {esc(descrever(tarefa, r))}{nota} | "
                f"{tempo_api if tempo_api is not None else '—'} | {r['total_ms']} | "
                f"{ram if ram is not None else 'n/d'} | _preencher_ |"
            )
            brutos.append({"noticia": n, "tarefa": tarefa, "http": r["status"],
                           "total_ms": r["total_ms"], "ram_api_mb": ram, "resposta": r.get("dados", r.get("erro"))})
            print(f"notícia {n} · {tarefa:<10} · HTTP {r['status']} · {r['total_ms']} ms · "
                  f"RAM {ram if ram is not None else 'n/d'} MB")

    ps = _psutil()
    ram_total = f"{ps.virtual_memory().total / 1024**3:.1f} GB" if ps else "n/d"
    try:
        status = requests.get(f"{api}/llm/status", timeout=10).json()
    except (requests.RequestException, ValueError):
        status = {}

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    md = [
        "# Registro de testes dos modelos LLM locais (TP4)",
        "",
        f"Gerado por `Code/Modeling/registrar_testes_llm.py` em {dt.datetime.now():%Y-%m-%d %H:%M}.",
        "",
        "## Ambiente",
        "",
        f"- Sistema: {platform.platform()} · Python {platform.python_version()}",
        f"- CPUs lógicas: {os.cpu_count()} · RAM total: {ram_total}",
        f"- API: `{api}` · RAM do processo da API antes da 1ª chamada: "
        f"{ram_inicial if ram_inicial is not None else 'n/d'} MB",
        f"- Status dos modelos (`GET /llm/status`): `{json.dumps(status, ensure_ascii=False)}`",
        "",
        "## Resultados",
        "",
        "`Tempo API` é o `tempo_ms` devolvido pela rota; `Tempo total` inclui a rede local. "
        "`RAM` é o maior RSS (MB) do processo da API logo após a chamada.",
        "",
        "| Notícia | Tarefa | Resultado | Tempo API (ms) | Tempo total (ms) | RAM da API (MB) | Avaliação (adequado? erros?) |",
        "|---|---|---|---|---|---|---|",
        *linhas,
        "",
        "## Respostas brutas",
        "",
        "```json",
        json.dumps(brutos, ensure_ascii=False, indent=2),
        "```",
        "",
    ]
    saida.write_text("\n".join(md), encoding="utf-8")
    print(f"\nRegistro salvo em: {saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
