#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_indice_consulta.py — pruebas de indice_consulta.py contra un indice de fixture.

Incluye una FALSACION deliberada (T8): se rompe el fixture a proposito y se comprueba que el tool
reporta el error en JSON en vez de reventar con un stack trace. Un check que nunca vio un rojo no
prueba nada (leccion registrada en el framework: "0 FALLA no prueba nada sin fallo previo").

USO
  python nexus/tools/tests/test_indice_consulta.py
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
TOOL = os.path.join(TOOLS, "indice_consulta.py")
sys.path.insert(0, AQUI)
sys.path.insert(0, TOOLS)
import fixture_indice  # noqa: E402
import indice_consulta  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raiz = tempfile.mkdtemp(prefix="nexus_indice_")
        cls.ruta = fixture_indice.construir(cls.raiz)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.raiz, ignore_errors=True)

    def correr(self, *args, raiz=None):
        env = dict(os.environ, NEXUS_CLAUDE_DIR=raiz or self.raiz, PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, TOOL, *args], capture_output=True, text=True,
                           encoding="utf-8", env=env)
        try:
            datos = json.loads(p.stdout)
        except json.JSONDecodeError:
            self.fail("la salida no es JSON valido.\nstdout: %s\nstderr: %s"
                      % (p.stdout[:400], p.stderr[:400]))
        return datos, p.returncode, p.stderr


