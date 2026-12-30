"""Junta o Pix real do Banco Central em um arquivo compacto para o mapa.

python spark/baixa_pix.py  PASTA 202312 202611
python spark/prepara_pix.py PASTA 202312 202611
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

from baixa_pix import meses

DADOS = Path(__file__).resolve().parent.parent / "mapa" / "dados"

if __name__ == "__main__":
    pasta, lista = Path(sys.argv[1]), list(meses(int(sys.argv[2]), int(sys.argv[3])))
    j = json.loads((DADOS / "municipios.json").read_text(encoding="utf-8"))
    pos = {x[0]: i for i, x in enumerate(j["linhas"])}
    valor, pessoas, fora, faltam = np.zeros((len(pos), len(lista)), "<u4"), np.zeros(len(pos), "<i4"), set(), {}
    for m, am in enumerate(lista):
        linhas = json.loads((pasta / f"{am}.json").read_text(encoding="utf-8"))
        vistos = set()
        for x in linhas:
            assert x["AnoMes"] == am
            i = pos.get(x["Municipio_Ibge"])
            if i is None:
                fora.add(x["Municipio_Ibge"])
                continue
            assert i not in vistos, f"município repetido em {am}"
            vistos.add(i)
            valor[i, m] = round((x["VL_PagadorPF"] or 0) / 1000)  # em milhares de reais
            if am == lista[-1]:
                pessoas[i] = x["QT_PES_PagadorPF"] or 0
        faltam[am] = len(pos) - len(vistos)
        print(am, len(linhas), "R$ bi:", round(valor[:, m].sum() / 1e6, 1))
    (DADOS / "pix.bin.gz").write_bytes(gzip.compress(np.array([len(pos), len(lista)], "<i4").tobytes() + pessoas.tobytes() + valor.tobytes(), 9, mtime=0))
    f = sorted(json.loads((pasta / "fraudes.json").read_text(encoding="utf-8")), key=lambda x: x["AnoMes"])
    fr = dict(inicio=f[0]["AnoMes"], fim=f[-1]["AnoMes"], aceitos=[x["Qtdecontestacoesaceitas"] for x in f], por_100_mil=[round(x["Qtdecontestacoesaceitasacada100mil"], 3) for x in f],
              valor=[round(x["ValorPixcontestadosaceitos"]) for x in f], devolvido=[round(x["ValorPixdevolvidosintegralmente"] + x["ValorPixdevolvidosparcialmente"]) for x in f])
    assert [x["AnoMes"] for x in f] == list(meses(fr["inicio"], fr["fim"])), "falta algum mês nas fraudes"
    (DADOS / "pix.json").write_text(json.dumps(dict(inicio=lista[0], fim=lista[-1], municipios_sem_dado=faltam, total_mil=int(valor.sum()), fraudes=fr), ensure_ascii=False), encoding="utf-8")
    print("fora do mapa:", fora, "| sem dado:", sorted(set(faltam.values())), "| KB:", (DADOS / "pix.bin.gz").stat().st_size // 1024)
