#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_gate_state_rules.py — el eslabon perfil -> inventory -> map esta cerrado por los dos
lados (fila B70): INVENTORY declara el gate `state_rules_applied_if_declared`, MAP declara su
gemelo `data_units_from_rules_only`, y `reglas.py --seccion state` —la herramienta con la que el
gate compara— da el conteo correcto sobre un repo de prueba.

POR QUE: el 2026-09-07, en una corrida real sobre mlflow examples con `python-ml` activo, el
inventario salio con 0 `defines_data_units` teniendo 10 detectables, con todos los checks en
verde y sin una linea en la bitacora. MAP 4b.1 TOMA las unidades del inventario, asi que un
inventario asi deja al mapa sin datos y en silencio.

LO QUE NO VERIFICA (CORE §2.6): que un ejecutor CUMPLA el gate en una corrida. Eso solo lo dice
una corrida real; aqui se comprueba que el gate existe, que apunta a la herramienta correcta y
que la herramienta no miente.

USO
  python nexus/tools/tests/test_gate_state_rules.py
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
RAIZ = os.path.dirname(os.path.dirname(TOOLS))
INVENTORY = os.path.join(RAIZ, "skills", "nexus-inventory", "SKILL.md")
MAP = os.path.join(RAIZ, "skills", "nexus-map", "SKILL.md")

TRAIN_PY = '''import mlflow.sklearn
import joblib

mlflow.sklearn.log_model(modelo, "model", registered_model_name="ModeloVentas")
joblib.dump(modelo, "artefactos/ventas.pkl")
'''


class TestGateStateRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = io.open(INVENTORY, encoding="utf-8").read()
        cls.map = io.open(MAP, encoding="utf-8").read()

    def test_G1_inventory_declara_el_gate(self):
        self.assertIn("state_rules_applied_if_declared", self.inv, "sin el gate, un inventario vacio pasa en verde")
        bloque = self.inv.split("state_rules_applied_if_declared", 1)[1][:1400]
        self.assertIn("severity_if_fail: critical", bloque, "dejar al mapa sin datos no es un aviso")
        self.assertIn("reglas.py", bloque, "el gate tiene que nombrar CON QUE se compara")
        self.assertIn("--seccion state", bloque)
        self.assertIn("defines_data_units", bloque)

    def test_G2_map_declara_su_gemelo_y_toma_las_unidades_de_aqui(self):
        self.assertIn("data_units_from_rules_only", self.map)
        self.assertIn("defines_data_units", self.map, "MAP 4b.1 las TOMA del inventario, no las recalcula")

    def test_G3_el_paso_22_dice_que_no_es_opcional(self):
        bloque = self.inv.split("**2.2 —", 1)[1].split("**2.3 —", 1)[0]
        self.assertIn("defines_data_units", bloque)
        self.assertIn("reglas.py", bloque, "el paso tiene que decir con que herramienta se aplica y se cuenta")

    def test_G4_la_herramienta_del_gate_cuenta_bien(self):
        d = tempfile.mkdtemp(prefix="nexus_gate_")
        try:
            io.open(os.path.join(d, "train.py"), "w", encoding="utf-8", newline="\n").write(TRAIN_PY)
            p = subprocess.run([sys.executable, os.path.join(TOOLS, "reglas.py"), "python-ml", d, "--seccion", "state", "--json"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stderr)
            hits = json.loads(p.stdout)["hits"]
            self.assertEqual(sorted(h["rule_id"] for h in hits),
                             ["RULE-ST-ML-REGISTERED-MODEL", "RULE-ST-ML-SAVED-FILE"])
            self.assertEqual(sorted(h["name"] for h in hits), ["ModeloVentas", "artefactos/ventas.pkl"])
            self.assertTrue(all(h["state_kind"] == "model" and h["line"] > 0 for h in hits))
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=1)
