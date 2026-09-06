#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_regla_cero.py — la Regla 0 ofrece lo que el proyecto TIENE, desde una sola fuente.

Medido el 2026-09-05 (EVAL_verificacion-correcciones.md VER-react_rw-003): el CLAUDE.md de un
frontend sin una tabla ofrecia `--tabla DATA:esquema.tabla` y no `--usos`, porque la plantilla
de prepare era una segunda copia de la regla que el hook ya habia corregido. Estas pruebas
fijan las tres salidas (hook, comandos, seccion) sobre tres proyectos: uno con datos, uno solo
con codigo, uno que no esta en el indice.

USO
  python nexus/tools/tests/test_regla_cero.py
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
TOOL = os.path.join(TOOLS, "regla_cero.py")
sys.path.insert(0, AQUI)
sys.path.insert(0, TOOLS)
import fixture_indice  # noqa: E402
import regla_cero  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raiz = tempfile.mkdtemp(prefix="nexus_regla0_")
        carpeta = os.path.join(cls.raiz, "nexus", ".indice")
        os.makedirs(carpeta)
        con = sqlite3.connect(os.path.join(carpeta, "indice.sqlite"))
        con.executescript(fixture_indice.DDL)
        for pid in ("tablas", "codigo"):
            con.execute("INSERT INTO proyectos (project_id, nombre, repo_root) VALUES (?,?,?)",
                        (pid, pid, "C:/repos/" + pid))
        con.execute("INSERT INTO datos VALUES (%s)" % ",".join("?" * 13),
                    ("tablas", "DATA:dwh.ventas", "table", "dwh", "ventas", 0, "EXPLICITA",
                     json.dumps(["tsql"]), 1, 1, 1, 0, 1))
        con.execute("INSERT INTO simbolos VALUES (?,?,?,?,?,?,?,?,?)",
                    ("codigo", "SYM:src/a.js:limit", "funcion", "limit", "limit", "src/a.js", 1, 3, "javascript"))
        # Un proyecto que ya paso por AUDIT y por los gates: hallazgos y decisiones indexados.
        con.execute("INSERT INTO proyectos (project_id, nombre, repo_root) VALUES (?,?,?)",
                    ("auditado", "auditado", "C:/repos/auditado"))
        con.execute("INSERT INTO hallazgos VALUES (?,?,?,?,?,?,?,?)",
                    ("auditado", "audit", "AF-001", "important", "validador incompleto", "abierto", "src/v.py", 51))
        con.execute("INSERT INTO decisiones VALUES (?,?,?,?,?,?)",
                    ("auditado", "DEC-001", "2026-09-06T00:00:00Z", "nexus-prepare", "profile_review", "aprobado"))
        con.commit()
        con.close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.raiz, ignore_errors=True)

    def correr(self, *args):
        env = dict(os.environ, NEXUS_CLAUDE_DIR=self.raiz, PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, TOOL, *args], capture_output=True, text=True,
                           encoding="utf-8", env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout


class TestQueOfrece(Base):
    def test_R1_con_datos_ofrece_tablas(self):
        out = self.correr("tablas", "--formato", "comandos")
        self.assertIn("--tabla   tablas", out)
        self.assertIn("--impacto tablas", out)
        self.assertNotIn("--usos", out, "sin simbolos no se ofrece lo que no puede responder")

    def test_R2_solo_codigo_ofrece_usos_y_no_tablas(self):
        """El caso de react_rw: 68 simbolos, 0 tablas."""
        out = self.correr("codigo", "--formato", "comandos")
        self.assertIn("--usos    codigo", out)
        self.assertIn("--simbolo codigo", out)
        self.assertNotIn("DATA:", out, "ofrecer tablas a un frontend sin tablas es el defecto medido")

    def test_R3_no_indexado_generico_y_lo_dice(self):
        out = self.correr("fantasma", "--formato", "comandos")
        self.assertIn("--buscar", out)
        self.assertIn("--huecos  fantasma", out)
        self.assertNotIn("DATA:", out)
        self.assertNotIn("--usos", out)
        self.assertIn("no esta indexado", out)

    def test_R4_seccion_claude_md_completa(self):
        out = self.correr("codigo", "--formato", "claude_md")
        self.assertTrue(out.startswith("### Regla 0"), "el encabezado es lo que check_routing exige")
        self.assertIn("primera acción", out)
        self.assertIn("```", out)
        self.assertNotIn("{PROJECT_ID}", out, "sin placeholders: el comando sale ejecutable")

    def test_R5_hook_imperativo_y_con_el_proyecto(self):
        out = self.correr("tablas")
        self.assertIn("PRIMERA accion", out)
        self.assertIn("que sabemos de la tabla X", out)
        self.assertIn("--tabla   tablas", out)


class TestHallazgosYDecisiones(Base):
    """VER-spring_petclinic-004: el indice tenia 3 hallazgos y 14 decisiones y la regla no ofrecia
    ningun comando para llegar a ellos; brazo B abrio audit.yaml y _decision_log.yaml a mano."""

    def test_R7_con_audit_ofrece_hallazgos_y_decisiones(self):
        out = self.correr("auditado", "--formato", "comandos")
        self.assertIn("--hallazgos auditado", out)
        self.assertIn("--decisiones auditado", out)
        hook = self.correr("auditado")
        self.assertIn("que riesgos o hallazgos tiene", hook)
        self.assertIn("que decidio NEXUS solo", hook)

    def test_R8_sin_audit_no_los_ofrece(self):
        for pid in ("tablas", "codigo", "fantasma"):
            out = self.correr(pid, "--formato", "comandos")
            self.assertNotIn("--hallazgos", out, pid)
            self.assertNotIn("--decisiones", out, pid)


class TestUnaSolaFuente(Base):
    def test_R6_hook_y_seccion_ofrecen_los_mismos_comandos(self):
        """Si esto falla, volvieron a existir dos copias."""
        _, n_d, n_s = regla_cero.que_tiene("codigo", self.raiz)
        de_hook = [l.strip() for l in regla_cero.texto_hook("codigo", None, n_d, n_s).splitlines()
                   if "indice_consulta.py" in l]
        de_seccion = [l.strip() for l in regla_cero.seccion_claude_md("codigo", True, n_d, n_s).splitlines()
                      if "indice_consulta.py" in l]
        self.assertEqual(de_hook, de_seccion)


if __name__ == "__main__":
    unittest.main(verbosity=1)
