#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_bitacora.py — la fila del validador la calcula `append`, y lo tardio se estampa.

Medido el 2026-09-06 (EVAL_pipeline-repo-nuevo.md VER-spring_petclinic-002): las 7 entradas de una
corrida se anexaron en lote al final, ninguna con la fila `artifact_validates_mech`, aunque el
validador habia corrido 10 veces. Estas pruebas fijan que la fila sale de la herramienta y que una
entrada escrita tarde lo dice.

USO
  python nexus/tools/tests/test_bitacora.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import bitacora as b  # noqa: E402

CABECERA = "schema_version: 1\nartifact_type: %s\nnexus_core_version: 1.29.0\n"


def estado(etapas_hechas):
    lineas = ["schema_version: 1", "artifact_type: state", "pipeline:"]
    for e in b.ETAPAS:
        lineas += ["  %s:" % e, "    status: %s" % ("done" if e in etapas_hechas else "not_started")]
    return "\n".join(lineas) + "\n"


REGISTRO_VACIO = ("schema_version: 1\nartifact_type: registry_of_projects\n"
                  "last_updated: 2026-09-10T00:00:00Z\nprojects: []\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="nexus_bitacora_")
        self.nx = os.path.join(self.repo, ".nexus")
        os.makedirs(self.nx)
        # `append` da de alta el repo: sin esto, las pruebas escribirian en el registro real.
        self.claude = tempfile.mkdtemp(prefix="nexus_claude_")
        os.makedirs(os.path.join(self.claude, "nexus"))
        self.registro = os.path.join(self.claude, "nexus", "registry_of_projects.yaml")
        io.open(self.registro, "w", encoding="utf-8", newline="\n").write(REGISTRO_VACIO)
        self._antes = os.environ.get("NEXUS_CLAUDE_DIR")
        os.environ["NEXUS_CLAUDE_DIR"] = self.claude

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)
        shutil.rmtree(self.claude, ignore_errors=True)
        if self._antes is None:
            os.environ.pop("NEXUS_CLAUDE_DIR", None)
        else:
            os.environ["NEXUS_CLAUDE_DIR"] = self._antes

    def escribir(self, nombre, texto):
        io.open(os.path.join(self.nx, nombre), "w", encoding="utf-8").write(texto)

    def bitacora(self):
        return io.open(os.path.join(self.nx, "bitacora.md"), encoding="utf-8").read()


class TestFilaCalculada(Base):
    def test_B1_artefacto_valido_da_fila_cero_al_final_del_cuerpo(self):
        self.escribir("_state.yaml", estado(["inventory", "discover", "map"]))
        self.escribir("operational_map.yaml", CABECERA % "operational_map" + "commands: []\n")
        r = b.append(self.repo, "nexus-map", "done", "map-1", "1. QUE HICE?  Mapee\n2. COMO SE QUE ESTA BIEN?  ok")
        self.assertEqual(r["validador"]["fila"], "artifact_validates_mech  validar_artefacto.py -> 0 (1/1 artefactos)")
        self.assertEqual(r["validador"]["fallas"], [])
        cuerpo = self.bitacora().split("```")[1]
        self.assertTrue(cuerpo.rstrip().endswith("(1/1 artefactos)"), "la fila va al final, no desplaza las secciones 1 y 2")
        self.assertIsNone(r["anexada_tarde"], "map anexada con el pipeline en extract no es tarde")

    def test_B2_artefacto_roto_da_fila_uno_y_lo_nombra(self):
        self.escribir("_state.yaml", estado(["inventory", "discover", "map"]))
        self.escribir("operational_map.yaml", CABECERA % "operational_map" + "commands: [\n")
        r = b.append(self.repo, "nexus-map", "done", "map-1", "texto")
        self.assertIn("-> 1 (0/1 artefactos)", r["validador"]["fila"])
        self.assertEqual(len(r["validador"]["fallas"]), 1)
        self.assertIn("operational_map.yaml", r["validador"]["fallas"][0])
        self.assertIn("-> 1", self.bitacora(), "se escribe igual: la bitacora registra, no bloquea")

    def test_B3_sin_artefacto_lo_dice(self):
        self.escribir("_state.yaml", estado([]))
        r = b.append(self.repo, "nexus-audit", "done", "a-1", "texto")
        self.assertIn("sin artefacto en .nexus/", r["validador"]["fila"])

    def test_B4_skill_fuera_del_pipeline_no_lleva_fila(self):
        self.escribir("_state.yaml", estado([]))
        r = b.append(self.repo, "nexus-prepare", "done", "p-1", "cierre")
        self.assertIsNone(r["validador"]["fila"])
        self.assertNotIn("artifact_validates_mech", self.bitacora())


