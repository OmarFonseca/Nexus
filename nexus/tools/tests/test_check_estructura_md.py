#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_check_estructura_md.py — el check distingue OK, FALLA y deuda, y NO le impone a un
tipo la convencion de otro.

Iniciativa `estructura-md` (2026-09-08). Lo que estas pruebas fijan es sobre todo lo que el
check NO debe hacer: su primera version marcaba FALLA a los 27 BUG de asistente-voz —el
artefacto mejor estructurado del ecosistema— por pedirles un campo `tipo` inventado y una
maquina de estados ajena. Un verificador que castiga al que ya hacia bien las cosas se apaga,
y un check apagado no verifica nada.

USO
  python nexus/tools/tests/test_check_estructura_md.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import check_estructura_md as chk  # noqa: E402

DESIGN_OK = """---
id: DESIGN-20260908-001
titulo: Un diseno cualquiera
tipo: design
estado: espera-decision
severidad: alta
---

# DESIGN-20260908-001 — Un diseno cualquiera

> **En una línea.** De que va esto.

## Decisiones (0 tomadas)
ninguna

## Hallazgos (0)
ninguno

## Reproducción

`comando` → `salida`

## Requerimientos
lo que sea
"""

BUG_OK = """---
id: BUG-ALGO
titulo: Algo se rompe
estado: descartado
severidad: alta
origen: operador
---

## Reporte
lo que sea
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="estructura-")
        os.makedirs(os.path.join(self.repo, ".nexus", "designs"))
        os.makedirs(os.path.join(self.repo, "docs", "bugs"))

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def _poner(self, rel, texto):
        ruta = os.path.join(self.repo, rel)
        io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto)
        return ruta

    def _estado(self, rel, texto, tipo):
        return chk.revisar(self._poner(rel, texto), tipo)


class Estructura(Base):
    def test_design_completo_es_ok(self):
        est, fallas = self._estado(".nexus/designs/DESIGN-1.md", DESIGN_OK, "design")
        self.assertEqual((est, fallas), ("OK", []))

    def test_bug_no_necesita_campo_tipo(self):
        """El defecto que estas pruebas existen para que no vuelva."""
        est, fallas = self._estado("docs/bugs/BUG-A.md", BUG_OK, "bug")
        self.assertEqual(est, "OK", fallas)

    def test_bug_conserva_su_maquina_de_estados(self):
        for e in ("reportado", "diagnosticado", "desplegado", "descartado", "cerrado"):
            est, fallas = self._estado("docs/bugs/BUG-B.md", BUG_OK.replace("descartado", e), "bug")
            self.assertEqual(est, "OK", "%s deberia ser valido en un bug: %s" % (e, fallas))

    def test_un_estado_de_design_no_vale_en_un_bug(self):
        est, fallas = self._estado("docs/bugs/BUG-C.md", BUG_OK.replace("descartado", "borrador"), "bug")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("no es de un bug" in f for f in fallas), fallas)

    def test_sin_front_matter_es_deuda_no_falla(self):
        est, _ = self._estado(".nexus/designs/DESIGN-2.md", "# Viejo\n\n## Requerimientos\n", "design")
        self.assertEqual(est, "viejo")

    def test_design_sin_reproduccion_es_falla(self):
        """Medido el 2026-09-09: seis medidas reales sostuvieron un diagnostico falso porque el
        turno nunca se corrio. Un DESIGN sin `## Reproducción` no tiene sobre que diagnosticar."""
        sin = DESIGN_OK.replace("## Reproducción\n\n`comando` → `salida`\n\n", "")
        est, fallas = self._estado(".nexus/designs/DESIGN-3.md", sin, "design")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("Reproducción" in f for f in fallas), fallas)

    def test_decisiones_abajo_es_falla(self):
        """El defecto original: lo accionable al 90% del documento."""
        malo = DESIGN_OK.replace("## Decisiones (0 tomadas)\nninguna\n\n## Hallazgos (0)\nninguno\n\n## Reproducción\n\n`comando` → `salida`\n\n## Requerimientos\nlo que sea\n",
                                 "## Requerimientos\nlo que sea\n\n## Reproducción\n\n`comando` → `salida`\n\n## Hallazgos (0)\nninguno\n\n## Decisiones (0 tomadas)\nninguna\n")
        est, fallas = self._estado(".nexus/designs/DESIGN-3.md", malo, "design")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("lo accionable" in f for f in fallas), fallas)

    def test_falta_la_linea_de_resumen(self):
        est, fallas = self._estado(".nexus/designs/DESIGN-4.md",
                                   DESIGN_OK.replace("> **En una línea.** De que va esto.\n\n", ""), "design")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("resumen" in f for f in fallas), fallas)

    def test_sinonimo_de_severidad_se_rechaza(self):
        est, fallas = self._estado(".nexus/designs/DESIGN-5.md",
                                   DESIGN_OK.replace("severidad: alta", "severidad: alta\nprioridad: 1"), "design")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("prioridad" in f for f in fallas), fallas)

    def test_design_sin_severidad_falla(self):
        est, fallas = self._estado(".nexus/designs/DESIGN-6.md",
                                   DESIGN_OK.replace("severidad: alta\n", ""), "design")
        self.assertEqual(est, "FALLA")
        self.assertTrue(any("severidad" in f for f in fallas), fallas)


class Escaneo(Base):
    def test_cuenta_ok_falla_y_deuda_por_separado(self):
        self._poner(".nexus/designs/DESIGN-1.md", DESIGN_OK)
        self._poner(".nexus/designs/DESIGN-2.md", "# sin front-matter\n")
        self._poner("docs/bugs/BUG-A.md", BUG_OK.replace("descartado", "borrador"))
        filas = chk.escanear(self.repo)
        por = {}
        for f in filas:
            por[f["estado"]] = por.get(f["estado"], 0) + 1
        self.assertEqual(por, {"OK": 1, "viejo": 1, "FALLA": 1})

    def test_archivo_ilegible_no_tumba_el_escaneo(self):
        ruta = os.path.join(self.repo, ".nexus", "designs", "DESIGN-X.md")
        with open(ruta, "wb") as fh:
            fh.write(b"\xff\xfe\x00binario")
        self.assertEqual(len(chk.escanear(self.repo)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
