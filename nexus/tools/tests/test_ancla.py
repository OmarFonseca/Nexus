#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_ancla.py — el ancla es el commit con git y el hash del arbol sin git; el mismo arbol da el
mismo hash, un byte distinto da otro, y `cambios` nombra el archivo.

DESIGN_entrega-equipo.md §3b (2026-09-06): git es opcional para el equipo.

USO
  python nexus/tools/tests/test_ancla.py
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import ancla  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_ancla_")
        os.makedirs(os.path.join(self.repo, "src"))
        os.makedirs(os.path.join(self.repo, "node_modules", "x"))
        io.open(os.path.join(self.repo, "src", "a.py"), "w").write("print(1)\n")
        io.open(os.path.join(self.repo, "src", "b.py"), "w").write("print(2)\n")
        io.open(os.path.join(self.repo, "node_modules", "x", "i.js"), "w").write("ruido")
        io.open(os.path.join(self.repo, ".env"), "w").write("SECRETO=1")

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)


class TestSinGit(Base):
    def test_A1_sin_git_es_arbol_y_es_determinista(self):
        a = ancla.ancla(self.repo)
        self.assertEqual(a["tipo"], "arbol")
        self.assertEqual(a["archivos"], 2, "node_modules y .env no entran")
        self.assertEqual(a["hash"], ancla.ancla(self.repo)["hash"])
        self.assertEqual(len(a["hash"]), 64)

    def test_A2_un_byte_cambia_el_ancla(self):
        antes = ancla.ancla(self.repo)["hash"]
        io.open(os.path.join(self.repo, "src", "a.py"), "w").write("print(1) \n")
        self.assertNotEqual(antes, ancla.ancla(self.repo)["hash"])

    def test_A3_cambios_contra_el_inventario(self):
        hs = ancla.hashes_actuales(self.repo)
        os.makedirs(os.path.join(self.repo, ".nexus"))
        io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"), "w", encoding="utf-8").write(
            "schema_version: 1\nartifact_type: inventory\nfiles:\n" +
            "".join("- path: %s\n  content_hash: %s\n" % (p, h) for p, h in hs.items()))
        self.assertEqual(ancla.cambios(self.repo)["total"], 0)
        io.open(os.path.join(self.repo, "src", "a.py"), "w").write("print(3)\n")
        io.open(os.path.join(self.repo, "src", "c.py"), "w").write("nuevo\n")
        os.remove(os.path.join(self.repo, "src", "b.py"))
        c = ancla.cambios(self.repo)
        self.assertEqual((c["cambiados"], c["nuevos"], c["borrados"]), (["src/a.py"], ["src/c.py"], ["src/b.py"]))
        self.assertNotEqual(c["ancla_inventario"], c["ancla_actual"])

    def test_A4_sin_inventario_lo_dice(self):
        c = ancla.cambios(self.repo)
        self.assertFalse(c["ok"]); self.assertIn("inventory.yaml", c["motivo"])


class TestConGit(Base):
    def test_G1_con_git_es_el_commit(self):
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        subprocess.run(["git", "-C", self.repo, "-c", "user.email=t@t", "-c", "user.name=t", "add", "src"], check=True)
        subprocess.run(["git", "-C", self.repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "x"], check=True)
        a = ancla.ancla(self.repo)
        self.assertEqual(a["tipo"], "git")
        self.assertEqual(len(a["hash"]), 40)
        self.assertEqual(ancla.ancla(self.repo, forzar_arbol=True)["tipo"], "arbol", "--arbol lo fuerza aunque haya git")

    def test_G2_git_sin_commits_es_arbol(self):
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.assertEqual(ancla.ancla(self.repo)["tipo"], "arbol")

    def test_G3_gitignore_y_exclusiones_del_inventario_salen_del_scope(self):
        """1.1b de INVENTORY: lo que git ignora no entra; y tampoco lo que el inventario declaro
        excluir. Medido en asistente-voz: sin esto el delta traia 60 'nuevos' que eran logs y tars."""
        io.open(os.path.join(self.repo, ".gitignore"), "w").write("*.log\n")
        io.open(os.path.join(self.repo, "server.log"), "w").write("ruido")
        io.open(os.path.join(self.repo, "datos.csv"), "w").write("a,b")
        os.makedirs(os.path.join(self.repo, ".nexus"))
        io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"), "w").write(
            "exclusions_applied:\n- '*.csv'\nfiles: []\n")
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        en_scope = ancla.archivos_en_scope(self.repo)
        self.assertIn("src/a.py", en_scope)
        self.assertIn(".gitignore", en_scope)
        self.assertNotIn("server.log", en_scope, "lo ignora git")
        self.assertNotIn("datos.csv", en_scope, "lo excluye el inventario")


if __name__ == "__main__":
    unittest.main(verbosity=1)
