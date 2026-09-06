#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_celdas.py — celdas.py devuelve solo las celdas de codigo de un .ipynb, parte un .py de
Databricks por sus separadores, deja cualquier otro archivo entero, y avisa con exit 2 si el
JSON esta roto. Y lo que importa: las reglas de sql.yaml y python-pyspark.yaml, que fallan sobre
el JSON crudo, aciertan sobre el texto de celdas.

USO
  python nexus/tools/tests/test_celdas.py
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import celdas as ce  # noqa: E402

PERFILES = os.path.join(os.path.dirname(TOOLS), "stack_profiles")

NB = {
    "cells": [
        {"cell_type": "markdown", "source": ["# Carga de clientes\n", "Explica el flujo."]},
        {"cell_type": "code", "source": ["df = spark.read.format(\"delta\").load(\"/mnt/bronze/clientes\")\n", "df.write.mode(\"overwrite\").saveAsTable(\"silver.clientes\")"]},
        {"cell_type": "code", "source": "%%sql\nMERGE INTO gold.clientes_dim t USING silver.clientes s ON t.id = s.id\nWHEN MATCHED THEN UPDATE SET *"},
        {"cell_type": "raw", "source": ["texto crudo"]},
        {"cell_type": "code", "source": ["def limpiar(df):\n", "    return df.dropna()\n"]},
    ],
    "metadata": {}, "nbformat": 4, "nbformat_minor": 5,
}

DBX_PY = """# Databricks notebook source
dbutils.widgets.text("env", "dev")
env = dbutils.widgets.get("env")

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS silver.ventas AS SELECT * FROM bronze.ventas

# COMMAND ----------

spark.table("silver.ventas").write.saveAsTable("gold.ventas")
"""


class TestCeldas(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_celdas_")
        self.nb = os.path.join(self.dir, "carga.ipynb")
        io.open(self.nb, "w", encoding="utf-8").write(json.dumps(NB))
        self.dbx = os.path.join(self.dir, "carga_dbx.py")
        io.open(self.dbx, "w", encoding="utf-8", newline="\n").write(DBX_PY)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_C1_solo_celdas_de_codigo_en_orden(self):
        cs = ce.celdas(self.nb)
        self.assertEqual([n for n, _ in cs], [1, 2, 3])
        self.assertTrue(cs[0][1].startswith("df = spark.read"))
        self.assertTrue(cs[1][1].startswith("%%sql"))
        self.assertIn("def limpiar", cs[2][1])
        t = ce.texto(self.nb)
        self.assertEqual(t.count("# === celda "), 3)
        self.assertNotIn("Carga de clientes", t); self.assertNotIn("texto crudo", t)

    def test_C2_databricks_py_por_separadores(self):
        cs = ce.celdas(self.dbx)
        self.assertEqual(len(cs), 3)
        self.assertIn("widgets", cs[0][1]); self.assertIn("MAGIC %sql", cs[1][1]); self.assertIn("saveAsTable", cs[2][1])
        self.assertNotIn("Databricks notebook source", cs[0][1])

    def test_C3_otro_archivo_entero_y_json_roto(self):
        otro = os.path.join(self.dir, "x.py")
        io.open(otro, "w", encoding="utf-8").write("print(1)\n")
        self.assertEqual(ce.celdas(otro), [(1, "print(1)\n")])
        roto = os.path.join(self.dir, "roto.ipynb")
        io.open(roto, "w", encoding="utf-8").write("{cells: [")
        with self.assertRaises(ValueError):
            ce.celdas(roto)
        p = subprocess.run([sys.executable, os.path.join(TOOLS, "celdas.py"), roto], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        p = subprocess.run([sys.executable, os.path.join(TOOLS, "celdas.py"), self.nb, "--json"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0); self.assertEqual(len(json.loads(p.stdout)), 3)

    def test_C4_las_reglas_de_los_perfiles_aciertan_sobre_celdas_y_no_sobre_json(self):
        sql = yaml.safe_load(io.open(os.path.join(PERFILES, "sql.yaml"), encoding="utf-8"))
        merge = next(r for r in sql["data_rules"]["lineage_rules"] if r["rule_id"] == "RULE-LIN-SQL-MERGE")["pattern"]
        pys = yaml.safe_load(io.open(os.path.join(PERFILES, "python-pyspark.yaml"), encoding="utf-8"))
        lin = {r["rule_id"]: r["pattern"] for r in pys["data_rules"]["lineage_rules"]}
        crudo = io.open(self.nb, encoding="utf-8").read()
        celdas_txt = ce.texto(self.nb)
        self.assertEqual([m.group("target") for m in re.finditer(lin["RULE-LIN-PYSPARK-WRITES-TABLE"], crudo)], [], "sobre el JSON las comillas van escapadas")
        self.assertEqual([m.group("target") for m in re.finditer(lin["RULE-LIN-PYSPARK-WRITES-TABLE"], celdas_txt)], ["silver.clientes"])
        self.assertEqual([m.group("source") for m in re.finditer(lin["RULE-LIN-PYSPARK-READS-PATH"], celdas_txt)], ["/mnt/bronze/clientes"])
        self.assertEqual([m.group("target") for m in re.finditer(merge, celdas_txt, re.I)], ["gold.clientes_dim"])
        self.assertIn(".ipynb", sql["data_rules"]["scan_extensions"])
        self.assertIn(".ipynb", pys["data_rules"]["scan_extensions"])
        dbx = ce.texto(self.dbx)
        self.assertEqual([m.group("target") for m in re.finditer(lin["RULE-LIN-PYSPARK-WRITES-TABLE"], dbx)], ["gold.ventas"])
        self.assertEqual([m.group("source") for m in re.finditer(lin["RULE-LIN-PYSPARK-READS-TABLE"], dbx)], ["silver.ventas"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
