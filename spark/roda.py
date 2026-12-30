"""Roda o módulo inteiro: gera os registros, processa no Spark, compara com o motor original e simula o Brasil.

python spark/roda.py soc     registros brutos até os avisos, com a comparação
python spark/roda.py brasil  golpes simulados por município, para o mapa
"""
import json
import os
import sys
import time
from hashlib import sha256
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "spark")]
os.environ["PYTHONPATH"] = os.pathsep.join([str(RAIZ), str(RAIZ / "spark"), os.environ.get("PYTHONPATH", "")])

import numpy as np  # noqa: E402

from bancosec import avalia, cenario, deteccao  # noqa: E402
from soc_spark import brasil, camadas, eventos  # noqa: E402
from soc_spark.sessao import abre  # noqa: E402

DADOS = Path(os.environ.get("SOC_DADOS", RAIZ / "spark" / "dados"))
CHAVE = os.environ.get("SOC_CHAVE", "chave-de-demonstracao")  # em um banco, viria de um cofre de segredos


def codigo(ent, chave=CHAVE):
    return sha256(f"{chave}|{cenario.nome(int(ent))}".encode()).hexdigest()


def na_ordem_do_motor(d, pdf, chave=CHAVE):
    """Coloca a tabela do Spark na ordem do motor em NumPy, para comparar linha por linha."""
    quem = {codigo(e, chave): int(e) for e in np.unique(d["ent"])}
    pos = {k: i for i, k in enumerate(zip(d["ent"].tolist(), d["dia"].tolist(), d["hora"].tolist()))}
    i = np.array([pos[(quem[q], a, h)] for q, a, h in zip(pdf["quem"], pdf["dia"].tolist(), pdf["hora"].tolist())])
    assert len(np.unique(i)) == len(d["ent"]) == len(i), "faltou ou sobrou hora"
    return pdf.iloc[np.argsort(i)].reset_index(drop=True)


def soc():
    t0 = time.time()
    p = avalia.prepara(7)
    d = p["d"]
    t1 = time.time()
    defeitos = eventos.grava(d, DADOS / "entrada")
    t2 = time.time()
    s = abre()
    t3 = time.time()
    q = camadas.roda(s, str(DADOS / "entrada"), str(DADOS), CHAVE)
    t4 = time.time()
    print("qualidade", q, flush=True)
    desvios = ["desvio_" + x for x in deteccao.DESVIO]
    pdf = s.read.parquet(str(DADOS / "pronta")).select("quem", "dia", "hora", *cenario.SINAIS, *desvios, "fora_do_horario", "fim_de_semana", "aviso_regra").toPandas()
    pdf = na_ordem_do_motor(d, pdf)
    F = np.column_stack([pdf[cenario.SINAIS + desvios + ["fora_do_horario", "fim_de_semana"]].to_numpy(float), d["tipo"]])
    regra = pdf["aviso_regra"].to_numpy(bool)
    aviso = (p["gb"].predict_proba(F)[:, 1] >= p["corte"]) | regra | (-p["iso"].score_samples(F) >= p["corte_iso"])
    # a soma em ordem diferente muda a 14ª casa decimal. Com 9 casas nos dois lados, os avisos precisam ser iguais.
    a, b, y = np.round(p["F"], 9), np.round(F, 9), p["y"]
    gb, iso = deteccao.treina(a, y, d["dia"]), deteccao.isolamento(a, y, d["dia"])
    igual9 = int((gb.predict_proba(a)[:, 1] != gb.predict_proba(b)[:, 1]).sum() + (iso.score_samples(a) != iso.score_samples(b)).sum())
    r = dict(defeitos_colocados=defeitos, qualidade=q, maior_diferenca=float(np.abs(F - p["F"]).max()), regras_diferentes=int((regra != p["R"].any(1)).sum()),
             avisos_motor=int(p["aviso"].sum()), avisos_spark=int(aviso.sum()), avisos_diferentes=int((aviso != p["aviso"]).sum()), notas_diferentes_com_9_casas=igual9,
             medida=deteccao.mede(aviso, d), segundos=dict(motor=round(t1 - t0, 1), gerar_registros=round(t2 - t1, 1), abrir_spark=round(t3 - t2, 1), processar=round(t4 - t3, 1)))
    exemplo(s, d)
    s.stop()
    return r


def exemplo(s, d):
    """Guarda o caminho de um registro de ataque pelas camadas, para o painel mostrar passo a passo."""
    a = next(x for x in d["ataques"] if x["tipo"] == "fornecedor_pix" and x["parte"] == "teste")
    e, h = a["etapas"][2]["entidade"], a["etapas"][2]["hora"]
    dia, hora, data = h // 24, h % 24, (eventos.INICIO + eventos.dt.timedelta(days=h // 24)).isoformat()
    bruto = [x["value"] for x in s.read.text(str(DADOS / "entrada")).where(f"value LIKE '%{cenario.nome(e)}%' AND value LIKE '%{data}T{hora:02d}:%'").select("value").collect()]
    quem = codigo(e)
    limpo = [json.loads(x) for x in s.read.parquet(str(DADOS / "limpa")).where(f"quem = '{quem}' AND data = '{data}' AND hora = {hora}").toJSON().collect()]
    pronto = json.loads(s.read.parquet(str(DADOS / "pronta")).where(f"quem = '{quem}' AND dia = {dia} AND hora = {hora}").toJSON().first())
    (RAIZ / "mapa" / "dados" / "exemplo.json").write_text(json.dumps(dict(ataque=cenario.NOMES_ATAQUE[a["tipo"]], bruto=bruto, limpo=limpo, pronto=pronto), ensure_ascii=False, indent=1), encoding="utf-8")


def mapa():
    pasta = RAIZ / "mapa" / "dados"
    t = time.time()
    s = abre()
    g = brasil.simula(brasil.municipios(s, pasta / "municipios.json")).cache()
    linhas = g.count()
    n = brasil.exporta(g, pasta)
    tot = [x.asDict() for x in brasil.resumo(g).collect()]
    s.stop()
    return dict(linhas=linhas, municipios=n, brasil=tot[0], estados=len(tot) - 1, segundos=round(time.time() - t, 1))


if __name__ == "__main__":
    o = sys.argv[1] if len(sys.argv) > 1 else "soc"
    r = {"soc": soc, "brasil": mapa}[o]()
    (RAIZ / "spark" / f"medidas-{o}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))
