#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_bugs_resolver.py — `corregido-historico`: un defecto registrado ya corregido llega a
`corregido` solo si su fix esta en el trunk, su verificador pasa y la reproduccion medida esta
citada; en cualquier otro caso el resolver rechaza (exit 2) y el archivo queda byte a byte igual.

DESIGN_desktop-al-dia.md §3.1 (2026-09-10): cinco defectos corregidos y desplegados en
asistente-voz quedaban en `reportado` porque `replicado` exige ejecutar una reproduccion que
falle, y el codigo que fallaba ya no estaba.

USO
  python nexus/tools/tests/test_bugs_resolver.py
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RESOLVER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(AQUI))),
                        "skills", "nexus-bugs", "scripts", "bugs_resolver.py")

BUG = """---
id: BUG-DEMO
titulo: La carga duplica filas
estado: reportado
severidad: alta
origen: interno
ref_externa: null
componente: carga.py
familia: aislado
ref_fix: [FIX-1]
fix_sha: {sha}
entornos: prod
reproduccion: null
verificador: {verificador}
evidencia_ok: 0
evidencia_fallo: 0
descubierto: 2026-09-01
actualizado: 2026-09-01
---

## Reporte

{reporte}

## Actual vs esperado

Actual: dos filas. Esperado: una.

## Causa raíz

{causa}

## Descartado

## Pendiente
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          capture_output=True, text=True)


class TestCorregidoHistorico(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_bugs_")
        git(self.repo, "init", "-q")
        io.open(os.path.join(self.repo, "carga.py"), "w").write("print(1)\n")
        git(self.repo, "add", "carga.py")
        git(self.repo, "commit", "-q", "-m", "fix")
        self.sha = git(self.repo, "rev-parse", "--short", "HEAD").stdout.strip()
        os.makedirs(os.path.join(self.repo, "docs", "bugs"))
        self.ruta = os.path.join(self.repo, "docs", "bugs", "BUG-DEMO.md")

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def escribir(self, sha=None, verificador='python -c "raise SystemExit(0)"',
                 reporte="[D] medido en prod: 2 filas por cliente.", causa="[D] la carga no declara clave."):
        io.open(self.ruta, "w", encoding="utf-8", newline="\n").write(BUG.format(
            sha=sha or self.sha, verificador=verificador, reporte=reporte, causa=causa))
        return io.open(self.ruta, "rb").read()

    def resolver(self, *args):
        return subprocess.run([sys.executable, RESOLVER, *args], cwd=self.repo, capture_output=True,
                              text=True, encoding="utf-8")

    def test_a_conforme_pasa_a_corregido_y_luego_a_desplegado(self):
        self.escribir()
        p = self.resolver("corregido-historico", "BUG-DEMO", "--evidencia", "repro.log")
        self.assertEqual(p.returncode, 0, p.stderr)
        texto = io.open(self.ruta, encoding="utf-8").read()
        self.assertIn("estado: corregido", texto)
        self.assertIn("reproduccion: historica", texto)
        self.assertIn("evidencia_ok: 1", texto)
        self.assertIn("Reproducción histórica: repro.log", texto)
        # El camino normal sigue: de corregido a desplegado por el trunk (entorno sin rama propia).
        p = self.resolver("avanzar", "BUG-DEMO")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("estado: desplegado", io.open(self.ruta, encoding="utf-8").read())

    def test_b_sin_D_en_el_reporte_rechaza_sin_tocar(self):
        antes = self.escribir(reporte="Se vio en prod.")
        p = self.resolver("corregido-historico", "BUG-DEMO", "--evidencia", "repro.log")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(io.open(self.ruta, "rb").read(), antes)

    def test_c_verificador_que_falla_rechaza_sin_tocar(self):
        antes = self.escribir(verificador='python -c "raise SystemExit(1)"')
        p = self.resolver("corregido-historico", "BUG-DEMO", "--evidencia", "repro.log")
        self.assertEqual(p.returncode, 2)
        self.assertIn("verificador", p.stderr)
        self.assertEqual(io.open(self.ruta, "rb").read(), antes)

    def test_d_fix_sha_que_no_es_ancestro_rechaza_sin_tocar(self):
        antes = self.escribir(sha="0123abc")
        p = self.resolver("corregido-historico", "BUG-DEMO", "--evidencia", "repro.log")
        self.assertEqual(p.returncode, 2)
        self.assertIn("no es ancestro", p.stderr)
        self.assertEqual(io.open(self.ruta, "rb").read(), antes)

    def test_e_sin_evidencia_rechaza(self):
        antes = self.escribir()
        p = self.resolver("corregido-historico", "BUG-DEMO")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(io.open(self.ruta, "rb").read(), antes)

    def test_f_una_reproduccion_historica_no_se_ejecuta_como_comando(self):
        """Si alguien retrocede un bug historico, `avanzar` no debe correr 'historica' en la shell."""
        self.escribir()
        self.resolver("corregido-historico", "BUG-DEMO", "--evidencia", "repro.log")
        self.resolver("retroceder", "BUG-DEMO", "--motivo", "revisar")
        self.resolver("retroceder", "BUG-DEMO", "--motivo", "revisar")
        self.resolver("retroceder", "BUG-DEMO", "--motivo", "revisar")
        p = self.resolver("avanzar", "BUG-DEMO")
        self.assertEqual(p.returncode, 2)
        self.assertIn("historica", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
