#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_scope_guard.py — el guard acota rutas ABSOLUTAS fuera del repo, no solo las relativas.

Medido el 2026-09-06 (DESIGN_correcciones-pipeline-nuevo.md, fase AC): con
`C:/Proyectos_MOFV/Nexus_bancos/**` en scope_in, un Write a esa carpeta fue negado como
"fuera de scope" porque el guard comparaba `../../../Proyectos_MOFV/...` contra el glob absoluto.
La sesion rodeo por Bash, que es lo que el guard no acota.

USO
  python skills/nexus-anclaje/hooks/tests/test_scope_guard.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(os.path.dirname(AQUI), "scope_guard.py")


class TestRutasAbsolutas(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_sg_repo_")
        self.otro = tempfile.mkdtemp(prefix="nexus_sg_otro_")
        self.otro_glob = self.otro.replace("\\", "/") + "/**"
        os.makedirs(os.path.join(self.repo, ".nexus"))
        with open(os.path.join(self.repo, ".nexus", "_task_contract.json"), "w", encoding="utf-8") as f:
            json.dump({"active": True, "task": "prueba", "scope_in": [".nexus/*", "src/*", self.otro_glob],
                       "scope_out": ["src/prohibido.py"], "bash_write_policy": "block_in_scoped"}, f)

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)
        shutil.rmtree(self.otro, ignore_errors=True)

    def guard(self, file_path, tool="Write"):
        entrada = json.dumps({"tool_name": tool, "tool_input": {"file_path": file_path}, "cwd": self.repo})
        p = subprocess.run([sys.executable, GUARD], input=entrada, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        if not p.stdout.strip():
            return "allow"
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_G1_absoluto_listado_en_scope_in_se_permite(self):
        self.assertEqual(self.guard(os.path.join(self.otro, "sub", "archivo.md")), "allow")

    def test_G2_absoluto_no_listado_se_niega(self):
        ajeno = tempfile.mkdtemp(prefix="nexus_sg_ajeno_")
        try:
            self.assertEqual(self.guard(os.path.join(ajeno, "archivo.md")), "deny")
        finally:
            shutil.rmtree(ajeno, ignore_errors=True)

    def test_G3_relativos_siguen_igual(self):
        self.assertEqual(self.guard(os.path.join(self.repo, "src", "ok.py")), "allow")
        self.assertEqual(self.guard(os.path.join(self.repo, "src", "prohibido.py")), "deny")
        self.assertEqual(self.guard(os.path.join(self.repo, "lib", "fuera.py")), "deny")

    def test_G4_mayusculas_de_unidad_no_importan(self):
        ruta = os.path.join(self.otro, "x.md")
        if ruta[1] == ":":
            ruta = ruta[0].swapcase() + ruta[1:]
        self.assertEqual(self.guard(ruta), "allow")


if __name__ == "__main__":
    unittest.main(verbosity=1)