class TestConsultas(Base):
    def test_T1_proyectos(self):
        d, rc, _ = self.correr("--proyectos")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 2)
        ids = sorted(p["project_id"] for p in d["proyectos"])
        self.assertEqual(ids, ["almacen", "asistente"])
        alm = next(p for p in d["proyectos"] if p["project_id"] == "almacen")
        self.assertEqual(alm["perfiles"], ["python-fastapi", "sql"])
        self.assertEqual(alm["commits_adelante"], 0)

    def test_T2_buscar_cruza_proyectos(self):
        """El caso que motiva CORE 12.5: la misma capacidad en dos proyectos distintos."""
        d, rc, _ = self.correr("--buscar", "normaliza texto")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(len(d["proyectos"]), 2,
                                "deberia encontrar la capacidad en 2 proyectos: %s" % d["resultados"])
        self.assertIn("almacen", d["proyectos"])
        self.assertIn("asistente", d["proyectos"])
        for r in d["resultados"]:
            self.assertIn("repo_hash_indexado", r, "cada resultado lleva su ancla")

    def test_T2c_buscar_dice_clases_y_quien_no_tiene_datos(self):
        """Q30 (2026-09-05): 54 coincidencias, ninguna `dato`, y la sesion reintento 4 veces.
        La salida tiene que decir que clases hay por proyecto y que proyecto no tiene datos."""
        d, rc, _ = self.correr("--buscar", "normaliza texto")
        self.assertEqual(rc, 0)
        self.assertIn("clases", d)
        for pid in d["proyectos"]:
            self.assertIn(pid, d["clases"])
            self.assertEqual(sum(d["clases"][pid].values()), d["proyectos"][pid])
        con = sqlite3.connect(self.ruta)
        con_datos = {r[0] for r in con.execute("SELECT DISTINCT project_id FROM datos")}
        con.close()
        esperado = sorted(p for p in d["proyectos"] if p not in con_datos)
        self.assertEqual(d.get("sin_datos_modelados", []), esperado)
        if esperado:
            self.assertIn("ir al codigo", d["aviso_datos"])

    def test_T3_excepto_excluye(self):
        d, _, _ = self.correr("--buscar", "normaliza texto", "--excepto", "almacen")
        self.assertTrue(d["ok"])
        self.assertNotIn("almacen", d["proyectos"])
        self.assertIn("asistente", d["proyectos"])

    def test_T4_clase_filtra(self):
        d, _, _ = self.correr("--buscar", "normaliza", "--clase", "regla")
        self.assertTrue(d["ok"])
        self.assertTrue(d["resultados"], "hay al menos una regla que menciona normalizar")
        for r in d["resultados"]:
            self.assertEqual(r["clase"], "regla")

    def test_T5_tabla(self):
        d, rc, _ = self.correr("--tabla", "almacen", "DATA:dwh.dim_anio_vehiculo")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["unidad"]["scd2"], 1)
        self.assertEqual(len(d["escrita_por"]), 1)
        self.assertEqual(len(d["flujos"]), 1)
        self.assertEqual(len(d["reglas"]), 2)

    def test_T6_vigencia(self):
        d, _, _ = self.correr("--vigencia", "asistente")
        self.assertTrue(d["ok"])
        self.assertEqual(d["proyecto"]["commits_adelante"], 11)
        self.assertEqual(d["proyecto"]["unidades_en_duda"], 1)
        self.assertFalse(d["proyecto"]["al_dia"])
        self.assertEqual(len(d["drift_abierto"]), 1)

    def test_T7_huecos(self):
        """v12: lo que bloquea, despues lo que falta para terminar, al final la profundidad por n;
        y cada uno con su comando, que es lo que la sesion le dice al usuario."""
        d, _, _ = self.correr("--huecos", "almacen")
        self.assertTrue(d["ok"])
        self.assertEqual(d["n"], 4)
        self.assertEqual([h["tipo"] for h in d["huecos"]],
                         ["artefacto_ilegible", "reconciliacion_pendiente", "familia_sin_perfil",
                          "unidades_sin_modelar"])
        self.assertEqual(d["siguiente"], "/nexus-audit")
        self.assertEqual((d["bloquean"], d["para_terminar"]), (1, 1))

    def test_T9_sin_indice(self):
        vacio = tempfile.mkdtemp(prefix="nexus_vacio_")
        try:
            d, rc, err = self.correr("--proyectos", raiz=vacio)
            self.assertFalse(d["ok"])
            self.assertEqual(d["error"], "sin indice")
            self.assertIn("camino", d, "un error sin salida deja a la persona sin que hacer")
            self.assertEqual(rc, 2)
            self.assertEqual(err.strip(), "", "no debe reventar con stack trace")
        finally:
            shutil.rmtree(vacio, ignore_errors=True)

    def test_T11_impacto(self):
        d, rc, _ = self.correr("--impacto", "almacen", "DATA:dwh.dim_anio_vehiculo")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n_depende_de"], 1)
        self.assertEqual(d["depende_de"][0]["id"], "DATA:stg.cat_vehiculo")
        self.assertEqual(d["n_impacta_a"], 1)
        self.assertEqual(d["impacta_a"][0]["id"], "DATA:dwh.hec_emergencia")
        self.assertEqual(d["impacta_a"][0]["tipo"], "fk")

    def test_T11b_impacto_sin_aristas(self):
        d, rc, _ = self.correr("--impacto", "almacen", "DATA:no_existe")
        self.assertTrue(d["ok"], "una unidad sin aristas no es un error, es un hueco declarado")
        self.assertEqual(rc, 0)
        self.assertEqual(d["n_depende_de"], 0)
        self.assertEqual(d["n_impacta_a"], 0)
        self.assertIn("aviso", d)

    def test_T11b_designs_lista_y_filtra_abiertos(self):
        """v11: los diseños del proyecto, y `--abiertos` deja solo los que no llegaron a aprobado."""
        d, rc, _ = self.correr("--designs", "almacen")
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 2)
        self.assertEqual({x["formato"] for x in d["designs"]}, {"front-matter", "viejo"})
        d, _, _ = self.correr("--designs", "almacen", "--abiertos")
        self.assertEqual([x["estado"] for x in d["designs"]], ["borrador"])
        d, _, _ = self.correr("--designs", "sin_tal_proyecto")
        self.assertEqual(d["n"], 0)
        self.assertIn("aviso", d)

    def test_T12_bugs_agrupa_por_familia(self):
        """El objetivo 3 del architect: '¿ya resolvimos algo parecido?' se responde por familia."""
        d, rc, _ = self.correr("--bugs", "almacen")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 2)
        self.assertIn("carga-sin-clave", d["familias"])
        self.assertEqual(len(d["familias"]["carga-sin-clave"]), 2,
                         "dos defectos distintos con la misma causa tienen que quedar juntos")

    def test_T12b_familia_encuentra_el_ya_resuelto(self):
        d, _, _ = self.correr("--bugs", "almacen", "--familia", "carga-sin")
        self.assertEqual(d["n"], 2)
        cerrado = [b for b in d["bugs"] if b["estado"] == "cerrado"]
        self.assertEqual(len(cerrado), 1)
        self.assertTrue(cerrado[0]["fix_sha"], "el ya resuelto trae su fix: es lo que se va a mirar")

    def test_T12d_familia_que_no_existe_devuelve_cero(self):
        """Sin este caso el filtro puede estar roto y no notarse.

        Falsado el 2026-09-04: con `--familia` ignorando su argumento, T12b seguia en verde
        porque los dos bugs del fixture son de la misma familia y el filtro devolvia lo mismo
        que sin filtrar. Un filtro solo se prueba con algo que TIENE que quedar afuera.
        """
        d, rc, _ = self.correr("--bugs", "almacen", "--familia", "familia-inexistente-xyz")
        self.assertTrue(d["ok"], "no encontrar nada no es un error")
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 0)
        self.assertIn("aviso", d)

    def test_T12c_abiertos_filtra(self):
        d, _, _ = self.correr("--bugs", "almacen", "--abiertos")
        self.assertEqual(d["n"], 1)
        self.assertEqual(d["bugs"][0]["estado"], "diagnosticado")

    def test_T13_clase_bug_en_buscar(self):
        """Los bugs ya estaban indexados; --clase no los admitia (fase B, 2026-09-04)."""
        d, _, _ = self.correr("--buscar", "duplica filas", "--clase", "bug")
        self.assertTrue(d["ok"])
        self.assertTrue(d["resultados"], "el bug del fixture tiene que aparecer")
        for r in d["resultados"]:
            self.assertEqual(r["clase"], "bug")

    def test_T14_decisiones(self):
        """Objetivo 3: 'decisiones con su porque'. Ya se escribian y no las leia nadie."""
        d, rc, _ = self.correr("--decisiones", "almacen")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 2)
        self.assertEqual(d["decisiones"][0]["decision_id"], "DEC-002", "la mas reciente primero")
        self.assertTrue(d["decisiones"][0]["detalle"], "sin el detalle, la decision no explica nada")
        self.assertEqual(d["decisiones"][0]["quien"], "architect")

    def test_T14b_proyecto_sin_decisiones(self):
        d, rc, _ = self.correr("--decisiones", "asistente")
        self.assertTrue(d["ok"], "no haber decidido nada todavia no es un error")
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 0)
        self.assertIn("aviso", d)

    def test_T15_clase_decision_en_buscar(self):
        d, _, _ = self.correr("--buscar", "caminos hipotesis", "--clase", "decision")
        self.assertTrue(d["ok"])
        self.assertTrue(d["resultados"], "la decision del mapa tiene que encontrarse por texto")
        for r in d["resultados"]:
            self.assertEqual(r["clase"], "decision")

    def test_T16_simbolo(self):
        """Objetivo 1: 'que funciones y clases contiene', para cualquier lenguaje."""
        d, rc, _ = self.correr("--simbolo", "almacen", "EtlJobService")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 2, "la clase y su metodo")
        self.assertEqual(d["simbolos"][0]["nombre"], "EtlJobService",
                         "la coincidencia exacta va primero")
        self.assertTrue(d["simbolos"][0]["file"], "sin archivo:linea no sirve como pista")

    def test_T16b_simbolo_que_no_existe(self):
        d, rc, _ = self.correr("--simbolo", "almacen", "no_existe_este_simbolo")
        self.assertTrue(d["ok"], "no encontrarlo no es un error")
        self.assertEqual(rc, 0)
        self.assertEqual(d["n"], 0)
        self.assertIn("aviso", d)

    def test_T17_usos(self):
        """Objetivo 2: 'tocar aqui, que se rompe alla. Que tests cubren esto.'"""
        d, rc, _ = self.correr("--usos", "almacen", "submit")
        self.assertTrue(d["ok"])
        self.assertEqual(rc, 0)
        self.assertEqual(d["n_lo_usan"], 1)
        self.assertEqual(d["lo_usan"][0]["origen"], "run_etl")
        self.assertEqual(d["lo_usan"][0]["confianza"], "INFERIDA",
                         "una llamada resuelta por nombre no puede decir EXPLICITA")
        self.assertEqual(d["n_tests"], 1, "el test que lo ejercita va aparte de los llamadores")
        self.assertEqual(d["tests_que_lo_cubren"][0]["origen"], "test_submit_ok")

    def test_T17b_sin_tests_lo_dice(self):
        """Un simbolo sin cobertura tiene que decirlo, no callarlo."""
        d, _, _ = self.correr("--usos", "almacen", "EtlJobService")
        self.assertTrue(d["ok"])
        self.assertEqual(d["n_tests"], 0)
        self.assertIn("aviso_tests", d)

    def test_T10_normaliza(self):
        self.assertEqual(indice_consulta.normaliza("fn_normaliza_texto"), "fn normaliza texto")
        self.assertEqual(indice_consulta.normaliza("normalizarTexto"), "normalizar texto")
        self.assertEqual(indice_consulta.normaliza("Auditoría"), "auditoria")
        self.assertEqual(indice_consulta.normaliza(""), "")


