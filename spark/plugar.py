"""Liga os dados de um banco ao mapa e à detecção.

python spark/plugar.py exemplo  PASTA                 cria arquivos de um banco inventado, com nomes de coluna diferentes
python spark/plugar.py mapa     PASTA/config.json     confere, protege, soma e monta uma cópia do mapa em PASTA/mapa
python spark/plugar.py registros ENTRADA SAIDA 2026-06-01   roda as camadas e as dez regras nos registros do banco

A chave que protege as contas vem do ambiente: SOC_CHAVE.
"""
import json
import os
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "spark")]
os.environ["PYTHONPATH"] = os.pathsep.join([str(RAIZ), str(RAIZ / "spark"), os.environ.get("PYTHONPATH", "")])

import numpy as np  # noqa: E402

from soc_spark import brasil, camadas, entrada  # noqa: E402
from soc_spark.sessao import abre  # noqa: E402

IBGE = RAIZ / "mapa" / "dados" / "municipios.json"


def exemplo(pasta, contas=60000, ocorrencias=45000, seed=7):
    """Arquivos parecidos com os de um sistema antigo: outros nomes, data brasileira, vírgula no valor e alguns erros de propósito."""
    r, pasta = np.random.default_rng(seed), Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    j = json.loads(IBGE.read_text(encoding="utf-8"))
    cod, pop = np.array([x[0] for x in j["linhas"]]), np.array([x[4] for x in j["linhas"]], float)
    onde = r.choice(cod, contas, p=pop / pop.sum())
    L = [f"{100000 + i};{m}" for i, m in enumerate(onde)]
    L += ["100000;3550308", "900001;9999999"]  # conta repetida e município que não existe
    (pasta / "clientes.csv").write_text("NR_CONTA;CD_IBGE\n" + "\n".join(L) + "\n", encoding="utf-8")
    nomes, taxa, sucesso, perda = ["VISHING", "PHISHING", "ATO", "ROUBO_CEL", "SIM_SWAP", "RAT"], *(np.array([g[i] for g in brasil.GOLPES]) for i in (1, 3, 4))
    q, k = r.integers(0, contas, ocorrencias), r.choice(6, ocorrencias, p=taxa / taxa.sum())
    d, ok = r.integers(0, 1096, ocorrencias), r.random(ocorrencias) < sucesso[k]
    v = r.gamma(1.4, perda[k] / 1.4)
    O = [f"OC{i};{100000 + q[i]};{(date(2024, 1, 1) + timedelta(days=int(d[i]))):%d/%m/%Y};{nomes[k[i]]};{v[i]:.2f};{'S' if ok[i] else 'N'}".replace(".", ",") for i in range(ocorrencias)]
    O += [O[0], O[1], "OCx1;100001;31/02/2025;VISHING;10,00;S", "OCx2;100001;01/02/2025;OUTRO;10,00;S", "OCx3;777;01/02/2025;ATO;10,00;S", "OCx4;100001;01/02/2020;ATO;10,00;S", "OCx5;100001;01/02/2025;ATO;-3,00;S"]
    (pasta / "golpes.csv").write_text("PROTOCOLO;NR_CONTA;DT_FATO;CD_TIPO;VL_PERDA;IN_CONSUMADO\n" + "\n".join(O) + "\n", encoding="utf-8")
    cfg = dict(primeiro_ano=2024, minimo_clientes=10,
               contas=dict(arquivo="clientes.csv", formato="csv", separador=";", colunas=dict(conta="NR_CONTA", municipio="CD_IBGE")),
               ocorrencias=dict(arquivo="golpes.csv", formato="csv", separador=";", decimal=",", formato_data="dd/MM/yyyy", valores_sim=["S"],
                                colunas=dict(id="PROTOCOLO", conta="NR_CONTA", quando="DT_FATO", tipo="CD_TIPO", valor="VL_PERDA", deu_certo="IN_CONSUMADO")),
               tipos=dict(zip(nomes, entrada.TIPOS)))
    (pasta / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


def mapa(s, config, chave):
    config = Path(config).resolve()
    cfg = json.loads(config.read_text(encoding="utf-8"))
    mun = brasil.municipios(s, IBGE).cache()
    contas, boas, recusas = entrada.prepara(s, cfg, chave, mun, str(config.parent))
    contas, boas = contas.cache(), boas.cache()
    vazios = entrada.confere_meses(boas, cfg["primeiro_ano"])
    if vazios:
        raise entrada.ErroDeEntrada(f"Não há ocorrências em {', '.join(vazios)}. O mapa precisa de três anos completos")
    g = entrada.soma(s, contas, boas, mun, cfg["minimo_clientes"]).cache()
    destino = config.parent / "mapa"
    shutil.copytree(RAIZ / "mapa", destino, dirs_exist_ok=True)
    brasil.exporta(g, destino / "dados", f"{cfg['primeiro_ano']}-01", "banco")
    um = g.where("golpe = 0 AND mes = 0").selectExpr("sum(clientes)", "count_if(clientes > 0)").first()
    tot = brasil.resumo(g).first()
    return dict(contas_boas=contas.count(), ocorrencias_boas=boas.count(), recusas={f"{r['tabela']}: {r['motivo']}": r["count"] for r in recusas.groupBy("tabela", "motivo").count().collect()},
                clientes_no_mapa=um[0], municipios_no_mapa=um[1], municipios_escondidos=contas.select("cod").distinct().count() - um[1],
                tentativas=tot["tentativas"], sucessos=tot["sucessos"], perda=tot["perda"], pasta=str(destino))


def registros(s, de, para, inicio, chave):
    r = camadas.roda(s, de, para, chave, date.fromisoformat(inicio))
    r["avisos_por_regra"] = {x["regra"]: x["count"] for x in s.read.parquet(f"{para}/pronta").selectExpr("explode(regras) AS regra").groupBy("regra").count().collect()}
    return r


if __name__ == "__main__":
    try:
        oque, *resto = sys.argv[1:]
        if oque == "exemplo":
            exemplo(resto[0])
            print("Pronto. Agora defina SOC_CHAVE e rode: python spark/plugar.py mapa", Path(resto[0]) / "config.json")
        else:
            s, chave = abre(), os.environ.get("SOC_CHAVE", "")
            if len(chave) < 16:
                raise entrada.ErroDeEntrada("SOC_CHAVE: defina no ambiente uma chave com 16 letras ou mais")
            print(json.dumps(mapa(s, resto[0], chave) if oque == "mapa" else registros(s, *resto, chave), ensure_ascii=False, indent=1))
            s.stop()
    except entrada.ErroDeEntrada as e:
        sys.exit(f"Não deu para ligar os dados:\n{e}")
