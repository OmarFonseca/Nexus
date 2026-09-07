#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_inventario_delta.py — el delta produce EXACTAMENTE el mismo inventario que uno completo.

Es el criterio que P1.1 puso antes de escribir una linea: si el delta y el completo difieren en
UNA entrada, el delta esta mal, y hay que saberlo antes de confiar en el. Un inventario a medias
que se cree completo es peor que no tener inventario: nadie lo revisa porque parece sano.

USO
  python nexus/tools/tests/test_inventario_delta.py
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import ancla as _ancla  # noqa: E402
import inventario_delta as delta  # noqa: E402


def entrada(repo, rel, kind="file"):
    """Una entrada de `files[]` como la escribiria INVENTORY, con su hash real."""
    return {"path": rel, "kind": kind, "classification_confidence": "high",
            "detection_rule": "generic:extension", "language": "python",
            "content_hash": _ancla._sha_archivo(os.path.join(repo, rel.replace("/", os.sep))),
            "size_lines": 1, "binary": False, "generated": False, "secrets_detected": 0}


def inventario_completo(repo):
    """Lo que produciria una corrida completa: una entrada por archivo del scope."""
    rels = _ancla.archivos_en_scope(repo)
    files = [entrada(repo, r, "handler" if r.endswith(".py") else "file") for r in rels]
    por_kind = {}
    for e in files:
        por_kind[e["kind"]] = por_kind.get(e["kind"], 0) + 1
    return {"schema_version": 1, "artifact_type": "inventory",
            "repo_hash_at_update": _ancla.ancla(repo)["hash"],
            "stack_profiles_applied": ["python"],
            "totals": {"files": len(files), "by_kind": por_kind,
                       "structural_units": por_kind.get("handler", 0)},
            "files": files}


def escribir(repo, inv):
    os.makedirs(os.path.join(repo, ".nexus"), exist_ok=True)
    with io.open(os.path.join(repo, ".nexus", "inventory.yaml"), "w",
                 encoding="utf-8", newline="\n") as fh:
        yaml.safe_dump(inv, fh, allow_unicode=True, sort_keys=False)


