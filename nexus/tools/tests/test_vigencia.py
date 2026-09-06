#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_vigencia.py — la vigencia distingue commits propios de ajenos, ve cambios sin commitear,
funciona sin git por contenido, y nombra los flujos y tablas que quedan en duda. El hook de
arranque avisa y deja el marcador; al dia, calla y lo borra.

DESIGN_entrega-equipo.md §3 y §3b (2026-09-06).

USO
  python nexus/tools/tests/test_vigencia.py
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
HOOK = os.path.join(RAIZ, "hooks", "vigencia_sessionstart.py")
sys.path.insert(0, TOOLS)
import ancla  # noqa: E402
import vigencia as vg  # noqa: E402

LEDGER = """schema_version: 1
artifact_type: coverage_ledger
units:
- unit_id: FILE:src/orders.py
  kind: file
  source_files: [FILE:src/orders.py]
- unit_id: FLOW:create-order
  kind: flow
  source_files: [FILE:src/orders.py]
- unit_id: HND:users.create
  kind: handler
  source_files: [FILE:src/users.py]
"""
MAPA = """schema_version: 1
artifact_type: operational_map
data_units:
- data_unit_id: DATA:orders
  declared_in: [{file: db/schema.sql, line: 1}]
  written_by: [{file: src/orders.py, line: 10, rule_id: R}]
"""


def git(repo, *args, autor=None):
    env = dict(os.environ, GIT_AUTHOR_NAME=autor or "yo", GIT_AUTHOR_EMAIL=("%s@t" % autor) if autor else "yo@t",
               GIT_COMMITTER_NAME="yo", GIT_COMMITTER_EMAIL="yo@t")
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=env, check=True).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_vig_")
        for d in ("src", "db", ".nexus"):
            os.makedirs(os.path.join(self.repo, d))
        self.escribir("src/orders.py", "def create(): pass\n")
        self.escribir("src/users.py", "def create(): pass\n")
        self.escribir("db/schema.sql", "CREATE TABLE orders (id INT);\n")
        self.escribir(".nexus/coverage_ledger.yaml", LEDGER)
        self.escribir(".nexus/operational_map.yaml", MAPA)

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def escribir(self, rel, texto):
        io.open(os.path.join(self.repo, rel), "w", encoding="utf-8").write(texto)

    def inventario(self, hash_, tipo, vcs):
        """El inventario y el estado anclados a `hash_`, con los content_hash del arbol actual."""
        hs = ancla.hashes_actuales(self.repo)
        self.escribir(".nexus/inventory.yaml", "schema_version: 1\nartifact_type: inventory\nrepo_hash_at_update: %s\nancla_tipo: %s\nfiles:\n%s" % (
            hash_, tipo, "".join("- path: %s\n  content_hash: %s\n" % (p, h) for p, h in hs.items())))
        self.escribir(".nexus/_state.yaml", "schema_version: 1\nartifact_type: state\nrepo_hash_at_update: %s\nancla_tipo: %s\nrepo:\n  vcs: %s\n" % (
            hash_, tipo, vcs))


class TestSinGit(Base):
    def test_S1_al_dia_y_luego_un_archivo_tocado_nombra_flujo_y_tabla(self):
        self.inventario(ancla.ancla(self.repo)["hash"], "arbol", "ninguno")
        v = vg.vigencia(self.repo)
        self.assertTrue(v["ok"]); self.assertTrue(v["al_dia"]); self.assertEqual(v["vcs"], "ninguno")
        self.escribir("src/orders.py", "def create(): return 1\n")
        v = vg.vigencia(self.repo)
        self.assertFalse(v["al_dia"])
        self.assertEqual(v["archivos"], ["src/orders.py"])
        self.assertEqual(v["afectados"]["flujos"], ["FLOW:create-order"])
        self.assertEqual(v["afectados"]["tablas"], ["DATA:orders"])
        self.assertEqual(v["afectados"]["unidades"], [])
        t = vg.texto(v)
        self.assertIn("1 archivo atras", t); self.assertIn("repo sin git", t); self.assertIn("/nexus-sentinel", t)

    def test_S2_sin_ancla_lo_dice(self):
        self.escribir(".nexus/_state.yaml", "schema_version: 1\nartifact_type: state\nrepo_hash_at_update: pending\n")
        v = vg.vigencia(self.repo)
        self.assertFalse(v["ok"]); self.assertIn("ancla", v["motivo"])


