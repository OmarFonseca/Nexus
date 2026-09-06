#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_solicitud.py — la solicitud de perfil se anexa sin reescribir, no se repite, se lista y se cierra.

DESIGN_entrega-equipo.md §1.2 (2026-09-06).

USO
  python nexus/tools/tests/test_solicitud.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import solicitud as so  # noqa: E402


class TestSolicitud(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_sol_")
        self.viejo = so.ARCHIVO
        so.ARCHIVO = os.path.join(self.dir, "solicitudes", "perfiles.yaml")

    def tearDown(self):
        so.ARCHIVO = self.viejo
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_S1_anexa_y_no_repite(self):
        r = so.perfil_faltante("dwh_x", "C:/repos/dwh_x", "pyspark", ["spark", "notebooks"], 42, ["jobs/a.py"], "ana")
        self.assertTrue(r["ok"]); self.assertFalse(r["repetida"]); self.assertTrue(r["id"].startswith("SOL-"))
        r2 = so.perfil_faltante("dwh_x", "C:/repos/dwh_x", "pyspark")
        self.assertTrue(r2["repetida"]); self.assertEqual(r2["id"], r["id"])
        r3 = so.perfil_faltante("api_y", "C:/repos/api_y", "pyspark", quien="beto")
        self.assertFalse(r3["repetida"])
        texto = io.open(so.ARCHIVO, encoding="utf-8").read()
        self.assertEqual(texto.count("tipo: perfil_faltante"), 2)
        self.assertIn("familias: [spark, notebooks]", texto)
        self.assertIn("n_archivos: 42", texto)

    def test_S2_pendientes_y_resumen_por_stack(self):
        so.perfil_faltante("a", "C:/a", "pyspark"); so.perfil_faltante("b", "C:/b", "pyspark"); so.perfil_faltante("c", "C:/c", "mongo")
        self.assertEqual(len(so.pendientes()), 3)
        r = so.resumen()
        self.assertIn("2 perfiles", r); self.assertIn("pyspark (2 repos)", r); self.assertIn("mongo (1 repo)", r)

    def test_S3_cerrar_conserva_el_texto_y_deja_de_contar(self):
        r = so.perfil_faltante("a", "C:/a", "pyspark")
        antes = io.open(so.ARCHIVO, encoding="utf-8").read()
        c = so.cerrar(r["id"], "perfil python-pyspark instalado")
        self.assertTrue(c["ok"])
        despues = io.open(so.ARCHIVO, encoding="utf-8").read()
        self.assertIn("estado: cerrada", despues); self.assertIn("perfil python-pyspark instalado", despues)
        self.assertEqual(antes.splitlines()[:6], despues.splitlines()[:6], "la cabecera y el resto no se tocan")
        self.assertEqual(so.pendientes(), [])
        self.assertIsNone(so.resumen())
        self.assertFalse(so.cerrar(r["id"], "otra vez")["ok"])

    def test_S4_fecha_viaja_en_json(self):
        import json
        so.perfil_faltante("a", "C:/a", "pyspark")
        p = so.pendientes()[0]
        self.assertIsInstance(p["fecha"], str); self.assertRegex(p["fecha"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        json.dumps(so.pendientes())

    def test_S5_sin_archivo(self):
        self.assertEqual(so.pendientes(), []); self.assertIsNone(so.resumen())


if __name__ == "__main__":
    unittest.main(verbosity=1)
