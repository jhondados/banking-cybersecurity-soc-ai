"""Cria a sessão do Spark. No Glue ou no EMR, a sessão já vem pronta, e só as opções de SQL importam."""
import os
import sys

from pyspark.sql import SparkSession


def abre(tarefas=4, memoria="2g"):
    if not os.environ.get("JAVA_HOME"):
        try:  # opcional: pip install jdk4py==17.0.9.2 evita instalar o Java
            import jdk4py
            os.environ["JAVA_HOME"] = str(jdk4py.JAVA_HOME)
        except ImportError:
            pass
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    s = (SparkSession.builder.master(f"local[{tarefas}]").appName("soc-bancario")
         .config("spark.driver.memory", memoria)
         .config("spark.driver.host", "127.0.0.1")
         .config("spark.driver.bindAddress", "127.0.0.1")
         .config("spark.ui.enabled", "false")
         .config("spark.ui.showConsoleProgress", "false")
         .config("spark.sql.shuffle.partitions", "8")
         # o dia é sempre o do Brasil, em qualquer máquina
         .config("spark.sql.session.timeZone", "America/Sao_Paulo")
         # regravar um dia troca só aquele dia
         .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
         .getOrCreate())
    s.sparkContext.setLogLevel("ERROR")
    return s
