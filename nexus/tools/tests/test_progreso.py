#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_progreso.py — el nivel TAREA saca su avance de los estados que el plan ya escribe,
un [~] sale del denominador, un paso puede traer su comando, y un archivo sin pasos NO es
un plan al 0%.

Iniciativa `status-siempre` (2026-09-08), checkpoint S1.4. Lo que estas pruebas fijan y por
que: el 97% de los planes es nivel TAREA y hasta hoy no producia status; el riesgo al
agregarlo es dar un numero que parezca medido cuando son casillas tachadas a mano.

USO
  python nexus/tools/tests/test_progreso.py
"""
import io
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import progreso  # noqa: E402


def plan_tmp(texto):
    fd, ruta = tempfile.mkstemp(suffix=".md", prefix="_plan-prueba-")
    os.close(fd)
    io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto)
    return ruta


class NivelTarea(unittest.TestCase):
    def setUp(self):
        self.rutas = []

    def tearDown(self):
        for r in self.rutas:
            try:
                os.unlink(r)
            except OSError:
                pass

    def _calc(self, texto):
        r = plan_tmp(texto)
        self.rutas.append(r)
        plan, err = progreso.leer_plan_tarea(r)
        self.assertIsNone(err, "no leyo el plan: %s" % err)
        return progreso.calcular_tarea(plan, progreso.HOME, "prueba")

    def test_cuenta_los_cinco_estados(self):
        d = self._calc("# P\n- [x] uno\n- [>] dos\n- [ ] tres\n- [~] cuatro\n- [+] cinco\n")
        self.assertEqual(d["total"], 5)
        self.assertEqual((d["hechos"], d["en_curso"], d["pendientes"]), (1, 1, 1))
        self.assertEqual((d["descartados"], d["agregados"]), (1, 1))

    def test_descartado_sale_del_denominador(self):
        """Un [~] no es trabajo pendiente ni hecho: dejarlo abajo hunde el numero
        para siempre por algo que se decidio no hacer."""
        d = self._calc("# P\n- [x] uno\n- [x] dos\n- [~] tres\n")
        self.assertEqual(d["pct"], 100)

    def test_en_curso_no_cuenta_como_hecho(self):
        d = self._calc("# P\n- [x] uno\n- [>] dos\n")
        self.assertEqual(d["pct"], 50)

    def test_sin_comandos_lo_declara_en_la_linea(self):
        """El numero tiene que decir de que esta hecho, o un 100% de casillas se lee
        igual que un 100% de verificadores en verde."""
        d = self._calc("# P\n- [x] uno\n")
        linea = progreso.linea_tarea(d)
        self.assertIn("pasos tachados", linea)
        self.assertIn("sin verificadores", linea)
        self.assertEqual(d["con_comando"], 0)

    def test_comando_inline_se_ejecuta(self):
        d = self._calc("# P\n- [x] uno - verificar: `echo OK`\n- [x] dos\n")
        self.assertEqual(d["con_comando"], 1)
        self.assertEqual(d["comandos_pasan"], 1)
        self.assertIn("verificadores 1/1", progreso.linea_tarea(d))

    def test_comando_que_falla_no_suma(self):
        d = self._calc("# P\n- [x] uno - verificar: `exit 1`\n")
        self.assertEqual(d["comandos_pasan"], 0)
        self.assertEqual(d["verificados"][0]["estado"], "FALLA")

    def test_rc_cero_sin_salida_no_afirma(self):
        """Misma regla que los checkpoints: un comando que devuelve 0 y no imprime
        nada no prueba nada. Es NO_VERIFICABLE, no PASA."""
        d = self._calc("# P\n- [x] uno - verificar: `exit 0`\n")
        self.assertEqual(d["verificados"][0]["estado"], "NO_VERIFICABLE")
        self.assertEqual(d["comandos_pasan"], 0)

    def test_archivo_sin_pasos_no_es_un_plan_al_cero(self):
        r = plan_tmp("# Solo prosa\n\nNingun paso aca.\n")
        self.rutas.append(r)
        plan, err = progreso.leer_plan_tarea(r)
        self.assertIsNone(plan)
        self.assertEqual(err, "sin pasos")

    def test_plan_inexistente(self):
        plan, err = progreso.leer_plan_tarea(os.path.join(AQUI, "no-existe-jamas.md"))
        self.assertIsNone(plan)
        self.assertEqual(err, "no existe")


class NoRompeIniciativa(unittest.TestCase):
    def test_el_fixture_de_iniciativa_sigue_leyendose_por_front_matter(self):
        fx = os.path.join(os.path.dirname(AQUI), "fixtures", "progreso", "plan-banco.md")
        if not os.path.isfile(fx):
            self.skipTest("fixture ausente")
        plan, err = progreso.leer_plan(fx)
        self.assertIsNone(err)
        self.assertIn("stages", plan)


class CwdDelPlan(unittest.TestCase):
    """Los comandos inline corren en el repo DEL PLAN, no en ~/.claude.

    Defecto encontrado el 2026-09-08 al medir un plan de otro proyecto: todos sus
    verificadores salian NO_VERIFICABLE porque se ejecutaban en el repo equivocado.
    """

    def test_comando_corre_en_el_repo_del_plan(self):
        repo = tempfile.mkdtemp(prefix="repo-plan-")
        try:
            os.makedirs(os.path.join(repo, ".nexus"))
            io.open(os.path.join(repo, "marca.txt"), "w", encoding="utf-8").write("x")
            ruta = os.path.join(repo, ".nexus", "_plan-x.md")
            io.open(ruta, "w", encoding="utf-8", newline="\n").write(
                "# P\n- [x] uno - verificar: `cat marca.txt`\n")
            plan, err = progreso.leer_plan_tarea(ruta)
            self.assertIsNone(err)
            base = os.path.dirname(os.path.abspath(ruta))
            cwd = os.path.dirname(base) if os.path.basename(base) == ".nexus" else base
            d = progreso.calcular_tarea(plan, cwd, "x")
            self.assertEqual(d["comandos_pasan"], 1, d["verificados"])
        finally:
            shutil.rmtree(repo, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
