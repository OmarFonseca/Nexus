#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_pyspark.py — el perfil python-pyspark ve jobs, lecturas y escrituras con ruta o
tabla, vistas temporales, UDFs y streams sobre fragmentos reales de apache/spark; y calla ante
pandas puro.

Conteos de referencia medidos el 2026-09-06 con medir_perfil.py sobre apache/spark
examples/src/main/python (150 .py): 146 con firma, 46 lecturas a ruta en 29 archivos, 3 JDBC,
2 saveAsTable, 11 escrituras a ruta, 9 vistas temporales, 6 streams. Si el banco esta clonado en
Nexus_bancos/pyspark, P7 lo vuelve a medir. La primera version de la cadena multi-renglon daba
45 y 8: cruzaba sentencias y perdia 3 escrituras encadenadas (P2/P3 lo atrapan).

USO
  python nexus/tools/tests/test_perfil_pyspark.py
"""
import io
import os
import re
import sys
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFIL = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles", "python-pyspark.yaml")
BANCO = "C:/Proyectos_MOFV/Nexus_bancos/pyspark"

DATASOURCE_PY = '''
import sys
from pyspark.sql import SparkSession

def basic_datasource_example(spark: SparkSession) -> None:
    df = spark.read.load("examples/src/main/resources/users.parquet")
    (df.write.partitionBy("favorite_color").format("parquet")
        .save("namesPartByColor.parquet"))
    people_df = spark.read.load(
        "examples/src/main/resources/people.csv",
        format="csv", sep=";", inferSchema=True, header=True)
    people_df.write.bucketBy(42, "name").sortBy("age").saveAsTable("people_bucketed")
    parquetFile = spark.read.parquet("people.parquet")
    parquetFile.createOrReplaceTempView("parquetFile")
    teenagers = spark.sql("SELECT name FROM parquetFile WHERE age >= 13 AND age <= 19")
    teenagers.write.parquet("data/test_table/key=1")
    jdbcDF = spark.read \\
        .format("jdbc") \\
        .option("url", "jdbc:postgresql:dbserver") \\
        .option("dbtable", "schema.tablename") \\
        .load()
    jdbcDF.write \\
        .jdbc("jdbc:postgresql:dbserver", "schema.tablename",
              properties={"user": "username"})
    other = spark.read.json(path)
    src = spark.table("values_table")

if __name__ == "__main__":
    spark = SparkSession\\
        .builder\\
        .appName("Python Spark SQL data source example")\\
        .getOrCreate()
    basic_datasource_example(spark)
'''

STREAMING_PY = '''
import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import pandas_udf

@pandas_udf("long")
def plus_one(s):
    return s + 1

def upsert(batch_df, batch_id):
    batch_df.write.mode("append").saveAsTable("events_clean")

if __name__ == "__main__":
    spark = SparkSession.builder.appName("StructuredNetworkWordCount").getOrCreate()
    lines = spark\\
        .readStream\\
        .format('socket')\\
        .option('host', sys.argv[1])\\
        .load()
    query = lines.writeStream.foreachBatch(upsert).start()
    query.awaitTermination()
'''

DELTA_PY = '''
from delta.tables import DeltaTable
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
DeltaTable.forName(spark, "silver.customers") \\
    .alias("t") \\
    .merge(updates.alias("s"), "t.id = s.id") \\
    .whenMatchedUpdateAll().execute()
history = DeltaTable.forPath(spark, "/mnt/bronze/events").history()
spark.read.format("delta").load(f"/mnt/silver/{table_name}")
'''

PANDAS_PY = '''
import pandas as pd
from sqlalchemy import create_engine

def load(path):
    df = pd.read_csv(path)
    df.to_parquet("out/people.parquet")
    return df.groupby("age").size()

if __name__ == "__main__":
    load("people.csv")
'''


def _hits(patron, texto):
    return len(re.findall(patron, texto, re.M))


class TestPerfilPyspark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.st = {r["rule_id"]: r for r in cls.p["inventory_rules"]["state_rules"]}
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.cli = {r["rule_id"]: r for r in cls.p["map_hints"]["cli_patterns"]}
        cls.wrk = {r["rule_id"]: r for r in cls.p["map_hints"]["worker_patterns"]}

    def _src(self, rid, texto, grupo="source"):
        return [m.group(grupo) for m in re.finditer(self.lin[rid]["pattern"], texto, re.M)]

    def test_P1_firma_pyspark_delta_y_no_pandas(self):
        self.assertTrue(any(_hits(f, DATASOURCE_PY) for f in self.firmas))
        self.assertTrue(any(_hits(f, DELTA_PY) for f in self.firmas), "from delta.tables es firma")
        self.assertFalse(any(_hits(f, PANDAS_PY) for f in self.firmas), "pandas + sqlalchemy no es Spark")
        self.assertIn("pyspark", self.p["detection"]["manifest_dependency_names"])

    def test_P2_lecturas_ruta_tabla_y_jdbc(self):
        rutas = self._src("RULE-LIN-PYSPARK-READS-PATH", DATASOURCE_PY)
        self.assertEqual(rutas, ["examples/src/main/resources/users.parquet", "examples/src/main/resources/people.csv", "people.parquet"],
                         "la cadena multi-renglon con \\ y el load(path) por variable no cuentan")
        self.assertEqual(self.lin["RULE-LIN-PYSPARK-READS-PATH"]["target_section"], "storage_locations")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-TABLE", DATASOURCE_PY), ["values_table"])
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-TABLE", 'con.table("something").head(2)'), [],
                         "ibis y duckdb tambien tienen .table(: exige la sesion de Spark o su .read (31 falsos en delta-examples)")
        self.assertEqual([m.group("source2") for m in re.finditer(self.lin["RULE-LIN-PYSPARK-READS-TABLE"]["pattern"], 'df = otro.read.table("ventas")')],
                         ["ventas"], "cualquier receptor con .read.table SI es Spark")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-JDBC", DATASOURCE_PY), ["schema.tablename"], "option dbtable dentro de la cadena read")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-PATH", PANDAS_PY), [])

    def test_P3_escrituras_ruta_tabla_y_jdbc(self):
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-PATH", DATASOURCE_PY, "target"), ["namesPartByColor.parquet", "data/test_table/key=1"])
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-TABLE", DATASOURCE_PY, "target"), ["people_bucketed"])
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-JDBC", DATASOURCE_PY, "target"), ["schema.tablename"], "jdbc(url, tabla) en la cadena write")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-TABLE", STREAMING_PY, "target"), ["events_clean"], "saveAsTable dentro de foreachBatch")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-PATH", PANDAS_PY, "target"), [], "df.to_parquet no es la API de Spark")

    def test_P4_tablas_y_vistas_como_estado(self):
        r = self.st["RULE-ST-PYSPARK-SAVE-AS-TABLE"]
        self.assertEqual([m.group("name") for m in re.finditer(r["pattern"], DATASOURCE_PY)], ["people_bucketed"])
        self.assertEqual(r["state_kind"], "table")
        r = self.st["RULE-ST-PYSPARK-TEMP-VIEW"]
        self.assertEqual([m.group("name") for m in re.finditer(r["pattern"], DATASOURCE_PY)], ["parquetFile"])
        self.assertEqual((r["state_kind"], r["classification_confidence"]), ("view", "medium"))

    def test_P5_delta_merge_es_escritura_y_forpath_lectura(self):
        self.assertEqual(self._src("RULE-LIN-PYSPARK-WRITES-DELTA-MERGE", DELTA_PY, "target"), ["silver.customers"])
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-DELTA", DELTA_PY), ["silver.customers"])
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-DELTA-PATH", DELTA_PY), ["/mnt/bronze/events"])
        tpl = self.p["data_rules"]["template_rules"][0]["placeholder_pattern"]
        self.assertEqual([m.group("var") for m in re.finditer(tpl, DELTA_PY)], ["table_name"], "la ruta con f-string es plantilla")
        self.assertEqual(self._src("RULE-LIN-PYSPARK-READS-PATH", DELTA_PY), [], "una f-string no es ruta literal")

    def test_P6_job_stream_y_handlers(self):
        self.assertEqual(_hits(self.cli["MAP-CLI-PYSPARK-JOB"]["pattern"], DATASOURCE_PY), 1, "SparkSession\\\\n.builder con continuacion")
        self.assertEqual(_hits(self.cli["MAP-CLI-PYSPARK-JOB"]["pattern"], STREAMING_PY), 1)
        self.assertEqual(_hits(self.cli["MAP-CLI-PYSPARK-JOB"]["pattern"], PANDAS_PY), 0)
        self.assertEqual(_hits(self.wrk["MAP-WRK-PYSPARK-STREAM"]["pattern"], STREAMING_PY), 1)
        self.assertEqual(_hits(self.wrk["MAP-WRK-PYSPARK-STREAM"]["pattern"], DATASOURCE_PY), 0)
        handlers = sum(_hits(h, STREAMING_PY) for h in self.hints)
        self.assertGreaterEqual(handlers, 3, "@pandas_udf, foreachBatch(upsert) y def upsert(batch_df, batch_id)")
        self.assertEqual(sum(_hits(h, PANDAS_PY) for h in self.hints), 0)
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertGreaterEqual(sum(_hits(s, DATASOURCE_PY) for s in senales), 1, "read.json(path) por variable es dispatch")

    @unittest.skipUnless(os.path.isdir(BANCO), "banco pyspark no clonado")
    def test_P7_conteos_de_referencia_sobre_el_banco(self):
        textos = []
        for root, dirs, files in os.walk(BANCO):
            dirs[:] = [d for d in dirs if d not in (".nexus", ".git")]
            textos += [io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files if f.endswith(".py")]
        n = lambda pat: sum(len(re.findall(pat, t, re.M)) for t in textos)
        self.assertEqual(sum(1 for t in textos if any(re.search(f, t, re.M) for f in self.firmas)), 146)
        self.assertEqual(n(self.lin["RULE-LIN-PYSPARK-READS-PATH"]["pattern"]), 46)
        self.assertEqual(n(self.lin["RULE-LIN-PYSPARK-READS-JDBC"]["pattern"]), 3)
        self.assertEqual(n(self.lin["RULE-LIN-PYSPARK-WRITES-TABLE"]["pattern"]), 2)
        self.assertEqual(n(self.lin["RULE-LIN-PYSPARK-WRITES-PATH"]["pattern"]), 11, "las 11 de datasource.py, contadas a mano")
        self.assertEqual(n(self.st["RULE-ST-PYSPARK-TEMP-VIEW"]["pattern"]), 9)
        self.assertEqual(sum(1 for t in textos if re.search(self.cli["MAP-CLI-PYSPARK-JOB"]["pattern"], t)), 146)
        self.assertEqual(n(self.wrk["MAP-WRK-PYSPARK-STREAM"]["pattern"]), 6)


if __name__ == "__main__":
    unittest.main(verbosity=1)