class TestDelta(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="delta_")
        self.repo = os.path.join(self.base, "proyecto")
        os.makedirs(os.path.join(self.repo, "src"))
        for rel, txt in (("src/a.py", "def a(): pass\n"),
                         ("src/b.py", "def b(): pass\n"),
                         ("README.md", "hola\n")):
            io.open(os.path.join(self.repo, *rel.split("/")), "w", encoding="utf-8").write(txt)
        escribir(self.repo, inventario_completo(self.repo))

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def _fusionar(self, rutas):
        """Simula que INVENTORY reclasifico esas rutas y las devuelve."""
        entradas = [entrada(self.repo, r, "handler" if r.endswith(".py") else "file")
                    for r in rutas]
        j = os.path.join(self.base, "entradas.json")
        io.open(j, "w", encoding="utf-8").write(json.dumps(entradas))
        return delta.fusionar(self.repo, j)

    def test_sin_cambios_no_hay_nada_que_reclasificar(self):
        p = delta.plan(self.repo)
        self.assertTrue(p["ok"], p.get("motivo"))
        self.assertEqual(p["reclasificar"], [])
        self.assertEqual(len(p["conservados"]), 3)

    def test_el_delta_da_lo_MISMO_que_una_corrida_completa(self):
        """El criterio central: tras tocar, agregar y borrar, delta == completo."""
        io.open(os.path.join(self.repo, "src", "a.py"), "a", encoding="utf-8").write("# cambio\n")
        io.open(os.path.join(self.repo, "src", "c.py"), "w", encoding="utf-8").write("def c(): pass\n")
        os.remove(os.path.join(self.repo, "README.md"))

        p = delta.plan(self.repo)
        self.assertEqual(sorted(p["reclasificar"]), ["src/a.py", "src/c.py"])
        self.assertEqual(p["borrados"], ["README.md"])
        self.assertEqual(p["conservados"], ["src/b.py"])

        r = self._fusionar(p["reclasificar"])
        self.assertTrue(r["ok"], r.get("motivo"))

        con_delta = yaml.safe_load(io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"),
                                           encoding="utf-8").read())
        completo = inventario_completo(self.repo)
        self.assertEqual(con_delta["files"], completo["files"],
                         "el delta NO produjo el mismo files[] que una corrida completa")
        self.assertEqual(con_delta["totals"]["files"], completo["totals"]["files"])
        self.assertEqual(con_delta["totals"]["by_kind"], completo["totals"]["by_kind"])
        self.assertEqual(con_delta["totals"]["structural_units"], completo["totals"]["structural_units"])

    def test_el_borrado_desaparece_del_inventario(self):
        os.remove(os.path.join(self.repo, "src", "b.py"))
        r = self._fusionar(delta.plan(self.repo)["reclasificar"])
        self.assertTrue(r["ok"], r.get("motivo"))
        inv = yaml.safe_load(io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"),
                                     encoding="utf-8").read())
        self.assertNotIn("src/b.py", [e["path"] for e in inv["files"]])

    def test_el_gate_pasa_cuando_coinciden(self):
        self.assertTrue(delta.verificar(self.repo)["ok"])

    def test_FALSACION_el_gate_atrapa_un_inventario_desfasado(self):
        """Si el delta se saltara un archivo, el gate tiene que decirlo."""
        io.open(os.path.join(self.repo, "src", "colado.py"), "w", encoding="utf-8").write("x = 1\n")
        v = delta.verificar(self.repo)
        self.assertFalse(v["ok"], "el gate no vio un archivo que el inventario no tiene")
        self.assertIn("src/colado.py", v["faltan_en_inventario"])
        self.assertIn("completo", v["motivo"])

    def test_FALSACION_el_gate_atrapa_una_entrada_fantasma(self):
        inv = yaml.safe_load(io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"),
                                     encoding="utf-8").read())
        inv["files"].append({"path": "src/no_existe.py", "kind": "file", "content_hash": "0" * 64})
        escribir(self.repo, inv)
        v = delta.verificar(self.repo)
        self.assertFalse(v["ok"])
        self.assertIn("src/no_existe.py", v["sobran_en_inventario"])

    def test_sin_content_hash_pide_corrida_completa(self):
        """Un inventario viejo no tiene con que comparar: se dice, no se adivina."""
        inv = yaml.safe_load(io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"),
                                     encoding="utf-8").read())
        for e in inv["files"]:
            e.pop("content_hash", None)
        escribir(self.repo, inv)
        p = delta.plan(self.repo)
        self.assertFalse(p["ok"])
        self.assertIn("completo", p["motivo"])

    def test_faltan_entradas_no_escribe_a_medias(self):
        """Fusionar sin las entradas de todo lo que cambio dejaria un inventario mentiroso."""
        io.open(os.path.join(self.repo, "src", "a.py"), "a", encoding="utf-8").write("# x\n")
        io.open(os.path.join(self.repo, "src", "d.py"), "w", encoding="utf-8").write("def d(): pass\n")
        antes = io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"), encoding="utf-8").read()
        r = self._fusionar(["src/a.py"])          # falta d.py a proposito
        self.assertFalse(r["ok"])
        self.assertIn("src/d.py", r["faltan"])
        despues = io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"), encoding="utf-8").read()
        self.assertEqual(antes, despues, "escribio un inventario incompleto")

    def test_un_perfil_distinto_invalida_el_delta(self):
        inv = yaml.safe_load(io.open(os.path.join(self.repo, ".nexus", "inventory.yaml"),
                                     encoding="utf-8").read())
        self.assertTrue(delta.perfiles_cambiaron(inv, ["python", "sql"]),
                        "un perfil nuevo puede reclasificar un archivo que nadie toco")
        self.assertFalse(delta.perfiles_cambiaron(inv, ["python"]))


if __name__ == "__main__":
    r = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestLoader().loadTestsFromModule(sys.modules[__name__]))
    sys.exit(0 if r.wasSuccessful() else 1)
