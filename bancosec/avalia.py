"""Junta as peças: cria o banco, detecta em camadas, agrupa em incidentes e guarda o que o painel e os testes usam."""
import numpy as np

from . import agentes, cenario, correlacao, deteccao

POR_DIA = 20  # avisos por dia que o modelo treinado pode gerar
POR_DIA_ISO = 6  # avisos por dia do modelo que só conhece o normal


def prepara(seed=7):
    d = cenario.cria(seed)
    y = d["camp"] >= 0
    F, media = deteccao.atributos(d)
    R = deteccao.regras(d["X"])
    gb, iso = deteccao.treina(F, y, d["dia"]), deteccao.isolamento(F, y, d["dia"])
    s, z = gb.predict_proba(F)[:, 1], -iso.score_samples(F)
    c, cz = deteccao.corte_por_dia(s, d["dia"], POR_DIA), deteccao.corte_por_dia(z, d["dia"], POR_DIA_ISO)
    aviso, nota = (s >= c) | R.any(1) | (z >= cz), np.maximum(s, np.where(R.any(1), .6, 0))
    inc = correlacao.incidentes(d, aviso, nota)
    return dict(d=d, y=y, F=F, media=media, R=R, gb=gb, iso=iso, s=s, z=z, corte=c, corte_iso=cz, aviso=aviso, nota=nota, inc=inc,
                verdade=[correlacao.verdade(d, i) for i in inc], evidencias=[correlacao.evidencias(d, i, media, R, nota) for i in inc])


def mede_agente(p):
    """Investigador por regras em todos os incidentes do teste."""
    v = np.array(p["verdade"])
    h = [agentes.investiga_regras(e) for e in p["evidencias"]]
    diz = np.array([x["ataque"] for x in h])
    return dict(incidentes=len(v), com_ataque=int((v >= 0).sum()), confirmados_certos=int((diz & (v >= 0)).sum()), confirmados_a_toa=int((diz & (v < 0)).sum()),
                tipo_certo=sum(x["tipo"] == p["d"]["ataques"][c]["tipo"] for x, c in zip(h, v) if c >= 0))
