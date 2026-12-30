"""Repete a medição em cinco bancos simulados. Também esconde cada tipo de ataque do treino, para saber o que acontece com o que nunca foi visto.

Uso: python medidas.py [semente]. Sem semente, roda as cinco e junta em dados/medidas.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

from bancosec import avalia, deteccao
from bancosec.cenario import ATAQUES, VALIDA

DADOS = Path(__file__).parent / "dados"
SEMENTES, ORCAMENTOS = [7, 11, 23, 42, 58], [3, 5, 10, 15, 20, 30, 45, 60, 90, 120]


def uma(seed):
    p = avalia.prepara(seed)
    d, F, y, dia = p["d"], p["F"], p["y"], p["d"]["dia"]
    tipo = np.array([a["tipo"] for a in d["ataques"]] + [""])[d["camp"]]
    alvo = [i for i, a in enumerate(d["ataques"]) if a["parte"] == "teste"]

    def pega(av):
        return {i for i in alvo if (av & (d["camp"] == i)).any()}
    regra = p["R"].any(1)
    izo = p["z"] >= p["corte_iso"]
    out = dict(seed=seed, ap=[deteccao.ap(p["s"], d), deteccao.ap(p["z"], d)], agente=avalia.mede_agente(p),
               camadas=[deteccao.mede(v, d) for v in (regra, izo, p["s"] >= p["corte"], p["aviso"])],
               curva=[[q, deteccao.mede(p["s"] >= deteccao.corte_por_dia(p["s"], dia, q), d), deteccao.mede(p["z"] >= deteccao.corte_por_dia(p["z"], dia, q), d)] for q in ORCAMENTOS], escondido={})
    for t in ATAQUES:
        s = deteccao.treina(F, y, dia, fora=tipo == t).predict_proba(F)[:, 1]
        a = s >= deteccao.corte_por_dia(s, dia, avalia.POR_DIA)
        qual = {i for i in alvo if d["ataques"][i]["tipo"] == t}
        out["escondido"][t] = [len(qual)] + [len(pega(v) & qual) for v in (p["s"] >= p["corte"], a, izo, regra, a | izo | regra)]
    if seed == SEMENTES[0]:  # quanto o acerto cai quando um sinal é embaralhado
        te, r = np.where(dia >= VALIDA)[0], np.random.default_rng(0)
        k = np.r_[te[y[te]], r.choice(te[~y[te]], 15000, replace=False)]
        base, imp = deteccao.average_precision_score(y[k], p["gb"].predict_proba(F[k])[:, 1]), {}
        for s in deteccao.SINAIS + ["fora_do_horario"]:
            c = [deteccao.COLUNAS.index(x) for x in (s, "desvio_" + s) if x in deteccao.COLUNAS]
            v = []
            for _ in range(3):
                G = F[k].copy()
                G[:, c] = G[r.permutation(len(k))][:, c]
                v.append(base - deteccao.average_precision_score(y[k], p["gb"].predict_proba(G)[:, 1]))
            imp[s] = round(float(np.mean(v)), 4)
        out["importancia"] = imp
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        s = int(sys.argv[1])
        (DADOS / f"parte-{s}.json").write_text(json.dumps(uma(s)), encoding="utf-8")
    else:
        partes = [json.loads((DADOS / f"parte-{s}.json").read_text(encoding="utf-8")) if (DADOS / f"parte-{s}.json").exists() else uma(s) for s in SEMENTES]
        (DADOS / "medidas.json").write_text(json.dumps(partes, ensure_ascii=False), encoding="utf-8")
        print(len(partes), "bancos medidos")