class TestConGit(Base):
    """`.nexus/` ignorado en git, asi el ancla es el commit del codigo y el arbol coincide."""

    def setUp(self):
        super().setUp()
        self.escribir(".gitignore", ".nexus/\n")
        git(self.repo, "init", "-q"); git(self.repo, "config", "user.email", "yo@t"); git(self.repo, "config", "user.name", "yo")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-q", "-m", "base")
        self.inventario(git(self.repo, "rev-parse", "HEAD"), "git", "git")

    def test_G1_al_dia(self):
        v = vg.vigencia(self.repo, fetch=False)
        self.assertTrue(v["ok"]); self.assertTrue(v["al_dia"], v)

    def test_G2_commit_propio_y_ajeno_con_sus_archivos(self):
        self.escribir("src/orders.py", "def create(): return 1\n")
        git(self.repo, "commit", "-q", "-am", "mio")
        self.escribir("src/users.py", "def create(): return 2\n")
        git(self.repo, "commit", "-q", "-am", "de otro", autor="companero")
        v = vg.vigencia(self.repo, fetch=False)
        self.assertFalse(v["al_dia"])
        self.assertEqual((v["commits"]["propios"], v["commits"]["otros"]), (1, 1))
        self.assertEqual(v["commits"]["autores_otros"], ["companero"])
        self.assertEqual(v["archivos"], ["src/orders.py", "src/users.py"])
        self.assertEqual(v["afectados"]["flujos"], ["FLOW:create-order"])
        self.assertEqual(v["afectados"]["unidades"], ["HND:users.create"])
        t = vg.texto(v)
        self.assertIn("2 commits atras", t); self.assertIn("1 tuyo", t); self.assertIn("1 de companero", t)

    def test_G3_cambio_sin_commitear_tambien_cuenta(self):
        self.escribir("src/orders.py", "def create(): return 3\n")
        v = vg.vigencia(self.repo, fetch=False)
        self.assertFalse(v["al_dia"]); self.assertEqual(v["archivos"], ["src/orders.py"])
        self.assertIn("sin commitear", vg.texto(v))

    def test_G4_ancla_perdida(self):
        self.inventario("0" * 40, "git", "git")
        v = vg.vigencia(self.repo, fetch=False)
        self.assertTrue(v["commits"].get("ancla_perdida"))
        self.assertIn("ya no existe", vg.texto(v))


class TestHook(Base):
    def correr(self):
        p = subprocess.run([sys.executable, HOOK], input=json.dumps({"cwd": self.repo, "source": "startup"}),
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, NEXUS_CLAUDE_DIR=RAIZ))
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip()

    def test_H1_avisa_y_deja_marcador_y_al_dia_lo_borra(self):
        self.inventario(ancla.ancla(self.repo)["hash"], "arbol", "ninguno")
        self.assertEqual(self.correr(), "", "al dia: calla")
        self.escribir("src/orders.py", "def create(): return 9\n")
        out = self.correr()
        self.assertIn("additionalContext", out)
        self.assertIn("FLOW:create-order", out)
        marca = os.path.join(self.repo, ".nexus", "_vigencia.json")
        self.assertTrue(os.path.isfile(marca))
        self.assertIn("linea", json.load(open(marca, encoding="utf-8")))
        self.inventario(ancla.ancla(self.repo)["hash"], "arbol", "ninguno")
        self.assertEqual(self.correr(), "")
        self.assertFalse(os.path.isfile(marca), "al dia borra el marcador")


if __name__ == "__main__":
    unittest.main(verbosity=1)
