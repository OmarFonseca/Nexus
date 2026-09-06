#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_app_instalada.py — el framework exige una app minima y lo dice antes de correr.

DESIGN_entrega-equipo.md §4 (2026-09-06).

USO
  python nexus/tools/tests/test_app_instalada.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import app_instalada as ai  # noqa: E402

STUB = 'import sys, json\nprint(json.dumps({"ok": True, "version": "%s"}))\n'


class TestRequisito(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_app_")
        io.open(os.path.join(self.dir, "requisitos.yaml"), "w", encoding="utf-8").write("app_min: 0.2.0\n")
        self.stub = os.path.join(self.dir, "app.py")
        self.viejo = os.environ.get("NEXUS_APP_EXE")

    def tearDown(self):
        if self.viejo is None:
            os.environ.pop("NEXUS_APP_EXE", None)
        else:
            os.environ["NEXUS_APP_EXE"] = self.viejo
        shutil.rmtree(self.dir, ignore_errors=True)

    def con_app(self, version):
        io.open(self.stub, "w", encoding="utf-8").write(STUB % version)
        os.environ["NEXUS_APP_EXE"] = self.stub

    def test_A1_app_vieja_no_cumple_y_lo_dice(self):
        self.con_app("0.1.0")
        e = ai.estado(self.dir)
        self.assertEqual((e["instalada"], e["minima"], e["cumple"]), ("0.1.0", "0.2.0", False))
        self.assertIn("0.1.0", e["mensaje"]); self.assertIn("0.2.0", e["mensaje"])

    def test_A2_app_igual_o_mayor_cumple(self):
        for v in ("0.2.0", "0.10.0", "1.0.0"):
            self.con_app(v)
            self.assertTrue(ai.estado(self.dir)["cumple"], v)

    def test_A3_version_se_compara_por_numeros(self):
        self.assertTrue(ai._tupla("0.10.0") > ai._tupla("0.9.9"))

    def test_A4_sin_app_ni_indice_no_cumple(self):
        os.environ["NEXUS_APP_EXE"] = os.path.join(self.dir, "no_existe.exe")
        ai.RUTAS_APP[:] = []
        e = ai.estado(self.dir)
        self.assertFalse(e["cumple"]); self.assertIsNone(e["instalada"]); self.assertIn("no encontrada", e["mensaje"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
