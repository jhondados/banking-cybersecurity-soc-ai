"""Entrada para os dados de um banco: ele diz qual coluna é qual, e o módulo confere, protege e soma.

Entram duas tabelas do banco, com os nomes de coluna que ele já usa:
contas       uma linha por conta, com o código IBGE do município do cliente
ocorrencias  uma linha por tentativa de golpe

Sai só a soma por município, golpe e mês. Nenhuma conta vai para o mapa.
"""
from datetime import date

from pyspark.sql import functions as F
from pyspark.sql.window import Window

from .brasil import GOLPES, MESES

c = F.col
TIPOS = ["falsa_central", "link_falso", "conta_invadida", "celular_roubado", "troca_de_chip", "acesso_remoto"]  # mesma ordem de GOLPES
CAMPOS = {"contas": ["conta", "municipio"], "ocorrencias": ["id", "conta", "quando", "tipo", "valor", "deu_certo"]}
assert len(TIPOS) == len(GOLPES)


class ErroDeEntrada(ValueError):
    """Erro que a pessoa consegue corrigir no arquivo de configuração."""


def confere_config(cfg, chave):
    erros = []
    for t, campos in CAMPOS.items():
        colunas = cfg.get(t, {}).get("colunas", {})
        erros += [f"{t}: diga qual coluna é “{f}”" for f in campos if not colunas.get(f)]
        if not cfg.get(t, {}).get("arquivo"):
            erros.append(f"{t}: diga onde está o arquivo ou a tabela")
    ruins = sorted(set(cfg.get("tipos", {}).values()) - set(TIPOS))
    if ruins or not cfg.get("tipos"):
        erros.append(f"tipos: use só {', '.join(TIPOS)}" + (f". Não conheço {', '.join(ruins)}" if ruins else ""))
    if not isinstance(cfg.get("primeiro_ano"), int):
        erros.append("primeiro_ano: diga o primeiro dos três anos completos, como 2024")
    if not isinstance(cfg.get("minimo_clientes"), int) or cfg["minimo_clientes"] < 5:
        erros.append("minimo_clientes: use um número de 5 ou mais. Cidade com menos clientes não aparece")
    if not chave or len(chave) < 16:
        erros.append("SOC_CHAVE: defina no ambiente uma chave com 16 letras ou mais. Ela não vai no arquivo")
    if erros:
        raise ErroDeEntrada("\n".join(erros))


def abre(spark, parte, nome, pasta=""):
    """Lê CSV, JSON, Parquet ou uma tabela do catálogo, e devolve as colunas com os nomes do módulo, como texto."""
    formato, onde = parte.get("formato", "csv"), parte["arquivo"]
    if formato == "tabela":
        df = spark.table(onde)
    else:
        le = spark.read.option("header", True).option("sep", parte.get("separador", ",")) if formato == "csv" else spark.read
        df = le.format(formato).load(onde if "://" in onde or onde.startswith("/") else f"{pasta}/{onde}")
    faltam = [f"{x} (para “{f}”)" for f, x in parte["colunas"].items() if x not in df.columns]
    if faltam:
        raise ErroDeEntrada(f"{nome}: não achei a coluna {', '.join(faltam)}. O arquivo tem: {', '.join(df.columns)}")
    return df.select(*[F.trim(c(f"`{parte['colunas'][f]}`").cast("string")).alias(f) for f in CAMPOS[nome]])


