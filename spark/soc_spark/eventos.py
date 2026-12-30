"""Transforma o banco simulado do projeto em registros brutos, como chegariam de oito sistemas diferentes.

Os defeitos são de propósito: linhas repetidas, quebradas, com valor impossível e que chegam no dia seguinte.
"""
import datetime as dt
import gzip
import json
from pathlib import Path

import numpy as np

from bancosec.cenario import DIAS, I, SINAIS, TIPOS, nome

INICIO = dt.date(2026, 6, 1)  # uma segunda-feira, porque o simulador conta a semana a partir dela
FONTES = {
    "identidade": ["falhas", "mfa_negado", "pais_novo", "aparelho_novo"],
    "rede": ["maquinas", "mb_saida"],
    "banco_de_dados": ["consultas"],
    "computador": ["comandos_admin", "programa_raro", "arquivos"],
    "cofre_de_chaves": ["chave_fora"],
    "pix": ["pix_mil", "destinos_novos"],
    "api": ["pedidos_api", "ids_em_sequencia"],
    "assistente_ia": ["texto_suspeito"],
}
MAXIMO = {"pais_novo", "aparelho_novo", "ids_em_sequencia"}  # estes usam o maior valor da hora, os outros somam
assert sorted(s for v in FONTES.values() for s in v) == sorted(SINAIS)


def _linhas(d, r):
    """Um dicionário por registro. Quando um sinal é grande, ele chega dividido em dois registros da mesma hora."""
    n = len(d["ent"])
    partir = r.random((n, len(FONTES))) < .25
    minuto = r.integers(0, 60, (n, len(FONTES), 2))
    X = d["X"]
    for i in range(n):
        base = dict(entidade=nome(int(d["ent"][i])), tipo=TIPOS[int(d["tipo"][i])])
        dia, hora = int(d["dia"][i]), int(d["hora"][i])
        data = (INICIO + dt.timedelta(days=dia)).isoformat()
        vazio = True
        for f, (fonte, sinais) in enumerate(FONTES.items()):
            v = {s: float(X[i, I[s]]) for s in sinais if X[i, I[s]] != 0}
            if not v:
                continue
            vazio = False
            partes = [v]
            if partir[i, f]:
                a = {s: x if s in MAXIMO else float(np.floor(x / 2)) for s, x in v.items()}
                partes = [a, {s: x if s in MAXIMO else x - a[s] for s, x in v.items()}]
            for p, dados in enumerate(partes):
                yield dia, dict(id=f"{i:07d}-{f}-{p}", quando=f"{data}T{hora:02d}:{minuto[i, f, p]:02d}:00-03:00", fonte=fonte,
                                **base, ip=f"10.{i % 200}.{f}.{(i * 7) % 250 + 1}", dados=dados)
        if vazio:  # sem isso, uma hora calma sumiria da média de costume daquela identidade
            yield dia, dict(id=f"{i:07d}-v-0", quando=f"{data}T{hora:02d}:00:00-03:00", fonte="sinal_de_vida", **base, ip=None, dados={})


def grava(d, pasta, seed=11, dias=None):
    """Grava um arquivo por dia de chegada e devolve a contagem dos defeitos colocados."""
    r = np.random.default_rng(seed)
    pasta, cont = Path(pasta), dict(bons=0, repetidos=0, quebrados=0, impossiveis=0, atrasados=0)
    por_dia = [[] for _ in range(DIAS + 1)]
    for dia, e in _linhas(d, r):
        if dias is not None and dia not in dias:
            continue
        t, sorte = json.dumps(e, ensure_ascii=False), r.random(4)
        chega = dia + int(sorte[0] < .01)
        cont["atrasados"] += chega != dia
        cont["bons"] += 1
        por_dia[chega].append(t)
        if sorte[1] < .005:
            por_dia[chega].append(t); cont["repetidos"] += 1
        if sorte[2] < .001:
            por_dia[chega].append(t[: len(t) // 2]); cont["quebrados"] += 1
        if sorte[3] < .001:
            ruim = dict(e, id=e["id"] + "-x", dados={"falhas": -5.0})
            por_dia[chega].append(json.dumps(ruim, ensure_ascii=False)); cont["impossiveis"] += 1
    for dia, linhas in enumerate(por_dia):
        if linhas:
            p = pasta / f"chegada={(INICIO + dt.timedelta(days=dia)).isoformat()}"
            p.mkdir(parents=True, exist_ok=True)
            with gzip.open(p / "registros.jsonl.gz", "wt", encoding="utf-8", compresslevel=3) as a:
                a.write("\n".join(linhas) + "\n")
    return cont
