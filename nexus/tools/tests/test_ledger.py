#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_ledger.py — UPDATE del ledger como herramienta: crea, sube, no baja, no repite, valida.

Medido el 2026-09-06 (VER-spring_petclinic-001): siete scripts ad hoc en una corrida para esta
operacion. Estas pruebas fijan el contrato §6 en la herramienta que los reemplaza.

USO
  python nexus/tools/tests/test_ledger.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import ledger  # noqa: E402

LEDGER = """schema_version: 1
artifact_type: coverage_ledger
nexus_core_version: 1.29.0
last_updated: '2026-09-06T00:00:00Z'
repo_hash_at_update: aaaa
units:
- unit_id: FILE:src/a.java
  kind: file
  inventoried: true
  understanding: unknown
  confidence: null
  understood_at_repo_hash: null
  source_files: [FILE:src/a.java]
  lifecycle: active
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_ledger_")
        os.makedirs(os.path.join(self.repo, ".nexus"))
        self.ruta = os.path.join(self.repo, ".nexus", "coverage_ledger.yaml")
        io.open(self.ruta, "w", encoding="utf-8").write(LEDGER)

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def leer(self):
        return ledger.cargar(self.ruta)

    def upd(self, skill, units, **cambios):
        return ledger.update(self.repo, skill, units, cambios, crear=cambios.pop("crear", False) if False else False,
                             kind=None, repo_hash="bbbb")


class TestUpdate(Base):
    def test_L1_crea_flow_y_sube_el_archivo(self):
        r = ledger.update(self.repo, "nexus-extract", ["FLOW:create-owner", "FILE:src/a.java"],
                          {"understanding": "modeled_confident", "confidence": "INFERIDA",
                           "behavior_modeled": True, "source_files": ["FILE:src/a.java"]},
                          crear=True, kind="flow", repo_hash="bbbb")
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["escrito"])
        estados = {u["unit_id"]: u["estado"] for u in r["units"]}
        self.assertEqual(estados, {"FLOW:create-owner": "creada", "FILE:src/a.java": "actualizada"})
        d = self.leer()
        flujo = next(u for u in d["units"] if u["unit_id"] == "FLOW:create-owner")
        self.assertEqual(flujo["kind"], "flow")
        self.assertEqual(flujo["understanding"], "modeled_confident")
        self.assertEqual(flujo["understood_at_repo_hash"], "bbbb")
        self.assertTrue(flujo["behavior_modeled"])
        self.assertEqual(d["repo_hash_at_update"], "bbbb")

    def test_L2_idempotente(self):
        args = (self.repo, "nexus-map", ["FILE:src/a.java"],
                {"understanding": "modeled_partial", "topology_resolved": True, "operational_criticality": "high"})
        ledger.update(*args, repo_hash="bbbb")
        antes = io.open(self.ruta, encoding="utf-8").read()
        r = ledger.update(*args, repo_hash="bbbb")
        self.assertFalse(r["escrito"])
        self.assertEqual(r["units"][0]["estado"], "sin_cambios")
        self.assertEqual(io.open(self.ruta, encoding="utf-8").read(), antes, "la segunda corrida no toca el archivo")

    def test_L3_no_baja_understanding(self):
        ledger.update(self.repo, "nexus-extract", ["FILE:src/a.java"], {"understanding": "modeled_confident"}, repo_hash="b")
        r = ledger.update(self.repo, "nexus-discover", ["FILE:src/a.java"], {"understanding": "modeled_partial"}, repo_hash="b")
        self.assertEqual(r["units"][0]["estado"], "rechazada")
        self.assertEqual(self.leer()["units"][0]["understanding"], "modeled_confident")

    def test_L4_solo_las_tres_skills(self):
        r = ledger.update(self.repo, "nexus-audit", ["FILE:src/a.java"], {"understanding": "modeled_partial"})
        self.assertFalse(r["ok"])
        self.assertIn("contrato", r["error"])

    def test_L5_sin_crear_no_inventa(self):
        r = ledger.update(self.repo, "nexus-extract", ["FLOW:x"], {"understanding": "modeled_confident"}, repo_hash="b")
        self.assertTrue(r["ok"])
        self.assertFalse(r["escrito"])
        self.assertEqual(r["units"][0]["estado"], "no_existe")

    def test_L6_no_reemplaza_si_lo_escrito_no_valida(self):
        """Un ledger sin encabezado: la escritura preserva lo que hay y el validador lo rechaza."""
        io.open(self.ruta, "w", encoding="utf-8").write("units:\n- unit_id: FILE:x\n  kind: file\n")
        r = ledger.update(self.repo, "nexus-map", ["FILE:x"], {"topology_resolved": True}, repo_hash="b")
        self.assertFalse(r["ok"])
        self.assertIn("no valida", r["error"])
        self.assertFalse(os.path.exists(self.ruta + ".tmp"))
        self.assertNotIn("topology_resolved", io.open(self.ruta, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main(verbosity=1)
