"""Quanto cada risco pode custar por ano, com incerteza. Segue a ideia do FAIR: vezes por ano × perda por vez."""
import json
from pathlib import Path

import numpy as np

DADOS = json.loads((Path(__file__).parent.parent / "dados/riscos.json").read_text(encoding="utf-8"))
Z90 = 1.2815515655446004


def restante(cen, controles):
    """Frequência e perda que sobram com os controles. Efeitos se multiplicam: dois controles de 50% deixam 25%."""
    c = DADOS["controles"]
    f = np.prod([1 - c[k]["freq"].get(cen, 0) for k in controles]) if controles else 1.0
    p = np.prod([1 - c[k]["perda"].get(cen, 0) for k in controles]) if controles else 1.0
    return float(f), float(p)


def parametros(lo, hi):
    """Lognormal em que 10% das perdas ficam abaixo de lo e 10% acima de hi."""
    a, b = np.log(lo), np.log(hi)
    return (a + b) / 2, (b - a) / (2 * Z90)


def media_anual(cen, controles=()):
    x = DADOS["cenarios"][cen]
    f, p = restante(cen, controles)
    m, s = parametros(*x["perda_mi"])
    return x["vezes_ano"] * f * float(np.exp(m + s * s / 2)) * p


def simula(controles=(), anos=20000, seed=1):
    """Perda total de cada ano simulado, em R$ milhões."""
    r, total = np.random.default_rng(seed), np.zeros(anos)
    for cen, x in DADOS["cenarios"].items():
        f, p = restante(cen, controles)
        n = r.poisson(x["vezes_ano"] * f, anos)
        m, s = parametros(*x["perda_mi"])
        v = r.lognormal(m, s, n.sum()) * p
        total += np.bincount(np.repeat(np.arange(anos), n), weights=v, minlength=anos)
    return total
