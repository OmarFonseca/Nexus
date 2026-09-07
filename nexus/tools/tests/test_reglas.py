#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_reglas.py — reglas.py aplica las reglas de un perfil con `re` sobre el archivo entero: un
patron que cruza renglon acierta (Task( con el kwarg en la linea siguiente, la cadena
spark.read...load), la cita es archivo:linea o archivo:celda N:linea, `applies_to` acota, y las
exclusiones de INVENTORY se respetan.

Nace del halt de EXTRACT en crewAI-examples (2026-09-06): el ejecutor aplico el patron con grep
linea por linea y no vio `return Task(\\n description=`.

USO
  python nexus/tools/tests/test_reglas.py
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import reglas  # noqa: E402

TASKS_PY = '''from crewai import Task
from crewai.project import task

class EmailFilterTasks:
    @task
    def filter_emails_task(self, agent, emails):
        return Task(
            description="Analyze a batch of emails",
            agent=agent,
        )

    def action_required(self):
        tasks = [Task(
            description="Draft responses",
        )]
        return tasks
'''

JOB_PY = '''from pyspark.sql import SparkSession

if __name__ == "__main__":
    spark = SparkSession\\
        .builder\\
        .appName("job")\\
        .getOrCreate()
    df = spark.read \\
        .format("parquet") \\
        .load("s3://bronze/ventas")
    df.write.mode("overwrite").saveAsTable("silver.ventas")
'''

NB = {"cells": [
    {"cell_type": "markdown", "source": "# Carga"},
    {"cell_type": "code", "source": "import pandas as pd\nfrom pyspark.sql import SparkSession\n"},
    {"cell_type": "code", "source": "df = spark.read.format(\"delta\").load(\"/mnt/bronze/clientes\")\n\ndf.write.saveAsTable(\"gold.clientes\")\n"},
], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


class TestReglas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="nexus_reglas_")
        os.makedirs(os.path.join(cls.dir, "src", "crew"))
        os.makedirs(os.path.join(cls.dir, "jobs"))
        os.makedirs(os.path.join(cls.dir, "node_modules", "x"))
        os.makedirs(os.path.join(cls.dir, ".nexus"))
        io.open(os.path.join(cls.dir, "src", "crew", "tasks.py"), "w", encoding="utf-8", newline="\n").write(TASKS_PY)
        io.open(os.path.join(cls.dir, "jobs", "carga.py"), "w", encoding="utf-8", newline="\n").write(JOB_PY)
        io.open(os.path.join(cls.dir, "jobs", "carga.ipynb"), "w", encoding="utf-8").write(json.dumps(NB))
        io.open(os.path.join(cls.dir, "node_modules", "x", "ruido.py"), "w", encoding="utf-8").write(TASKS_PY)
        io.open(os.path.join(cls.dir, ".nexus", "ruido.py"), "w", encoding="utf-8").write(JOB_PY)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def _hits(self, perfil, seccion="all"):
        return reglas.aplicar(perfil, self.dir, seccion)["hits"]

    def test_R1_el_patron_cruza_renglon(self):
        h = [x for x in self._hits("python-crewai", "handler") if x["file"] == "src/crew/tasks.py"]
        lineas = sorted(x["line"] for x in h)
        self.assertEqual(lineas, [5, 7, 13], "@task en 5, `return Task(` en 7 y `[Task(` en 13: los dos Task( llevan description= en la linea siguiente")

    def test_R2_cadena_pyspark_y_cita_por_linea(self):
        h = {(x["rule_id"], x["line"]): x for x in self._hits("python-pyspark") if x["file"] == "jobs/carga.py"}
        self.assertEqual(h[("RULE-LIN-PYSPARK-READS-PATH", 8)]["source"], "s3://bronze/ventas", "la cita es donde arranca la cadena (.read, linea 8), no donde esta el load")
        self.assertEqual(h[("RULE-LIN-PYSPARK-WRITES-TABLE", 11)]["target"], "silver.ventas")
        self.assertEqual(h[("RULE-ST-PYSPARK-SAVE-AS-TABLE", 11)]["state_kind"], "table")
        self.assertIn(("MAP-CLI-PYSPARK-JOB", 4), h)

    def test_R3_notebook_por_celdas_con_cita_celda_linea(self):
        h = [x for x in self._hits("python-pyspark", "lineage") if x["file"] == "jobs/carga.ipynb"]
        self.assertEqual([(x["rule_id"], x["celda"], x["line"]) for x in h],
                         [("RULE-LIN-PYSPARK-READS-PATH", 2, 1), ("RULE-LIN-PYSPARK-WRITES-TABLE", 2, 3)])
        self.assertEqual(h[0]["source"], "/mnt/bronze/clientes")
        self.assertEqual([x for x in self._hits("python-pyspark", "state") if x["file"].endswith(".ipynb")], [],
                         "las reglas que CREAN unidades no viajan por scan_extensions: exigen applies_to")
        # las FIRMAS si viajan: un perfil que declara .ipynb dice que su codigo tambien vive ahi.
        # Sin esto, python-pyspark daba 0 firmas en delta-examples, donde 22 notebooks lo importan,
        # y un repo de notebooks no confirmaba ningun perfil de libreria (medido 2026-09-07).
        firmas = [x for x in self._hits("python-pyspark", "signature") if x["file"].endswith(".ipynb")]
        self.assertEqual([(x["file"], x["celda"]) for x in firmas], [("jobs/carga.ipynb", 1)],
                         "celda 1: celdas.py numera solo las de codigo, la markdown no cuenta")
        nb = [x for x in self._hits("notebooks", "state") if x["file"].endswith(".ipynb")]
        self.assertEqual([(x["rule_id"], x["name"]) for x in nb], [("RULE-ST-NOTEBOOK-SAVE-AS-TABLE", "gold.clientes")], "applies_to **/*.ipynb del perfil notebooks")

    def test_R4_exclusiones_y_cli(self):
        archivos = {x["file"] for x in self._hits("python-crewai")}
        self.assertNotIn("node_modules/x/ruido.py", archivos)
        self.assertNotIn(".nexus/ruido.py", archivos)
        p = subprocess.run([sys.executable, os.path.join(TOOLS, "reglas.py"), "python-crewai", self.dir, "--seccion", "handler", "--json"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0)
        d = json.loads(p.stdout)
        self.assertEqual(d["profile_id"], "python-crewai"); self.assertEqual(len(d["hits"]), 3); self.assertEqual(d["errores"], [])
        p = subprocess.run([sys.executable, os.path.join(TOOLS, "reglas.py"), "no-existe", self.dir], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