class TestTardio(Base):
    def test_B5_inventory_con_el_pipeline_en_registry_es_tarde(self):
        """El caso medido: las 7 entradas con `[ ]Registro` y la misma hora."""
        self.escribir("_state.yaml", estado(["inventory", "discover", "map", "extract", "audit"]))
        self.escribir("inventory.yaml", CABECERA % "inventory" + "files: []\n")
        r = b.append(self.repo, "nexus-inventory", "done", "i-1", "texto")
        self.assertIsNotNone(r["anexada_tarde"])
        self.assertIn("etapa 1 de 6", r["anexada_tarde"])
        texto = self.bitacora()
        self.assertIn("anexada_tarde:", texto)
        self.assertLess(texto.index("anexada_tarde:"), texto.index("```"), "fuera del bloque de codigo: el indexador no la toma por cuerpo")

    def test_B6_todo_hecho_y_skill_previa_tambien_es_tarde(self):
        self.escribir("_state.yaml", estado(b.ETAPAS))
        r = b.append(self.repo, "nexus-audit", "done", "a-1", "texto")
        self.assertIsNotNone(r["anexada_tarde"])

    def test_B7_a_tiempo_no_se_estampa(self):
        self.escribir("_state.yaml", estado(["inventory"]))
        r = b.append(self.repo, "nexus-inventory", "done", "i-1", "texto")
        self.assertIsNone(r["anexada_tarde"])
        self.assertNotIn("anexada_tarde", self.bitacora())


class TestAvance(Base):
    def test_V1_el_registro_dormido_no_deja_el_pipeline_a_medias(self):
        """El registro duerme por defecto: con las otras cinco hechas, el pipeline esta completo."""
        self.escribir("_state.yaml", estado(b.ETAPAS[:5]).replace(
            "  registry:\n    status: not_started", "  registry:\n    status: dormant"))
        r = b.avance(self.repo)
        self.assertEqual((r["hechas"], r["porcentaje"]), (6, 100), r["linea"])
        self.assertIn("[-]Registro", r["linea"])

    def test_V2_sin_auditoria_sigue_incompleto_aunque_el_registro_duerma(self):
        self.escribir("_state.yaml", estado(b.ETAPAS[:4]).replace(
            "  registry:\n    status: not_started", "  registry:\n    status: dormant"))
        r = b.avance(self.repo)
        self.assertEqual(r["actual"], 5, r["linea"])
        self.assertLess(r["porcentaje"], 100)


class TestAltaEnElRegistro(Base):
    """Anexar una Tarjeta deja el repo en el registro que lee NEXUS Desktop (2026-09-10: 13 de 37
    repos con pipeline completo nunca se registraron, y en una maquina nueva ninguno)."""

    def proyectos(self):
        import yaml
        return (yaml.safe_load(io.open(self.registro, encoding="utf-8")) or {}).get("projects") or []

    def test_A1_repo_nuevo_queda_registrado_sobre_el_registro_del_motor(self):
        self.escribir("_state.yaml", "project_id: banco_alta\npipeline:\n  inventory:\n    status: done\n")
        r = b.append(self.repo, "nexus-inventory", "done", "i-1", "texto")
        self.assertEqual(r["registro"].get("accion"), "alta", r["registro"])
        p = self.proyectos()
        self.assertEqual([x["project_id"] for x in p], ["banco_alta"])
        self.assertTrue(b._misma_ruta(p[0]["repo_root"], self.repo))

    def test_A2_la_segunda_tarjeta_no_toca_el_registro(self):
        self.escribir("_state.yaml", "project_id: banco_alta\n")
        b.append(self.repo, "nexus-inventory", "done", "i-1", "texto")
        antes = io.open(self.registro, encoding="utf-8").read()
        r = b.append(self.repo, "nexus-map", "done", "m-1", "texto")
        self.assertEqual(r["registro"].get("accion"), "ya_registrado")
        self.assertEqual(io.open(self.registro, encoding="utf-8").read(), antes)

    def test_A3_un_clon_no_mueve_al_proyecto_registrado(self):
        principal = tempfile.mkdtemp(prefix="nexus_principal_")
        try:
            os.makedirs(os.path.join(principal, ".nexus"))
            import registry
            registry.alta(self.registro, "adv", principal.replace("\\", "/"), {})
            self.escribir("_state.yaml", "project_id: adv\n")
            r = b.append(self.repo, "nexus-map", "done", "m-1", "texto")
            self.assertEqual(r["registro"].get("accion"), "clon_no_registrado", r["registro"])
            self.assertTrue(b._misma_ruta(self.proyectos()[0]["repo_root"], principal))
        finally:
            shutil.rmtree(principal, ignore_errors=True)

    def test_A4_una_ruta_que_ya_no_existe_se_corrige(self):
        import registry
        registry.alta(self.registro, "movido", "C:/no/existe/ya", {})
        self.escribir("_state.yaml", "project_id: movido\n")
        r = b.append(self.repo, "nexus-map", "done", "m-1", "texto")
        self.assertEqual(r["registro"].get("accion"), "ruta_actualizada", r["registro"])
        self.assertTrue(b._misma_ruta(self.proyectos()[0]["repo_root"], self.repo))

    def test_A5_sin_state_ni_inventario_no_se_registra(self):
        r = b.append(self.repo, "nexus-map", "done", "m-1", "texto")
        self.assertTrue(r["ok"], "la bitacora se escribe igual")
        self.assertFalse(r["registro"]["ok"])
        self.assertEqual(self.proyectos(), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
