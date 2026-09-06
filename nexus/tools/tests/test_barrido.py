#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_barrido.py — el barrido de artefactos (fase G, T-28) encuentra lo roto y repara solo
la codificacion, sin tocar lo que exige una decision.

Los textos rotos se CONSTRUYEN desde el texto sano (utf-8 -> latin-1/cp1252), no se pegan como
literales: un editor que los "arregle" al guardar dejaria el test probando otra cosa.

USO
  python nexus/tools/tests/test_barrido.py
"""
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import barrido_artefactos as b  # noqa: E402


def roto_cp1252(sano):
    return sano.encode("utf-8").decode("cp1252")


def roto_latin1(sano):
    return sano.encode("utf-8").decode("latin-1")


class TestMojibake(unittest.TestCase):
    def test_B1_repara_utf8_leido_como_cp1252(self):
        """Los casos medidos en asistente-voz (MEJORAS T-28): exfiltración, inválido."""
        for sano in ("exfiltración", "inválido", "año y niño"):
            self.assertNotEqual(roto_cp1252(sano), sano)
            self.assertEqual(b.reparar_texto(roto_cp1252(sano)), sano)

    def test_B2_comillas_y_guiones_tipograficos(self):
        """E2 80 xx leido como Latin-1: el tercer byte puede caer en un control (0x9d)."""
        for sano in ("dice “hola”", "reportes BI — alta", "rango 1–2"):
            self.assertNotEqual(roto_latin1(sano), sano)
            self.assertEqual(b.reparar_texto(roto_latin1(sano)), sano)

    def test_B2b_flechas_y_signos_matematicos(self):
        """E2 86 92 (flecha), E2 89 A5 (mayor o igual), C3 9A (U mayuscula acentuada): el segundo
        byte cae en los signos que cp1252 pone en 0x80-0x9F, no en U+0080-U+00BF."""
        for sano in ("A → B", "x ≥ 3", "Último", "≈ igual"):
            self.assertNotEqual(roto_cp1252(sano), sano)
            self.assertEqual(b.reparar_texto(roto_cp1252(sano)), sano)

    def test_B3_no_toca_lo_sano(self):
        sano = "exfiltración, año, “hola” — sin cambios; Ámbito con Á inicial"
        self.assertEqual(b.reparar_texto(sano), sano)
        self.assertEqual(len(b.MOJIBAKE.findall(sano)), 0, "una mayuscula acentuada no es mojibake")

    def test_B4_detecta_tramos(self):
        self.assertGreaterEqual(len(b.MOJIBAKE.findall(roto_cp1252("exfiltración inválida"))), 2)


class TestQueRevisa(unittest.TestCase):
    def test_B5_ignora_respaldos_y_archivos_de_sesion(self):
        raiz = tempfile.mkdtemp(prefix="nexus_barrido_")
        try:
            nx = os.path.join(raiz, ".nexus")
            os.makedirs(nx)
            for n in ("inventory.yaml", "flows.yaml.pre_faseA", "_parte-bug-x.yaml", "_plan-y.yaml",
                      "fix_log.yaml", "audit.yaml.bak"):
                open(os.path.join(nx, n), "w", encoding="utf-8").write("a: 1\n")
            vistos = sorted(os.path.basename(r) for r in b.artefactos(raiz))
            self.assertEqual(vistos, ["fix_log.yaml", "inventory.yaml"])
        finally:
            shutil.rmtree(raiz, ignore_errors=True)

    def test_B6_sin_encabezado_no_es_ilegible(self):
        """Medido el 2026-09-06: 12 de 21 'ilegibles' de la maquina parseaban bien y solo les
        faltaba schema_version/artifact_type (anteriores a la 1.20). El rojo tapaba a los 9 rotos."""
        import validar_artefacto as v
        raiz = tempfile.mkdtemp(prefix="nexus_barrido_")
        try:
            viejo = os.path.join(raiz, "project.yaml")
            roto = os.path.join(raiz, "flows.yaml")
            open(viejo, "w", encoding="utf-8").write("project_id: x\nstack: java\n")
            open(roto, "w", encoding="utf-8").write("schema_version: 1\nartifact_type: flows\nflows: [\n")
            r1, r2 = v.validar(viejo), v.validar(roto)
            self.assertEqual(r1["error"], "faltan claves obligatorias", "parsea: es viejo, no roto")
            self.assertEqual(r2["error"], "no parsea como YAML", "este si es ilegible")
            # Es la distincion que main() aplica: 'claves obligatorias' -> sin_encabezado; otro error -> ilegible.
            self.assertIn("claves obligatorias", r1["error"])
            self.assertNotIn("claves obligatorias", r2["error"])
        finally:
            shutil.rmtree(raiz, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=1)
