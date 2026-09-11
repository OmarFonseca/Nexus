#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_map_sessionstart_app.py — al abrir Claude Code en un repo con `.nexus/`, el hook de arranque
lo registra si falta y le dice al usuario qué muestra NEXUS Desktop y qué comando sigue.

DESIGN_desktop-guia.md, decision 3 (2026-09-10): un compañero corrió el pipeline, abrió la app,
vio 0 proyectos y nada en la sesión le dijo por qué. Y el hook callaba entero en 26 de 31 repos
porque la sección del mapa lanzaba con `commands` en forma de lista.

Se corre el hook real como proceso, con `NEXUS_CLAUDE_DIR` apuntando a una máquina de prueba: el
registro vacío que deja el motor y el índice del fixture (proyecto `almacen`).

USO
  python nexus/tools/tests/test_map_sessionstart_app.py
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
RAIZ_REAL = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
HOOK = os.path.join(RAIZ_REAL, "hooks", "nexus_map_sessionstart.py")
sys.path.insert(0, AQUI)
import fixture_indice  # noqa: E402

REGISTRO_DEL_MOTOR = ("schema_version: 1\nartifact_type: registry_of_projects\n"
                      "last_updated: 2026-09-10T00:00:00Z\nprojects: []\n")


class TestLineaDeLaApp(unittest.TestCase):
    def setUp(self):
        self.claude = tempfile.mkdtemp(prefix="nexus_claude_")
        fixture_indice.construir(self.claude)
        self.registro = os.path.join(self.claude, "nexus", "registry_of_projects.yaml")
        io.open(self.registro, "w", encoding="utf-8", newline="\n").write(REGISTRO_DEL_MOTOR)
        self.repo = tempfile.mkdtemp(prefix="almacen_")
        os.makedirs(os.path.join(self.repo, ".nexus"))
        io.open(os.path.join(self.repo, ".nexus", "_state.yaml"), "w", encoding="utf-8").write(
            "project_id: almacen\n")

    def tearDown(self):
        shutil.rmtree(self.claude, ignore_errors=True)
        shutil.rmtree(self.repo, ignore_errors=True)

    def correr(self):
        env = dict(os.environ, NEXUS_CLAUDE_DIR=self.claude, PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, HOOK], input=json.dumps({"cwd": self.repo, "source": "startup"}),
                           capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
        return json.loads(p.stdout) if p.stdout.strip() else {}

    def test_S1_registra_y_dice_el_siguiente_comando(self):
        d = self.correr()
        msg = d.get("systemMessage") or ""
        self.assertIn("Registrado ahora en NEXUS Desktop", msg, d)
        self.assertIn("siguiente: /nexus-audit", msg, "lo que bloquea va primero: el fixture trae audit.yaml ilegible")
        self.assertIn("2 para terminar", msg)
        self.assertIn(msg, d["hookSpecificOutput"]["additionalContext"], "la misma linea va al modelo")
        self.assertIn("almacen", io.open(self.registro, encoding="utf-8").read())

    def test_S2_la_segunda_sesion_no_vuelve_a_registrar(self):
        self.correr()
        d = self.correr()
        self.assertNotIn("Registrado ahora", d.get("systemMessage") or "")
        self.assertEqual(io.open(self.registro, encoding="utf-8").read().count("project_id: almacen"), 1)

    def test_S3_un_mapa_con_commands_en_lista_no_calla_al_hook(self):
        io.open(os.path.join(self.repo, ".nexus", "operational_map.yaml"), "w", encoding="utf-8").write(
            "schema_version: 1\nartifact_type: operational_map\nrepo_hash_at_update: abc1234\n"
            "commands:\n  - command_id: CMD:http:GET /\n")
        d = self.correr()
        self.assertTrue(d.get("systemMessage"), "antes el hook entero salia sin nada")


if __name__ == "__main__":
    unittest.main(verbosity=1)
