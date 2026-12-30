"""Junta os dados públicos do IBGE e do Ipea e o contorno dos municípios em arquivos pequenos para o mapa.

Uso: python prepara_ibge.py <pasta com os JSON baixados> <pasta de saída>. Os endereços estão em FONTES.md.
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ESC = 1000  # 0,001 grau, cerca de 110 metros


def le(p, nome):
    return json.loads((p / f"{nome}.json").read_text(encoding="utf-8"))


def serie(d):
    """Valores do IBGE por código do município. Traços e pontos significam ausência, não zero."""
    out = {}
    for r in d[0]["resultados"]:
        for s in r["series"]:
            v = list(s["serie"].values())[0]
            if v.replace(".", "", 1).isdigit():
                k = int(s["localidade"]["id"])
                out[k] = out.get(k, 0) + float(v)
    return out


def ipea(p, nome, nivel="Municípios"):
    return {int(x["TERCODIGO"]): x["VALVALOR"] for x in le(p, nome)["value"] if x["NIVNOME"] == nivel and x["VALDATA"].startswith("2010") and x["VALVALOR"] is not None}


def aneis(topo):
    """Desfaz a codificação TopoJSON e devolve os anéis de cada área, em milésimos de grau."""
    esc, tr = (topo["transform"]["scale"], topo["transform"]["translate"]) if "transform" in topo else ((1, 1), (0, 0))
    arcos = []
    for a in topo["arcs"]:
        q = np.array(a, float)
        if "transform" in topo:
            q = np.cumsum(q, 0)
        arcos.append(np.round((q * esc + tr) * ESC).astype(int))
    for g in next(iter(topo["objects"].values()))["geometries"]:
        polis = {"Polygon": [g.get("arcs")], "MultiPolygon": g.get("arcs")}.get(g["type"], [])
        r = []
        for poli in polis:
            for anel in poli:
                pts = np.vstack([arcos[i] if i >= 0 else arcos[~i][::-1] for i in anel])
                k = np.r_[True, np.any(np.diff(pts, axis=0) != 0, 1)]
                pts = pts[k]
                if len(pts) >= 4:
                    r.append(pts)
        yield int(g["properties"]["codarea"]), r


def compacta(lista):
    """[código, quantidade de anéis, (tamanho, x0, y0, diferenças...)...] em inteiros de 32 e 16 bits."""
    cab, corpo = [], []
    for cod, r in lista:
        cab += [cod, len(r)]
        for a in r:
            cab += [len(a), int(a[0, 0]), int(a[0, 1])]
            corpo.append(np.diff(a, axis=0).ravel())
    v = np.concatenate(corpo)
    assert np.abs(v).max() < 32768
    return np.array(cab, "<i4"), v.astype("<i2")


def salva(p, *vetores):
    b = np.array([len(v) for v in vetores], "<i4").tobytes() + b"".join(v.tobytes() for v in vetores)
    p.write_bytes(gzip.compress(b, 9, mtime=0))


def main(ent, sai):
    sai.mkdir(parents=True, exist_ok=True)
    pe, pc, pib, ido = (serie(le(ent, n)) for n in ("pop_est", "pop_censo", "pib", "idosos"))
    idh = [ipea(ent, n) for n in ("ADH_IDHM", "ADH_IDHM_E", "ADH_IDHM_R", "ADH_IDHM_L")]
    ufs = {e["id"]: e for e in le(ent, "estados")}
    linhas = []
    for m in le(ent, "municipios"):
        k = m["id"]
        uf = k // 100000
        ri = m.get("regiao-imediata") or {}
        linhas.append([k, m["nome"], uf, ri.get("nome", ""), int(pe[k]), int(pc[k]) if k in pc else None,
                       round(pib[k] * 1000 / pc[k]) if k in pib and k in pc else None, round(100 * ido[k] / pc[k], 1) if k in ido and k in pc else None,
                       *[t.get(k) for t in idh]])
    linhas.sort()
    campos = ["cod", "nome", "uf", "regiao_imediata", "pop2026", "pop2022", "pib_pessoa", "idosos", "idhm", "idhm_e", "idhm_r", "idhm_l"]
    nomes = ("ADH_IDHM", "ADH_IDHM_E", "ADH_IDHM_R", "ADH_IDHM_L")
    iuf, ibr = [ipea(ent, n, "Estados") for n in nomes], [ipea(ent, n, "Brasil") for n in nomes]
    estados = [[e["id"], e["sigla"], e["nome"], e["regiao"]["nome"], *[t[e["id"]] for t in iuf]] for e in sorted(ufs.values(), key=lambda e: e["id"])]
    (sai / "municipios.json").write_text(json.dumps(dict(campos=campos, estados=estados, brasil=[next(iter(t.values())) for t in ibr], linhas=linhas), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    geo = [x for u in ufs for x in aneis(le(ent, f"m{u}"))]
    salva(sai / "municipios.geo.gz", *compacta(sorted(geo, key=lambda x: x[0])))
    salva(sai / "estados.geo.gz", *compacta(sorted(aneis(le(ent, "malha_br")), key=lambda x: x[0])))
    tem = {c for c, r in geo if r}
    falta = [x[:2] for x in linhas if x[0] not in tem]
    print("municípios", len(linhas), "| com contorno", len(tem), "| sem contorno", falta, "| fora da lista", [c for c in tem if c not in pe][:5])
    for i, n in enumerate(campos[4:], 4):
        v = [x[i] for x in linhas if x[i] is not None]
        print(f"{n:11} sem dado {len(linhas) - len(v):3} mín {min(v)} máx {max(v)}")
    print("população 2026:", sum(x[4] for x in linhas), "| censo 2022:", sum(x[5] or 0 for x in linhas))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
