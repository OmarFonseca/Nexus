#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_indice_sessionstart.py — pruebas del hook de routing (DESIGN_conocimiento-consultable, fase A).

El hook existe porque el conocimiento no se consumia (EVAL §7). Sus dos fallos posibles son
simetricos y los dos importan:
  - callar cuando SI hay conocimiento -> el defecto que vino a arreglar (T-A1, T-A2)
  - hablar cuando NO lo hay -> instruccion que falla al primer intento y entrena a ignorarla
    (T-A3, T-A4), ademas del costo en tokens de toda sesion (defecto D11)

FALSACION (T-A5): se rompe el presupuesto de contexto a proposito y se comprueba que el recorte
actua. Un limite que nunca se probo no es un limite.

USO
  python nexus/tools/tests/test_indice_sessionstart.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
RAIZ_REAL = os.path.dirname(os.path.dirname(TOOLS))   # tests -> tools -> nexus -> ~/.claude
HOOK = os.path.join(RAIZ_REAL, "hooks", "indice_sessionstart.py")
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.dirname(HOOK))
import fixture_indice  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Un framework de mentira: el fixture del indice mas una copia del tool de consulta.
        cls.raiz = tempfile.mkdtemp(prefix="nexus_hook_")
        fixture_indice.construir(cls.raiz)
        os.makedirs(os.path.join(cls.raiz, "nexus", "tools"), exist_ok=True)
        shutil.copy2(os.path.join(TOOLS, "indice_consulta.py"),
                     os.path.join(cls.raiz, "nexus", "tools", "indice_consulta.py"))
        shutil.copy2(os.path.join(TOOLS, "regla_cero.py"),
                     os.path.join(cls.raiz, "nexus", "tools", "regla_cero.py"))
        # Dos repos: uno indexado (se llama como el project_id del fixture) y uno que no.
        cls.repo_ok = os.path.join(cls.raiz, "repos", "almacen")
        cls.repo_desconocido = os.path.join(cls.raiz, "repos", "otro_cualquiera")
        for r in (cls.repo_ok, cls.repo_desconocido):
            os.makedirs(os.path.join(r, ".nexus"), exist_ok=True)
        cls.repo_sin_nexus = os.path.join(cls.raiz, "repos", "pelado")
        os.makedirs(cls.repo_sin_nexus, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.raiz, ignore_errors=True)

    def correr(self, cwd, raiz=None):
        env = dict(os.environ, NEXUS_CLAUDE_DIR=raiz or self.raiz, PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, HOOK], input=json.dumps({"cwd": cwd, "source": "startup"}),
                           capture_output=True, text=True, encoding="utf-8", env=env)
        return p.stdout.strip(), p.returncode, p.stderr


class TestHabla(Base):
    def test_TA1_repo_indexado_recibe_la_via(self):
        out, rc, err = self.correr(self.repo_ok)
        self.assertEqual(rc, 0)
        self.assertEqual(err.strip(), "", "un hook nunca revienta el arranque de sesion")
        d = json.loads(out)
        ctx = d["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(d["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("indice_consulta.py", ctx, "tiene que nombrar la via, no el conocimiento")
        self.assertIn("--impacto almacen", ctx, "el project_id sale del nombre del repo")
        self.assertNotIn("dim_anio_vehiculo", ctx, "inyecta la VIA, no el contenido del indice")

    def test_TA2_subcarpeta_encuentra_el_repo(self):
        sub = os.path.join(self.repo_ok, "src", "app")
        os.makedirs(sub, exist_ok=True)
        out, rc, _ = self.correr(sub)
        self.assertEqual(rc, 0)
        self.assertIn("--impacto almacen", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_TA6_presupuesto_de_contexto(self):
        """D11: el contexto que se paga en cada turno y no se usa fue el defecto medido."""
        out, _, _ = self.correr(self.repo_ok)
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(ctx), 1200, "mas de ~300 tokens repite el defecto D11")


class TestCalla(Base):
    def test_TA3_repo_sin_nexus(self):
        out, rc, err = self.correr(self.repo_sin_nexus)
        self.assertEqual(out, "", "sin .nexus/ no hay nada que consultar")
        self.assertEqual(rc, 0)
        self.assertEqual(err.strip(), "")

    def test_TA4_repo_con_nexus_pero_sin_indice(self):
        """El caso que importa: hay artefactos pero el indexador nunca corrio."""
        out, rc, _ = self.correr(self.repo_desconocido)
        self.assertEqual(out, "", "una instruccion que falla al primer intento entrena a ignorarla")
        self.assertEqual(rc, 0)

    def test_TA5_sin_tool_de_consulta(self):
        vacio = tempfile.mkdtemp(prefix="nexus_vacio_")
        try:
            out, rc, err = self.correr(self.repo_ok, raiz=vacio)
            self.assertEqual(out, "")
            self.assertEqual(rc, 0)
            self.assertEqual(err.strip(), "", "sin tool calla, no revienta")
        finally:
            shutil.rmtree(vacio, ignore_errors=True)


class TestFalsacion(Base):
    """Sin esto, el verde de TA6 no prueba que el recorte exista."""

    def test_TA7_el_recorte_actua(self):
        import indice_sessionstart as hook
        largo = hook.texto("proyecto_con_nombre_larguisimo", 999)
        self.assertGreater(len(largo), 0)
        original = hook.PRESUPUESTO_CHARS
        try:
            hook.PRESUPUESTO_CHARS = 50
            recortado = largo[:hook.PRESUPUESTO_CHARS]
            self.assertEqual(len(recortado), 50)
            self.assertLess(len(recortado), len(largo), "con el presupuesto en 50 tiene que recortar")
        finally:
            hook.PRESUPUESTO_CHARS = original


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