class TestFalsacion(Base):
    """T8 — el fixture roto a proposito: sin esto, el verde de arriba no prueba nada."""

    def test_T8_columna_faltante_se_reporta_no_revienta(self):
        roto = tempfile.mkdtemp(prefix="nexus_roto_")
        try:
            fixture_indice.construir(roto)
            ruta = os.path.join(roto, "nexus", ".indice", "indice.sqlite")
            con = sqlite3.connect(ruta)
            con.execute("ALTER TABLE proyectos DROP COLUMN identidad")
            con.commit()
            con.close()

            d, rc, err = self.correr("--proyectos", raiz=roto)
            self.assertFalse(d["ok"], "con una columna del contrato ausente NO puede decir ok")
            self.assertEqual(d["error"], "consulta fallida")
            self.assertIn("identidad", d["detalle"])
            self.assertEqual(rc, 1)
            self.assertEqual(err.strip(), "", "el fallo se reporta en JSON, no como stack trace")
        finally:
            shutil.rmtree(roto, ignore_errors=True)

    def test_T8b_version_de_esquema_distinta(self):
        viejo = tempfile.mkdtemp(prefix="nexus_viejo_")
        try:
            fixture_indice.construir(viejo)
            ruta = os.path.join(viejo, "nexus", ".indice", "indice.sqlite")
            con = sqlite3.connect(ruta)
            con.execute("UPDATE meta SET valor = '99' WHERE clave = 'schema_version'")
            con.commit()
            con.close()

            d, rc, _ = self.correr("--proyectos", raiz=viejo)
            self.assertFalse(d["ok"])
            self.assertEqual(d["error"], "version de esquema distinta")
            self.assertEqual(rc, 2)
        finally:
            shutil.rmtree(viejo, ignore_errors=True)


class TestHallazgos(Base):
    def test_T27_hallazgos_ordenados_por_gravedad(self):
        """VER-spring_petclinic-004: la tabla estaba indexada y nadie podia preguntarle."""
        d, rc, _ = self.correr("--hallazgos", "almacen")
        self.assertTrue(d["ok"]); self.assertEqual(rc, 0)
        self.assertEqual([h["hallazgo_id"] for h in d["hallazgos"]], ["AF-001", "AF-002"],
                         "el fixture los inserta al reves: la salida ordena por severidad")
        self.assertEqual(d["hallazgos"][0]["file"], "src/api/validar.py")
        self.assertEqual(d["hallazgos"][0]["line"], 51)
        self.assertEqual(d["por_severidad"], {"important": 1, "informational": 1})

    def test_T28_hallazgos_filtra_por_severidad_y_fuente(self):
        d, _, _ = self.correr("--hallazgos", "almacen", "--severidad", "important")
        self.assertEqual(d["n"], 1)
        d, _, _ = self.correr("--hallazgos", "asistente", "--fuente", "audit")
        self.assertEqual(d["n"], 0)
        self.assertIn("aviso", d, "cero resultados se explica, no se devuelve vacio y ya")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
