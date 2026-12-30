"""Testes do módulo Spark. Usam só quatro dias de registros, para rodar rápido."""
import gzip
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "spark")]
os.environ["PYTHONPATH"] = os.pathsep.join([str(RAIZ), str(RAIZ / "spark"), os.environ.get("PYTHONPATH", "")])

import numpy as np  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402

from bancosec import cenario, deteccao  # noqa: E402
from soc_spark import brasil, camadas, eventos  # noqa: E402
from soc_spark.sessao import abre  # noqa: E402

DIAS_TESTE = {48, 49, 50, 51}
CHAVE = "segredo-de-teste"


def tabela(df, colunas):
    return sorted(tuple(r) for r in df.select(*colunas).collect())


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = abre(2, "1g")
        cls.s.conf.set("spark.sql.shuffle.partitions", "2")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.d = cenario.cria(7)
        cls.colocados = eventos.grava(cls.d, cls.tmp / "entrada", dias=DIAS_TESTE)
        cls.q = camadas.roda(cls.s, str(cls.tmp / "entrada"), str(cls.tmp / "a"), CHAVE)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def le(self, nome, pasta="a"):
        return self.s.read.parquet(str(self.tmp / pasta / nome))


class Camadas(Base):
    def test_a_conta_da_qualidade_fecha(self):
        q, k = self.q, self.colocados
        self.assertEqual(q["lidas"], q["limpas"] + q["repetidas"] + sum(q["recusadas"].values()))
        self.assertEqual((q["limpas"], q["repetidas"], q["atrasadas"]), (k["bons"], k["repetidos"], k["atrasados"]))
        self.assertEqual(q["recusadas"], {"linha quebrada": k["quebrados"], "valor impossível": k["impossiveis"]})

    def test_sinais_iguais_ao_motor_original(self):
        d, m = self.d, np.isin(self.d["dia"], list(DIAS_TESTE))
        pdf = self.le("pronta").select("dia", "hora", *cenario.SINAIS).toPandas()
        a = np.column_stack([d["dia"][m], d["hora"][m], d["X"][m]])
        b = pdf.to_numpy(float)
        self.assertEqual(a.shape, b.shape)
        self.assertTrue(np.allclose(a[np.lexsort(np.round(a, 6).T)], b[np.lexsort(np.round(b, 6).T)], atol=1e-6))

    def test_nenhuma_identidade_aparece_depois_da_limpeza(self):
        nomes = {cenario.nome(int(e)) for e in np.unique(self.d["ent"])}
        for t in ("limpa", "pronta", "costume"):
            quem = {r[0] for r in self.le(t).select("quem").distinct().collect()}
            self.assertFalse(quem & nomes, t)
            self.assertTrue(all(len(q) == 64 for q in quem), t)
        self.assertEqual(self.le("limpa").where("rede IS NOT NULL AND NOT endswith(rede, '.0')").count(), 0)

    def test_chave_diferente_muda_o_codigo(self):
        conf = camadas.confere(camadas.bruta(self.s, str(self.tmp / "entrada")).where("chegada = '2026-07-19'"))
        a, b = ({r[0] for r in camadas.limpa(conf, k).select("quem").distinct().collect()} for k in ("um", "dois"))
        self.assertTrue(a and b and not a & b)

    def test_costume_nao_ve_os_dias_depois_do_treino(self):
        h = camadas.sinais_por_hora(self.le("limpa")).cache()
        cols = ["quem", "costume_consultas", "costume_mb_saida"]
        estragado = h.withColumn("consultas", F.when(F.col("dia") >= cenario.TREINO, 1e9).otherwise(F.col("consultas")))
        a, b = tabela(camadas.costume(h), cols), tabela(camadas.costume(estragado), cols)
        self.assertEqual([x[0] for x in a], [x[0] for x in b])
        self.assertTrue(np.allclose([x[1:] for x in a], [x[1:] for x in b]))

    def test_rotina_diaria_chega_no_mesmo_lugar_e_pode_repetir(self):
        ent, sai = self.tmp / "entrada_b", self.tmp / "b"
        pastas = sorted((self.tmp / "entrada").iterdir())
        for p in pastas[:3]:
            shutil.copytree(p, ent / p.name)
        camadas.roda(self.s, str(ent), str(sai), CHAVE)
        for p in pastas[3:]:
            shutil.copytree(p, ent / p.name)
            dia = p.name.split("=")[1]
            for _ in range(2):  # rodar duas vezes não pode duplicar
                tocados = camadas.refaz_dia(self.s, str(ent), str(sai), CHAVE, dia)
            self.assertTrue(tocados)
        for t, cols in (("limpa", ["id", "quem", "hora"]), ("pronta", ["quem", "dia", "hora", "falhas", "arquivos", "aviso_regra"])):
            self.assertEqual(tabela(self.le(t), cols), tabela(self.le(t, "b"), cols), t)

    def test_as_dez_regras_iguais_no_limite(self):
        """Um valor no limite dispara a regra, e 1% abaixo não dispara. Tem que ser igual nos dois motores."""
        lim = [dict(falhas=60), dict(mfa_negado=4), dict(chave_fora=1), dict(pais_novo=1, aparelho_novo=1), dict(arquivos=1000), dict(ids_em_sequencia=.3),
               dict(pix_mil=4000, destinos_novos=15), dict(pedidos_api=12000), dict(texto_suspeito=2), dict(mb_saida=250)]
        linhas = [[float(x.get(s, 0)) * f for s in cenario.SINAIS] for x in lim for f in (1, .99)]
        # mesma ordem nos dois lados
        motor = deteccao.regras(np.array(linhas))
        df = self.s.createDataFrame([(i, *x) for i, x in enumerate(linhas)], ["i", *cenario.SINAIS])
        spark = np.array([[bool(v) for v in r[1:]] for r in df.select("i", *[F.expr(r) for r in camadas.REGRAS_SPARK]).orderBy("i").collect()])
        self.assertTrue(np.array_equal(motor, spark))
        self.assertEqual(int(spark.sum()), 10)


class Brasil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = abre(2, "1g")
        cls.s.conf.set("spark.sql.shuffle.partitions", "2")
        cls.mun = brasil.municipios(cls.s, RAIZ / "mapa" / "dados" / "municipios.json").where("uf IN (12, 14, 16)").cache()

    def test_a_divisao_do_trabalho_nao_muda_o_resultado(self):
        cols = ["cod", "golpe", "mes", "tentativas", "sucessos", "perda"]
        self.assertEqual(tabela(brasil.simula(self.mun, 1), cols), tabela(brasil.simula(self.mun, 5), cols))

    def test_arquivo_do_mapa_tem_os_mesmos_totais(self):
        g = brasil.simula(self.mun, 2).cache()
        with tempfile.TemporaryDirectory() as t:
            n = brasil.exporta(g, Path(t))
            b = gzip.decompress((Path(t) / "golpes.bin.gz").read_bytes())
        v = np.frombuffer(b, "<u4", offset=12 + 4 * n).reshape(3, -1)
        tot = brasil.resumo(g).first()
        self.assertEqual((int(v[0].sum()), int(v[1].sum())), (tot["tentativas"], tot["sucessos"]))
        self.assertEqual(n, self.mun.count())
        self.assertTrue((v[1] <= v[0]).all())

    def test_a_taxa_nao_recebe_idh_renda_ou_idade(self):
        """A simulação só conhece código, estado e população. Cidade nenhuma é tratada pior por ser mais pobre."""
        self.assertEqual(self.mun.columns, ["cod", "uf", "pop2026"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
