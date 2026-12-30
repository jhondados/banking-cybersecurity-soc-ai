"""Golpes simulados contra clientes de um banco inventado, em todos os municípios do Brasil, por 36 meses.

População, renda, idade e IDH são dados reais. Clientes, golpes e perdas são inventados, e a regra é esta:
a taxa de golpes de cada município é sorteada e não depende de IDH, renda ou idade. Nada aqui descreve uma cidade real.
"""
import gzip
import json

import numpy as np
from pyspark.sql import functions as F

MESES = 36  # janeiro de 2024 a dezembro de 2026
# nome, tentativas por mil clientes no mês, crescimento por ano, chance de dar certo, perda média em reais. Tudo premissa de exemplo.
GOLPES = [
    ("Falsa central do banco", 1.6, .22, .045, 2900),
    ("Link falso por mensagem", 3.2, .10, .018, 1100),
    ("Conta invadida com senha vazada", .9, -.08, .030, 2400),
    ("Celular roubado", .7, .05, .070, 3800),
    ("Troca de chip", .25, -.15, .090, 5200),
    ("Acesso remoto ao celular", .6, .35, .060, 4600),
]
SAZONAL = np.array([1.04, .96, .97, .95, 1.0, .98, .97, .98, .97, 1.0, 1.14, 1.12])
SAIDA = "cod int, uf int, golpe int, mes int, clientes int, tentativas int, sucessos int, perda double"


def simula_municipio(cod, uf, pop, seed=2026):
    """O sorteio depende só do código do município. Por isso o resultado é igual com 1 ou 100 máquinas."""
    r, ru = np.random.default_rng([seed, cod]), np.random.default_rng([seed, uf])
    onda = np.zeros(MESES)
    for m in range(1, MESES):  # ondas que atingem o estado inteiro por alguns meses
        onda[m] = .7 * onda[m - 1] + ru.normal(0, .06)
    parte = ru.uniform(.035, .065) * r.lognormal(0, .25)
    clientes = max(5, int(pop * min(parte, .2)))
    local = r.gamma(12, 1 / 12)
    t = np.arange(MESES)
    out = []
    for g, (_, taxa, cresce, sucesso, perda) in enumerate(GOLPES):
        media = clientes / 1000 * taxa * local * r.gamma(16, 1 / 16) * (1 + cresce) ** (t / 12) * SAZONAL[t % 12] * np.exp(onda)
        tent = r.poisson(media * r.gamma(25, 1 / 25, MESES))
        suc = r.binomial(tent, sucesso)
        valor = np.array([r.gamma(1.4 * s, perda / 1.4) if s else 0. for s in suc])
        out.append((g, clientes, tent, suc, valor))
    return out


def _lote(partes):
    import pandas as pd
    for df in partes:
        linhas = []
        for cod, uf, pop in zip(df["cod"], df["uf"], df["pop2026"]):
            for g, cli, tent, suc, val in simula_municipio(int(cod), int(uf), int(pop)):
                linhas += [(cod, uf, g, m, cli, int(tent[m]), int(suc[m]), float(np.round(val[m], 2))) for m in range(MESES)]
        yield pd.DataFrame(linhas, columns=["cod", "uf", "golpe", "mes", "clientes", "tentativas", "sucessos", "perda"])


def municipios(spark, arquivo):
    j = json.load(open(arquivo, encoding="utf-8"))
    n = {c: i for i, c in enumerate(j["campos"])}
    return spark.createDataFrame([(x[n["cod"]], x[n["uf"]], x[n["pop2026"]]) for x in j["linhas"]], "cod int, uf int, pop2026 int")


def simula(mun, partes=8):
    return mun.repartition(partes, "cod").mapInPandas(_lote, SAIDA)


def resumo(golpes):
    """Total do país e de cada estado, em uma passada. O teste compara com o arquivo que o mapa lê."""
    return (golpes.rollup("uf").agg(F.sum("tentativas").alias("tentativas"), F.sum("sucessos").alias("sucessos"), F.round(F.sum("perda"), 2).alias("perda"),
                                    F.countDistinct("cod").alias("municipios")).orderBy(F.col("uf").asc_nulls_first()))


def exporta(golpes, pasta, inicio="2024-01", origem="simulado"):
    """Arquivo compacto para o navegador: município, golpe e mês em ordem. A perda vai em centenas de reais."""
    df = golpes.orderBy("cod", "golpe", "mes").select("clientes", "tentativas", "sucessos", "perda").toPandas()
    tam = len(GOLPES) * MESES
    n = len(df) // tam
    perda = np.round(df["perda"].to_numpy() / 100)
    for v in (df["tentativas"], df["sucessos"], perda):
        assert v.max() < 2 ** 32
    b = np.array([n, len(GOLPES), MESES], "<i4").tobytes() + df["clientes"].to_numpy()[::tam].astype("<i4").tobytes()
    b += b"".join(np.asarray(v).astype("<u4").tobytes() for v in (df["tentativas"], df["sucessos"], perda))
    (pasta / "golpes.bin.gz").write_bytes(gzip.compress(b, 9, mtime=0))
    (pasta / "golpes.json").write_text(json.dumps(dict(meses=MESES, inicio=inicio, origem=origem, golpes=[dict(nome=g[0], taxa=g[1], cresce=g[2], sucesso=g[3], perda=g[4]) for g in GOLPES]),
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    return n
