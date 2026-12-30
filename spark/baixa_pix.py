"""Baixa do Banco Central o Pix real por município e as fraudes do Pix no país.

python spark/baixa_pix.py PASTA 202311 202611
"""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/"
CAMPOS = "AnoMes,Municipio_Ibge,VL_PagadorPF,QT_PagadorPF,QT_PES_PagadorPF,VL_RecebedorPF,VL_PagadorPJ,VL_RecebedorPJ"


def pega(url, destino):
    if destino.exists():
        return
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                dados = json.load(r)["value"]
            break
        except (OSError, ValueError):
            if tentativa == 2:
                raise
    destino.write_text(json.dumps(dados), encoding="utf-8")


def meses(a, b):
    while a <= b:
        yield a
        a += 89 if a % 100 == 12 else 1


if __name__ == "__main__":
    pasta, de, ate = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    pasta.mkdir(parents=True, exist_ok=True)
    pega(BASE + "EstatisticasFraudesPix(Database=@Database)?%40Database='202011'&%24format=json", pasta / "fraudes.json")
    lista = [(BASE + f"TransacoesPixPorMunicipio(DataBase=@DataBase)?%40DataBase='{m}'&%24filter=AnoMes%20eq%20{m}&%24select={CAMPOS}&%24format=json", pasta / f"{m}.json") for m in meses(de, ate)]
    with ThreadPoolExecutor(4) as p:  # poucas conexões, para não pesar no serviço público
        list(p.map(lambda x: pega(*x), lista))
