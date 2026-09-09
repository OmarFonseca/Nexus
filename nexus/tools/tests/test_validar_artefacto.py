#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_validar_artefacto.py — el validador exige `matched_in` por perfil SOLO bajo `--exigir-perfiles`.

Medido el 2026-09-06 (EVAL_pipeline-repo-nuevo.md VER-spring_petclinic-003): el inventario de
spring_petclinic traia `stack_profiles_applied: [sql]` y ningun `matched_in`, aunque el contrato lo
manda. El flag es de la skill al escribir; el barrido no lo pasa, para no volver rojos los
inventarios anteriores a la regla.

USO
  python nexus/tools/tests/test_validar_artefacto.py
"""
import datetime
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import validar_artefacto as v  # noqa: E402

CABECERA = "schema_version: 1\nartifact_type: inventory\nnexus_core_version: 1.29.0\n"


class TestPerfiles(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_validar_")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def archivo(self, cuerpo):
        ruta = os.path.join(self.dir, "inventory.yaml")
        io.open(ruta, "w", encoding="utf-8").write(CABECERA + cuerpo)
        return ruta

    def test_V1_lista_de_nombres_rojo_con_flag_verde_sin_el(self):
        """La forma que escribio spring_petclinic."""
        ruta = self.archivo("stack_profiles_applied:\n- sql\nfiles: []\n")
        self.assertTrue(v.validar(ruta, "inventory")["ok"], "sin el flag sigue siendo legible")
        r = v.validar(ruta, "inventory", exigir_perfiles=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "perfil aplicado sin matched_in")
        self.assertEqual(r["perfiles"], ["sql"])

    def test_V2_objeto_sin_matched_in_tambien_rojo(self):
        ruta = self.archivo("stack_profiles_applied:\n- profile_id: sql\n  basis: path_signal\nfiles: []\n")
        r = v.validar(ruta, "inventory", exigir_perfiles=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["perfiles"], ["sql"])

    def test_V3_forma_del_contrato_verde(self):
        ruta = self.archivo("stack_profiles_applied:\n- profile_id: sql\n  matched_in: [src/main/resources/db]\n"
                            "  basis: path_signal\nfiles: []\n")
        self.assertTrue(v.validar(ruta, "inventory", exigir_perfiles=True)["ok"])

    def test_V5_solo_parse_atrapa_clave_repetida_sin_exigir_encabezado(self):
        """El caso de fix_log.yaml en 3 proyectos (2026-09-06): sin encabezado por forma, roto por `status` repetido."""
        ruta = os.path.join(self.dir, "fix_log.yaml")
        io.open(ruta, "w", encoding="utf-8").write("fixes:\n- fix_id: FIX-1\n  status: proposed\n  status: applied\n")
        r = v.validar(ruta, solo_parse=True)
        self.assertFalse(r["ok"]); self.assertIn("clave repetida", r["detalle"])
        io.open(ruta, "w", encoding="utf-8").write("fixes:\n- fix_id: FIX-1\n  status: proposed\n")
        self.assertTrue(v.validar(ruta, solo_parse=True)["ok"], "sin encabezado y parsea: verde bajo --solo-parse")
        self.assertFalse(v.validar(ruta)["ok"], "sin el flag sigue exigiendo encabezado")

    def test_V4_sin_perfiles_verde(self):
        """unknown_stack: lista vacia, nada que exigir."""
        ruta = self.archivo("stack_profiles_applied: []\nfiles: []\n")
        self.assertTrue(v.validar(ruta, "inventory", exigir_perfiles=True)["ok"])



class TestFrescura(unittest.TestCase):
    """La cabecera sin re-sellar: el archivo se reescribe y `last_updated` se queda atras.

    Medido el 2026-09-08 en asistente-voz: coverage_ledger, flows y audit reescritos ese dia
    declaraban 20, 18 y 21 de agosto. El dashboard leia la auditoria como vencida hace 18 dias.
    """

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_frescura_")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def archivo(self, declarada):
        ruta = os.path.join(self.dir, "inventory.yaml")
        cabeza = ("last_updated: '%s'" + "\n") % declarada if declarada else ""
        cuerpo = CABECERA + cabeza + "files: []" + "\n"
        io.open(ruta, "w", encoding="utf-8").write(cuerpo)
        return ruta

    def test_F1_cabecera_vieja_avisa_sin_volverlo_ilegible(self):
        ruta = self.archivo("2026-08-20T04:28:33+00:00")
        r = v.validar(ruta, "inventory")
        self.assertTrue(r["ok"], "una cabecera vieja no vuelve ilegible el artefacto")
        self.assertIn("cabecera_sin_resellar", r)
        self.assertGreater(r["dias_de_atraso"], 1)

    def test_F2_mismo_dia_no_avisa_aunque_pasen_horas(self):
        """El falso positivo que se midio: operational_map.yaml declaraba las 16:00 y se
        escribio 16:13. Un check que marca eso se aprende a ignorar en una semana."""
        hoy = datetime.datetime.now(datetime.timezone.utc)
        ruta = self.archivo(hoy.replace(hour=0, minute=1).isoformat())
        r = v.validar(ruta, "inventory")
        self.assertNotIn("cabecera_sin_resellar", r, "mismo dia de calendario: al dia")

    def test_F3_exigir_frescura_lo_vuelve_fallo(self):
        ruta = self.archivo("2026-08-20T04:28:33+00:00")
        self.assertFalse(v.validar(ruta, "inventory", exigir_frescura=True)["ok"])

    def test_F4_sin_last_updated_no_inventa_un_aviso(self):
        """CORE §5 lo exige, pero ausente != viejo: este check mide frescura, no completitud."""
        r = v.validar(self.archivo(None), "inventory")
        self.assertTrue(r["ok"])
        self.assertNotIn("cabecera_sin_resellar", r)


if __name__ == "__main__":
    unittest.main(verbosity=1)
