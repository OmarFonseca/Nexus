#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_notebooks.py — el perfil notebooks ve def/class como handlers y lo que un notebook
crea (DDL en %sql, saveAsTable) como estado, sobre el texto de celdas; y el linaje lo heredan
sql y python-pyspark por scan_extensions sin duplicar reglas.

Conteos de referencia medidos el 2026-09-06 con medir_perfil.py (lectura por celdas):
delta-examples (87 .ipynb): 22 def en 13, 3 class, 15 CREATE, 45 saveAsTable; pyspark sobre
esas celdas: 96 lecturas a ruta, 102 escrituras a ruta, 45 escrituras a tabla, 49 jobs; sql: 15
tablas, 8 INSERT, 2 MERGE. langgraph examples (35 .ipynb): 81 def, 28 class.

USO
  python nexus/tools/tests/test_perfil_notebooks.py
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import celdas as ce  # noqa: E402

PERFILES = os.path.join(TOOLS.rsplit(os.sep, 1)[0], "stack_profiles")
BANCOS = {"delta": "C:/Proyectos_MOFV/Nexus_bancos/delta", "langgraph": "C:/Proyectos_MOFV/Nexus_bancos/langgraph"}

NB = {"cells": [
    {"cell_type": "markdown", "source": "# ETL de ventas"},
    {"cell_type": "code", "source": "dbutils.widgets.text(\"env\", \"dev\")\nenv = dbutils.widgets.get(\"env\")\n%run ./utils\n"},
    {"cell_type": "code", "source": "%%sql\nCREATE TABLE IF NOT EXISTS silver.ventas AS SELECT * FROM bronze.ventas\n"},
    {"cell_type": "code", "source": "def limpiar(df):\n    return df.dropna()\n\nclass Regla:\n    pass\n"},
    {"cell_type": "code", "source": "df = spark.read.format(\"delta\").load(\"/mnt/bronze/ventas\")\nlimpiar(df).write.mode(\"overwrite\").saveAsTable(\"gold.ventas\")\n"},
], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def _cargar(nombre):
    return yaml.safe_load(io.open(os.path.join(PERFILES, nombre), encoding="utf-8"))


class TestPerfilNotebooks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = _cargar("notebooks.yaml")
        cls.dir = tempfile.mkdtemp(prefix="nexus_nb_")
        cls.nb = os.path.join(cls.dir, "etl_ventas.ipynb")
        io.open(cls.nb, "w", encoding="utf-8").write(json.dumps(NB))
        cls.txt = ce.texto(cls.nb)
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.st = {r["rule_id"]: r for r in cls.p["inventory_rules"]["state_rules"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_N1_base_por_extension_y_familia_retirada(self):
        self.assertEqual(self.p["composition"], "base")
        self.assertEqual(self.p["inventory_rules"]["language_extensions"], {".ipynb": "notebook"})
        self.assertEqual(self.p["detection"]["min_files"], 1)
        indice = io.open(os.path.join(PERFILES, "_index.yaml"), encoding="utf-8").read()
        self.assertIn("profile_id: notebooks", indice)
        self.assertNotIn("family: notebooks", indice, "un perfil nuevo retira su familia de unprofiled_families (B37)")
        self.assertNotIn("family: spark", indice)

    def test_N2_def_y_class_son_handlers_con_nombre(self):
        nombres = [m.group("name") for h in self.hints for m in re.finditer(h, self.txt, re.M)]
        self.assertEqual(nombres, ["limpiar", "Regla"])

    def test_N3_lo_que_crea_es_estado(self):
        r = self.st["RULE-ST-NOTEBOOK-SQL-CREATE"]
        self.assertEqual([m.group("name") for m in re.finditer(r["pattern"], self.txt)], ["silver.ventas"])
        self.assertEqual(r["applies_to"], ["**/*.ipynb"])
        r = self.st["RULE-ST-NOTEBOOK-SAVE-AS-TABLE"]
        self.assertEqual([m.group("name") for m in re.finditer(r["pattern"], self.txt)], ["gold.ventas"])
        for rr in self.st.values():
            self.assertEqual(rr["state_kind"], "table")

    def test_N4_el_linaje_lo_heredan_sql_y_pyspark(self):
        for nombre in ("sql.yaml", "python-pyspark.yaml"):
            self.assertIn(".ipynb", _cargar(nombre)["data_rules"]["scan_extensions"], nombre)
        self.assertNotIn("lineage_rules", self.p.get("data_rules") or {}, "notebooks no duplica el linaje")
        pys = {r["rule_id"]: r["pattern"] for r in _cargar("python-pyspark.yaml")["data_rules"]["lineage_rules"]}
        self.assertEqual([m.group("source") for m in re.finditer(pys["RULE-LIN-PYSPARK-READS-PATH"], self.txt)], ["/mnt/bronze/ventas"])
        self.assertEqual([m.group("target") for m in re.finditer(pys["RULE-LIN-PYSPARK-WRITES-TABLE"], self.txt)], ["gold.ventas"])
        sql = {r["rule_id"]: r["pattern"] for r in _cargar("sql.yaml")["data_rules"]["lineage_rules"]}
        self.assertEqual([m.group("source") for m in re.finditer(sql["RULE-LIN-SQL-FROM"], self.txt, re.I)], ["bronze.ventas"])

    def test_N5_widgets_run_y_pip_son_senales(self):
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertEqual(sum(len(re.findall(s, self.txt, re.M)) for s in senales), 2, "%run y widgets.get")
        sch = self.p["map_hints"]["scheduled_patterns"][0]
        self.assertEqual(len(re.findall(sch["pattern"], self.txt)), 1, "widgets.text = notebook parametrizado")
        tpl = self.p["data_rules"]["template_rules"][0]["placeholder_pattern"]
        self.assertEqual([m.group("var") for m in re.finditer(tpl, self.txt)], ["env"])

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos de notebooks no clonados")
    def test_N6_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".nexus", ".git", "node_modules", ".ipynb_checkpoints")]
                for f in files:
                    if f.endswith(".ipynb"):
                        try:
                            out.append(ce.texto(os.path.join(root, f)))
                        except ValueError:
                            pass
            return out
        n = lambda pat, ts, flags=re.M: sum(len(re.findall(pat, t, flags)) for t in ts)
        d, lg = textos(BANCOS["delta"]), textos(BANCOS["langgraph"])
        self.assertEqual((len(d), len(lg)), (87, 35))
        self.assertEqual((n(self.hints[0], d), n(self.hints[1], d)), (22, 3))
        self.assertEqual((n(self.hints[0], lg), n(self.hints[1], lg)), (81, 28))
        self.assertEqual(n(self.st["RULE-ST-NOTEBOOK-SQL-CREATE"]["pattern"], d), 15, "las reglas se aplican tal cual, sin IGNORECASE (17 con el)")
        self.assertEqual(n(self.st["RULE-ST-NOTEBOOK-SAVE-AS-TABLE"]["pattern"], d), 45)
        pys = {r["rule_id"]: r["pattern"] for r in _cargar("python-pyspark.yaml")["data_rules"]["lineage_rules"]}
        self.assertEqual(n(pys["RULE-LIN-PYSPARK-READS-PATH"], d), 96)
        self.assertEqual(n(pys["RULE-LIN-PYSPARK-WRITES-PATH"], d), 102)
        sql = {r["rule_id"]: r["pattern"] for r in _cargar("sql.yaml")["data_rules"]["lineage_rules"]}
        self.assertEqual(n(sql["RULE-LIN-SQL-MERGE"], d), 2, "tal cual, sin IGNORECASE (3 con el)")


if __name__ == "__main__":
    unittest.main(verbosity=1)