def prepara(spark, cfg, chave, mun, pasta=""):
    """Confere cada linha, troca a conta por um código e separa o que não serve, com o motivo."""
    confere_config(cfg, chave)
    codigo = F.sha2(F.concat_ws("|", F.lit(chave), "conta"), 256)
    cods = mun.select(c("cod").alias("cod_ibge"))
    ct = abre(spark, cfg["contas"], "contas", pasta).withColumn("_n", F.row_number().over(Window.partitionBy("conta").orderBy("municipio")))
    ct = ct.withColumn("cod", c("municipio").cast("int")).join(F.broadcast(cods), c("cod") == c("cod_ibge"), "left")
    ct = ct.withColumn("motivo", F.when(F.coalesce(c("conta"), F.lit("")) == "", "conta vazia").when(c("_n") > 1, "conta repetida").when(c("cod_ibge").isNull(), "município fora da lista do IBGE"))
    contas = ct.where("motivo IS NULL").select(codigo.alias("quem"), "cod")

    tipos = F.create_map(*[x for de, para in cfg["tipos"].items() for x in (F.lit(de.strip().lower()), F.lit(TIPOS.index(para)))])
    ano = cfg["primeiro_ano"]
    oc = abre(spark, cfg["ocorrencias"], "ocorrencias", pasta)
    oc = (oc.withColumn("_n", F.row_number().over(Window.partitionBy("id").orderBy("quando")))
          .withColumn("dia", F.to_date(F.expr(f"try_to_timestamp(quando, '{cfg['ocorrencias'].get('formato_data', 'yyyy-MM-dd')}')")))
          .withColumn("reais", F.regexp_replace("valor", ",", ".").cast("double") if cfg["ocorrencias"].get("decimal") == "," else c("valor").cast("double"))
          .withColumn("golpe", tipos[F.lower("tipo")]).withColumn("certo", F.lower("deu_certo").isin(*[str(v).lower() for v in cfg["ocorrencias"].get("valores_sim", ["1", "true", "sim", "s"])]))
          .withColumn("quem", codigo).join(contas.withColumnRenamed("cod", "cod_conta"), "quem", "left")
          .withColumn("mes", (F.year("dia") - ano) * 12 + F.month("dia") - 1))
    oc = oc.withColumn("motivo", F.when(F.coalesce(c("id"), F.lit("")) == "", "sem id").when(c("_n") > 1, "ocorrência repetida").when(c("dia").isNull(), "data que não entendi")
                       .when(~c("mes").between(0, MESES - 1), "fora dos três anos").when(c("golpe").isNull(), "tipo de golpe sem correspondência")
                       .when(c("reais").isNull() | (c("reais") < 0), "valor que não entendi").when(c("cod_conta").isNull(), "conta desconhecida"))
    boas = oc.where("motivo IS NULL").select(c("cod_conta").alias("cod"), "golpe", "mes", c("certo").cast("int").alias("sucesso"), F.when(c("certo"), c("reais")).otherwise(0.0).alias("perda"))
    recusas = ct.where("motivo IS NOT NULL").select(F.lit("contas").alias("tabela"), "motivo").unionByName(oc.where("motivo IS NOT NULL").select(F.lit("ocorrencias").alias("tabela"), "motivo"))
    return contas, boas, recusas


def soma(spark, contas, boas, mun, minimo):
    """Soma por município, golpe e mês, com zero onde não houve nada. Cidade com poucos clientes sai inteira: ali seria fácil adivinhar quem é."""
    cli = contas.groupBy("cod").agg(F.count("*").cast("int").alias("clientes")).where(c("clientes") >= minimo)
    grade = mun.select("cod", "uf").crossJoin(spark.range(len(TIPOS)).select(c("id").cast("int").alias("golpe"))).crossJoin(spark.range(MESES).select(c("id").cast("int").alias("mes")))
    s = boas.groupBy("cod", "golpe", "mes").agg(F.count("*").cast("int").alias("tentativas"), F.sum("sucesso").cast("int").alias("sucessos"), F.round(F.sum("perda"), 2).alias("perda"))
    g = grade.join(F.broadcast(cli), "cod", "left").join(s, ["cod", "golpe", "mes"], "left")
    vale = c("clientes").isNotNull()
    return g.select("cod", "uf", "golpe", "mes", F.coalesce("clientes", F.lit(0)).alias("clientes"), *[F.when(vale, F.coalesce(x, F.lit(0))).otherwise(F.lit(0)).cast("double" if x == "perda" else "int").alias(x) for x in ("tentativas", "sucessos", "perda")])


def confere_meses(boas, ano):
    """Mês sem nenhuma ocorrência quase sempre é arquivo faltando, e a projeção leria isso como queda."""
    tem = {r[0] for r in boas.select("mes").distinct().collect()}
    return [date(ano + m // 12, m % 12 + 1, 1).strftime("%m/%Y") for m in range(MESES) if m not in tem]
