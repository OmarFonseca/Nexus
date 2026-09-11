#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_registry.py — el alta en el registry no reescribe el archivo: los comentarios sobreviven.

T-29, medido dos veces (2026-09-04 eshop, 2026-09-06 _falsacion_petclinic): 11 comentarios -> 0
al dar de alta un proyecto.

USO
  python nexus/tools/tests/test_registry.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import registry as r  # noqa: E402

REGISTRY = """schema_version: 1
artifact_type: registry_of_projects
nexus_core_version: 1.1.0
last_updated: 2026-08-29T00:00:00Z
projects:
  - project_id: uno
    repo_root: "C:/repos/uno"
    registered_at: "2026-07-08"
    project_mode: maintenance          # transicionado desde bootstrap (eje B)
    # este comentario explica por que el duplicado se absorbio aqui
    note: "clon de agents-template"
  - project_id: dos
    repo_root: "C:/repos/dos"
    registered_at: "2026-08-13"
    last_nexus_action: audit
"""


class TestAlta(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nexus_registry_")
        self.ruta = os.path.join(self.dir, "registry_of_projects.yaml")
        io.open(self.ruta, "w", encoding="utf-8", newline="\n").write(REGISTRY)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def leer(self):
        return io.open(self.ruta, encoding="utf-8").read()

    def test_R1_alta_anexa_y_conserva_comentarios(self):
        res = r.alta(self.ruta, "tres", "C:/repos/tres", {"project_mode": "bootstrap", "note": "banco ajeno, sin push"})
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["cambios"], ["alta"])
        t = self.leer()
        self.assertEqual(r.comentarios(t), r.comentarios(REGISTRY), "los 2 comentarios siguen")
        self.assertIn("  - project_id: tres\n    repo_root: C:/repos/tres\n", t)
        self.assertIn('    note: "banco ajeno, sin push"', t)
        self.assertLess(t.index("project_id: dos"), t.index("project_id: tres"), "va al final de la lista")
        for l in REGISTRY.splitlines()[5:]:
            self.assertIn(l, t, "ninguna linea previa cambio")

    def test_R2_actualiza_solo_su_bloque_y_respeta_comentario_de_linea(self):
        res = r.alta(self.ruta, "uno", None, {"project_mode": "bootstrap", "last_nexus_action": "map"})
        self.assertTrue(res["ok"], res)
        t = self.leer()
        self.assertIn("    project_mode: bootstrap          # transicionado desde bootstrap (eje B)", t)
        self.assertIn("    last_nexus_action: map", t)
        self.assertIn('    repo_root: "C:/repos/dos"', t, "el bloque de `dos` no se toca")
        self.assertEqual(t.count("project_id:"), 2)
        self.assertEqual(r.comentarios(t), r.comentarios(REGISTRY))

    def test_R3_no_escribe_si_el_resultado_no_valida(self):
        io.open(self.ruta, "w", encoding="utf-8").write("projects:\n  - project_id: uno\n")
        res = r.alta(self.ruta, "dos", "C:/x", {})
        self.assertFalse(res["ok"])
        self.assertFalse(os.path.exists(self.ruta + ".tmp"))

    def test_R5_alta_sobre_el_registro_vacio_que_escribe_el_motor(self):
        """La instalacion nueva deja `projects: []` (engine.py#REGISTRY_VACIO). Anexar el bloque
        debajo daba YAML invalido y el alta se negaba a escribir: en una maquina recien
        instalada NINGUN proyecto quedaba registrado y NEXUS Desktop mostraba 0 (2026-09-10)."""
        io.open(self.ruta, "w", encoding="utf-8", newline="\n").write(
            "schema_version: 1\nartifact_type: registry_of_projects\n"
            "last_updated: 2026-09-10T00:00:00Z\nprojects: []\n")
        res = r.alta(self.ruta, "primero", "C:/Users/lider/repo", {})
        self.assertTrue(res["ok"], res)
        import yaml
        datos = yaml.safe_load(self.leer())
        self.assertEqual([p["project_id"] for p in datos["projects"]], ["primero"])
        self.assertEqual(r.alta(self.ruta, "segundo", "C:/Users/lider/otro", {})["ok"], True)
        self.assertEqual(len(yaml.safe_load(self.leer())["projects"]), 2)

    def test_R4_idempotente_en_los_datos(self):
        r.alta(self.ruta, "tres", "C:/repos/tres", {"project_mode": "bootstrap"})
        a = self.leer()
        r.alta(self.ruta, "tres", "C:/repos/tres", {"project_mode": "bootstrap"})
        b = self.leer()
        quitar = lambda s: "\n".join(l for l in s.splitlines() if not l.startswith("last_updated:") and "last_seen" not in l)
        self.assertEqual(quitar(a), quitar(b))
        self.assertEqual(b.count("project_id: tres"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
