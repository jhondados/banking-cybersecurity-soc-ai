"""Grava em um só arquivo o que o painel mostra: avisos e incidentes do teste, modelo, medidas, riscos, planos e normas."""
import json
import sys
from pathlib import Path

import numpy as np

from bancosec import agentes, avalia, risco
from bancosec.cenario import ATAQUES, EXCECOES, QTD, SINAIS, TIPOS, VALIDA, nome
from bancosec.deteccao import COLUNAS, DESVIO, REGRAS

D = Path(__file__).parent / "dados"
CONTA = ["falhas", "mfa_negado", "consultas", "comandos_admin", "destinos_novos", "arquivos", "pedidos_api"]  # o que se conta em unidades (MB e reais ficam de fora)
le = lambda f: json.loads((D / f).read_text(encoding="utf-8"))  # noqa: E731


def arvores(gb):
    out = []
    for (p,) in gb._predictors:
        out.append([[round(float(n["value"]), 5)] if n["is_leaf"] else [int(n["feature_idx"]), float(f"{n['num_threshold']:.6g}"), int(n["left"]), int(n["right"])] for n in p.nodes])
    return dict(base=float(gb._baseline_prediction[0][0]), arvores=out)


def llm():
    """Só o que o painel usa das respostas do modelo de linguagem."""
    if not (D / "llm.json").exists():
        return None
    x = le("llm.json")
    corta = lambda h: dict(ataque=h["ataque"], tipo=h["tipo"])  # noqa: E731
    return dict(modelo=x["modelo"], leitura=le("leitura-resumos.json"), casos=[dict(i=c["i"], real=c["real"], regras=corta(c["regras"]), llm=corta(c["llm"]), uso=c["uso"], **({"hostil": corta(c["hostil"])} if "hostil" in c else {}),
                **({"relatorios": [dict(texto=r["texto"], inventados=r["inventados"]) for r in c["relatorios"]]} if "relatorios" in c else {})) for c in x["casos"]])


def main(saida, ufs=None):
    p = avalia.prepara()
    d, te = p["d"], p["d"]["dia"] >= VALIDA
    linha = {}
    for q, i in enumerate(p["inc"]):
        for x in i["linhas"]:
            linha[x] = q
    ks = sorted(linha)
    izo = p["z"] >= p["corte_iso"]
    tipos = list(ATAQUES)
    avisos = [[int(d["ent"][k]), int((d["dia"][k] - VALIDA) * 24 + d["hora"][k]), round(float(p["s"][k]), 3), int(p["s"][k] >= p["corte"]) + 2 * int(izo[k]) + 4 * int(p["R"][k].any()),
               linha[k], tipos.index(d["ataques"][d["camp"][k]]["tipo"]) if d["camp"][k] >= 0 else -1, int(d["exc"][k]), int(d["agenda"][k]),
               [[j, round(float(v), 2)] for j, v in enumerate(d["X"][k]) if v]] for k in ks]
    inc = []
    for i, v, e in zip(p["inc"], p["verdade"], p["evidencias"]):
        h = agentes.investiga_regras(e)
        inc.append([round(i["prioridade"], 3), int(v), int(h["ataque"]), tipos.index(h["tipo"]) if h["tipo"] else -1, h["confianca"], h["motivo"]])
    ataques = []
    for c, a in enumerate(d["ataques"]):
        if a["parte"] != "teste":
            continue
        L = np.where(d["camp"] == c)[0]
        ataques.append(dict(c=c, tipo=a["tipo"], forca=a["forca"], etapas=[[e["tecnica"], e["tatica"], e["entidade"], e["hora"] - VALIDA * 24] for e in a["etapas"]],
                            linhas=[[int((d["dia"][k] - VALIDA) * 24 + d["hora"][k]), int(d["etapa"][k]), int(p["aviso"][k]), int(d["ent"][k]), round(float(p["s"][k]), 3)] for k in L]))
    h = (d["dia"][te] - VALIDA) * 24 + d["hora"][te]
    por_hora = {s: np.round(np.bincount(h, d["X"][te][:, SINAIS.index(s)], 720)).astype(int).tolist() for s in ("pedidos_api", "falhas", "pix_mil", "consultas")}
    usual = {}
    for t in range(len(TIPOS)):
        e = np.unique(d["ent"][d["tipo"] == t])
        usual[TIPOS[t]] = [round(float(x), 3) for x in np.median(p["media"][e], 0)]
    r = np.random.default_rng(4)
    uf = [None] * (sum(QTD.values()))
    if ufs:
        w = np.array([u["pop"] for u in ufs], float)
        uf = [ufs[i]["uf"] for i in r.choice(len(ufs), len(uf), p=w / w.sum())]
    exemplos = {n: [float(p["s"][k])] + [float(x) for x in p["F"][k]] for n, k in (("a", ks[0]), ("b", ks[200]), ("c", ks[-1]), ("d", 1000))}
    todos = list(risco.DADOS["controles"])
    a0, a1 = risco.simula(), risco.simula(todos)
    out = dict(gerado="30/12/2026", sinais=SINAIS, desvio=DESVIO, colunas=COLUNAS, tipos=tipos, nomes=[ATAQUES[t][0] for t in tipos], etapas={t: [[x[0], x[1], x[2]] for x in ATAQUES[t][1]] for t in tipos},
               identidades=[[nome(e), next(i for i in range(5) if e < sum(list(QTD.values())[:i + 1])), uf[e]] for e in range(sum(QTD.values()))], excecoes=EXCECOES,
               avisos=avisos, incidentes=inc, ataques=ataques, por_hora=por_hora, usual=usual, corte=round(p["corte"], 5), modelo=arvores(p["gb"]), exemplos=exemplos,
               regras=[[n, t, int(p["R"][te][:, i].sum()), int((p["R"][te][:, i] & p["y"][te]).sum())] for i, (n, t, _) in enumerate(REGRAS)],
               total=dict(linhas=int(te.sum()), treino=int((~te).sum()), eventos=int(d["X"][te][:, [SINAIS.index(x) for x in CONTA]].sum())), medidas=le("medidas.json"), llm=llm(),
               acoes=agentes.ACOES, plano=agentes.PLANO, riscos=le("riscos.json"), planos=le("planos.json"), normas=le("normas.json"),
               risco_python=dict(sem=[round(float(a0.mean()), 3), round(float(np.quantile(a0, .95)), 3)], com=[round(float(a1.mean()), 3), round(float(np.quantile(a1, .95)), 3)]))
    Path(saida).write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(avisos), "avisos", len(inc), "incidentes", len(ataques), "ataques", round(Path(saida).stat().st_size / 1e3), "kB", out["risco_python"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else D / "painel.json", json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["ufs"] if len(sys.argv) > 2 else None)
