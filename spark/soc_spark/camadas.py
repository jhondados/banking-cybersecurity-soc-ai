"""As três camadas: bruta, limpa e pronta para decisão.

bruta   exatamente o que chegou, com o dia de chegada. Nunca é corrigida.
limpa   formato conferido, sem repetição, com a identidade trocada por um código e o dia em que o fato aconteceu.
pronta  uma linha por identidade e hora, com o quanto cada sinal foge do costume e as dez regras.
"""
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window

from bancosec.cenario import SINAIS, TREINO
from bancosec.deteccao import DESVIO, REGRAS

from .eventos import FONTES, INICIO, MAXIMO

FORMATO = T.StructType([
    T.StructField("id", T.StringType()), T.StructField("quando", T.TimestampType()), T.StructField("fonte", T.StringType()),
    T.StructField("entidade", T.StringType()), T.StructField("tipo", T.StringType()), T.StructField("ip", T.StringType()),
    T.StructField("dados", T.StructType([T.StructField(s, T.DoubleType()) for s in SINAIS])),
    T.StructField("_ruim", T.StringType())])
c = F.col
# as mesmas dez regras de bancosec/deteccao.py, na mesma ordem
REGRAS_SPARK = [
    "falhas >= 60", "mfa_negado >= 4", "chave_fora >= 1", "pais_novo >= 1 AND aparelho_novo >= 1", "arquivos >= 1000",
    "ids_em_sequencia >= 0.3D", "pix_mil >= 4000 AND destinos_novos >= 15", "pedidos_api >= 12000", "texto_suspeito >= 2", "mb_saida >= 250"]
assert len(REGRAS_SPARK) == len(REGRAS)


def bruta(spark, entrada):
    """Lê com formato fixo. A linha quebrada não derruba o processo: ela vai para a coluna _ruim."""
    return (spark.read.schema(FORMATO).option("columnNameOfCorruptRecord", "_ruim").option("mode", "PERMISSIVE").json(entrada)
            .withColumn("chegada", F.to_date("chegada")))


def confere(df):
    """Escreve o motivo de recusa de cada linha, ou nulo quando ela está boa."""
    negativo = F.lit(False)
    for s in SINAIS:
        negativo = negativo | F.coalesce(c(f"dados.{s}") < 0, F.lit(False))
    return df.withColumn("motivo", F.when(c("_ruim").isNotNull(), "linha quebrada")
                         .when(c("id").isNull() | c("quando").isNull() | c("entidade").isNull(), "campo obrigatório vazio")
                         .when(~c("fonte").isin(*FONTES, "sinal_de_vida") | c("fonte").isNull(), "fonte desconhecida")
                         .when(negativo, "valor impossível"))


def limpa(conferida, chave):
    """Tira repetições e dados que identificam alguém. O código da identidade só pode ser refeito por quem tem a chave."""
    primeira = Window.partitionBy("id").orderBy("chegada")
    return (conferida.where(c("motivo").isNull()).withColumn("_n", F.row_number().over(primeira)).where("_n = 1")
            .select("id", "quando", "fonte", "tipo", "chegada",
                    F.sha2(F.concat_ws("|", F.lit(chave), "entidade"), 256).alias("quem"),
                    F.regexp_replace("ip", r"\.\d+$", ".0").alias("rede"),
                    F.to_date("quando").alias("data"), F.hour("quando").alias("hora"), "dados"))


def sinais_por_hora(df, inicio=INICIO):
    somas = [F.coalesce((F.max if s in MAXIMO else F.sum)(f"dados.{s}"), F.lit(0.0)).alias(s) for s in SINAIS]
    return (df.groupBy("quem", "tipo", "data", "hora").agg(*somas)
            .withColumn("dia", F.datediff("data", F.lit(inicio.isoformat()).cast("date"))))


def costume(horas):
    """Média de cada sinal por identidade, só com os dias de treino. Usar os outros dias seria espiar o futuro."""
    return horas.where(c("dia") < TREINO).groupBy("quem").agg(*[F.avg(F.log1p(s)).alias("costume_" + s) for s in DESVIO])


def pronta(horas, media):
    """A tabela de costume é pequena, então ela é copiada para todas as tarefas em vez de mover os registros."""
    df = horas.join(F.broadcast(media), "quem", "left")
    for s in DESVIO:
        df = df.withColumn("desvio_" + s, F.log1p(s) - F.coalesce("costume_" + s, F.lit(0.0))).drop("costume_" + s)
    df = (df.withColumn("fora_do_horario", ((c("hora") < 7) | (c("hora") > 20)).cast("double"))
          .withColumn("fim_de_semana", (F.dayofweek("data").isin(1, 7)).cast("double")))
    nomes = F.array(*[F.when(F.expr(r), F.lit(REGRAS[k][0])) for k, r in enumerate(REGRAS_SPARK)])
    return df.withColumn("regras", F.array_compact(nomes)).withColumn("aviso_regra", F.size("regras") > 0)


def roda(spark, entrada, saida, chave, inicio=INICIO):
    """Processa tudo e devolve o relatório de qualidade. Rodar de novo dá o mesmo resultado."""
    conf = confere(bruta(spark, entrada)).cache()  # o Spark exige cache para contar só a coluna de linhas quebradas
    lidas = conf.count()
    recusas = {r["motivo"]: r["count"] for r in conf.where(c("motivo").isNotNull()).groupBy("motivo").count().collect()}
    conf.where(c("motivo").isNotNull()).select("chegada", "motivo", "_ruim", "id").write.mode("overwrite").partitionBy("chegada").parquet(f"{saida}/recusados")
    limpa(conf, chave).repartition("data").write.mode("overwrite").partitionBy("data").parquet(f"{saida}/limpa")
    conf.unpersist()
    boa = spark.read.parquet(f"{saida}/limpa")
    boas, atrasadas = boa.agg(F.count("*"), F.sum((c("chegada") > c("data")).cast("int"))).first()
    horas = sinais_por_hora(boa, inicio).cache()
    media = costume(horas)
    media.write.mode("overwrite").parquet(f"{saida}/costume")
    pronta(horas, media).repartition("data").write.mode("overwrite").partitionBy("data").parquet(f"{saida}/pronta")
    horas.unpersist()
    return dict(lidas=lidas, recusadas=recusas, repetidas=lidas - sum(recusas.values()) - boas, limpas=boas, atrasadas=int(atrasadas or 0),
                horas=spark.read.parquet(f"{saida}/pronta").count())


def refaz_dia(spark, entrada, saida, chave, dia_chegada):
    """Rotina diária: relê os dias tocados pelo que chegou hoje e troca só esses dias."""
    b = bruta(spark, entrada)
    novos = confere(b.where(c("chegada") == dia_chegada)).where(c("motivo").isNull())
    datas = [r[0] for r in novos.select(F.to_date("quando")).distinct().collect()]
    if not datas:
        return []
    perto = b.where(c("chegada").between(F.lit(min(datas)), F.lit(dia_chegada).cast("date")))
    nova = limpa(confere(perto), chave).where(c("data").isin(datas))
    nova.repartition("data").write.mode("overwrite").partitionBy("data").parquet(f"{saida}/limpa")
    boa = spark.read.parquet(f"{saida}/limpa").where(c("data").isin(datas))
    media = spark.read.parquet(f"{saida}/costume")
    pronta(sinais_por_hora(boa), media).repartition("data").write.mode("overwrite").partitionBy("data").parquet(f"{saida}/pronta")
    return sorted(datas)
