#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_consulta_gate.py — el primer Grep/Glob del turno en un repo indexado se niega hasta que hay
una consulta al indice; despues el turno es libre. Escotillas: modo avisar, «sin indice», repo no
indexado, Read.

DESIGN_entrega-equipo.md §2 (2026-09-06).

USO
  python nexus/tools/tests/test_consulta_gate.py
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
GATE = os.path.join(RAIZ, "hooks", "consulta_gate.py")
KF = os.path.join(RAIZ, "hooks", "knowledge_first.py")
sys.path.insert(0, AQUI)
import fixture_indice  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claude = tempfile.mkdtemp(prefix="nexus_gate_claude_")
        fixture_indice.construir(cls.claude)   # proyectos indexados: almacen, asistente
        shutil.copy(os.path.join(TOOLS, "regla_cero.py"), os.path.join(cls.claude, "nexus", "tools", "regla_cero.py")) \
            if os.path.isdir(os.path.join(cls.claude, "nexus", "tools")) else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.claude, ignore_errors=True)

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="nexus_gate_")
        self.repo = os.path.join(self.base, "almacen")     # el id sale del basename: coincide con el fixture
        os.makedirs(os.path.join(self.repo, ".nexus"))
        io.open(os.path.join(self.repo, ".nexus", "_state.yaml"), "w", encoding="utf-8").write("schema_version: 1\nartifact_type: state\n")

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def hook(self, script, payload):
        env = dict(os.environ, NEXUS_CLAUDE_DIR=self.claude, PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, script], input=json.dumps(payload), capture_output=True,
                           text=True, encoding="utf-8", env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip()

    def prompt(self, texto="donde se crea la tabla ventas"):
        return self.hook(KF, {"hook_event_name": "UserPromptSubmit", "prompt": texto, "cwd": self.repo})

    def grep(self, path=None):
        ti = {"pattern": "ventas"}
        if path:
            ti["path"] = path
        out = self.hook(GATE, {"hook_event_name": "PreToolUse", "tool_name": "Grep", "tool_input": ti, "cwd": self.repo})
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "allow"

    def consulta(self):
        self.hook(GATE, {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                         "tool_input": {"command": "python ~/.claude/nexus/tools/indice_consulta.py --tabla almacen DATA:dwh.ventas"},
                         "cwd": self.repo})


class TestCandado(Base):
    def test_C1_primer_grep_sin_consulta_se_niega_con_los_comandos(self):
        self.prompt()
        out = self.hook(GATE, {"hook_event_name": "PreToolUse", "tool_name": "Grep", "tool_input": {"pattern": "x"}, "cwd": self.repo})
        d = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(d["permissionDecision"], "deny")
        self.assertIn("indice_consulta.py", d["permissionDecisionReason"])
        self.assertIn("sin indice", d["permissionDecisionReason"])

    def test_C2_tras_consultar_el_turno_es_libre(self):
        self.prompt()
        self.assertEqual(self.grep(), "deny")
        self.consulta()
        self.assertEqual(self.grep(), "allow")
        self.assertEqual(self.grep(), "allow", "no vuelve a exigir en el mismo turno")

    def test_C3_el_prompt_siguiente_abre_otro_turno(self):
        self.prompt(); self.consulta()
        self.assertEqual(self.grep(), "allow")
        self.prompt("y ahora otra cosa")
        self.assertEqual(self.grep(), "deny")

    def test_C4_escotilla_sin_indice_en_el_prompt(self):
        self.prompt("busca a mano, sin indice, la cadena XYZ")
        self.assertEqual(self.grep(), "allow")

    def test_C5_modo_avisar_no_bloquea(self):
        io.open(os.path.join(self.repo, ".nexus", "_state.yaml"), "a", encoding="utf-8").write("consulta_primero: avisar\n")
        self.prompt()
        self.assertEqual(self.grep(), "allow")

    def test_C6_repo_no_indexado_no_opina(self):
        otro = os.path.join(self.base, "sin_indice")
        os.makedirs(os.path.join(otro, ".nexus"))
        self.hook(KF, {"hook_event_name": "UserPromptSubmit", "prompt": "x", "cwd": otro})
        out = self.hook(GATE, {"hook_event_name": "PreToolUse", "tool_name": "Grep", "tool_input": {"pattern": "x"}, "cwd": otro})
        self.assertEqual(out, "")

    def test_C7_grep_fuera_del_repo_y_read_no_se_gatean(self):
        self.prompt()
        self.assertEqual(self.grep(path=self.claude), "allow", "un Grep sobre otra carpeta no es barrer este repo")
        out = self.hook(GATE, {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "x.py"}, "cwd": self.repo})
        self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main(verbosity=1)
