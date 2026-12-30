"""Junta avisos que contam a mesma história. A equipe lê incidentes, e não avisos soltos."""
import numpy as np

from .cenario import DIAS, I, VALIDA
from .deteccao import DESVIO, REGRAS

PESO = [.6, 1, 1, .9, .7]  # quanto dói perder o controle de: funcionário, administrador, sistema, fornecedor, origem do app


def incidentes(d, aviso, nota, janela=30, ini=VALIDA):
    """Liga avisos da mesma identidade, ou de identidades conectadas, quando estão a menos de `janela` horas."""
    k = np.where(aviso & (d["dia"] >= ini))[0]
    t = d["dia"][k] * 24 + d["hora"][k]
    pai = np.arange(len(k))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    ultimo = {}
    for i in range(len(k)):  # já está em ordem de tempo
        e, v = int(d["ent"][k[i]]), int(d["veio"][k[i]])
        for q in (e, v):
            if q >= 0 and q in ultimo and t[i] - t[ultimo[q]] <= janela:
                pai[raiz(i)] = raiz(ultimo[q])
        ultimo[e] = i
    g = {}
    for i in range(len(k)):
        g.setdefault(raiz(i), []).append(int(k[i]))
    out = []
    for linhas in g.values():
        p = nota[linhas]
        ents = {int(d["ent"][i]) for i in linhas}
        crit = max(PESO[d["tipo"][i]] for i in linhas)
        out.append(dict(linhas=linhas, prioridade=float((1 - np.prod(1 - np.clip(p, 0, .98))) * crit * min(1.25, .85 + .1 * len(ents) + .04 * len(linhas)))))
    return sorted(out, key=lambda x: -x["prioridade"])


def verdade(d, inc):
    """Resposta certa, usada só para medir: qual ataque está neste incidente, se houver."""
    c = [int(d["camp"][i]) for i in inc["linhas"] if d["camp"][i] >= 0]
    return max(set(c), key=c.count) if c else -1


def evidencias(d, inc, media, R, nota):
    """Tudo o que um investigador pode ver: horário, identidade, sinais fora do costume, regras e agenda."""
    from .cenario import EXCECOES, SINAIS, nome
    ev = []
    for i in inc["linhas"]:
        x, fora = d["X"][i], []
        for j, s in enumerate(SINAIS):
            if s in DESVIO:
                usual = float(np.expm1(media[d["ent"][i], DESVIO.index(s)]))
                if x[j] >= 3 and x[j] > 3 * (usual + 1):
                    fora.append([s, round(float(x[j]), 1), round(usual, 1)])
            elif x[j] >= (.2 if s == "ids_em_sequencia" else 1):
                fora.append([s, round(float(x[j]), 2), 0])
        ev.append(dict(dia=int(d["dia"][i] - VALIDA + 1), hora=int(d["hora"][i]), quem=nome(int(d["ent"][i])), veio_de=nome(int(d["veio"][i])) if d["veio"][i] >= 0 else None,
                       nota=round(float(nota[i]), 3), sinais=fora, regras=[REGRAS[q][0] for q in np.where(R[i])[0]],
                       agenda=EXCECOES[d["exc"][i]] if d["agenda"][i] else None))
    return ev
