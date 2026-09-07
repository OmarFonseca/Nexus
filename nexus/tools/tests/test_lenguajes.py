#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_lenguajes.py — la distribucion de lenguajes sale de una tabla y no de un juicio.

Nace del defecto D1, medido el 2026-09-07 sobre los 23 inventarios de esta maquina:
`language_distribution` lo redactaba el modelo en cada corrida de INVENTORY y salia con una
forma distinta por proyecto — microdemo por nombre de lenguaje, eshop por extension
(`cs: .55, cshtml: .10`), jaffle `{sql: .14, other: .86}` porque contaba los PNG de la
documentacion, y react_rw **`{other: 1.0}` teniendo 38 archivos JavaScript**. La ficha del
proyecto de la app iba a mostrar "sin lenguaje" en un repo React entero.

El caso de react_rw es el test de regresion: si vuelve a dar `otro`, la tabla se rompio.

USO
  python nexus/tools/tests/test_lenguajes.py
  python nexus/tools/tests/test_lenguajes.py --vivo    # ademas, contra los inventarios reales
"""
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import lenguajes  # noqa: E402

# Los 45 archivos de react-redux-realworld-example-app, con la forma exacta de su inventario.
REACT_RW = (["src/components/App.js", "src/components/Header.js", "src/agent.js",
             "src/index.js", "src/store.js", "src/reducer.js"] +
            ["src/components/c%d.js" % i for i in range(32)] +
            ["README.md", "CONTRIBUTING.md", ".gitignore", "package.json",
             "public/favicon.ico", "public/logo.png", "public/index.html"])

# jaffle_shop_duckdb: 5 modelos SQL, 3 seeds CSV, la documentacion y un script.
JAFFLE = (["models/staging/stg_customers.sql", "models/staging/stg_orders.sql",
           "models/staging/stg_payments.sql", "models/customers.sql", "models/orders.sql"] +
          ["seeds/raw_customers.csv", "seeds/raw_orders.csv", "seeds/raw_payments.csv"] +
          ["dbt_project.yml", "profiles.yml", "README.md", "etc/dbdiagram.png"])

# eShopOnWeb: C# con vistas Razor, estilos y un bicep de despliegue.
ESHOP = (["src/Web/Program.cs", "src/ApplicationCore/Entities/Basket.cs",
          "src/Infrastructure/Data/CatalogContext.cs"] +
         ["src/Web/Pages/p%d.cshtml" % i for i in range(4)] +
         ["src/BlazorAdmin/Pages/Detail.razor", "src/Web/wwwroot/css/site.css",
          "infra/main.bicep", "src/Web/wwwroot/js/site.js",
          "src/Web/Web.csproj", "eShopOnWeb.sln", "README.md"])


def dist(paths):
    return lenguajes.distribucion(paths)["language_distribution"]


class TestClasificacion(unittest.TestCase):
    def setUp(self):
        self.ext, self.nom, self.cuentan = lenguajes.cargar()

    def test_react_rw_no_vuelve_a_ser_otro(self):
        """El defecto D1 exacto: 38 .js daban `{other: 1.0}`."""
        d = dist(REACT_RW)
        self.assertIn("javascript", d, "react_rw sin javascript: la tabla se rompio")
        self.assertNotIn("otro", d)
        self.assertGreater(d["javascript"], 0.9)
        # El .md, el .gitignore, el .json, el .ico y el .png no son de que esta hecho el repo.
        self.assertEqual(set(d) - {"javascript", "html"}, set())

    def test_jaffle_es_sql_y_los_seeds_no_cuentan(self):
        d = dist(JAFFLE)
        self.assertEqual(d, {"sql": 1.0},
                         "los CSV de seeds o los YAML de dbt se estan contando como lenguaje")

    def test_eshop_es_csharp_con_sus_vistas(self):
        d = dist(ESHOP)
        # Las vistas Razor son C#: 3 .cs + 4 .cshtml + 1 .razor de 11 que cuentan.
        self.assertGreater(d["csharp"], 0.6)
        self.assertIn("css", d)
        self.assertNotIn("markdown", d)

    def test_las_fracciones_suman_uno(self):
        for nombre, paths in (("react_rw", REACT_RW), ("jaffle", JAFFLE), ("eshop", ESHOP)):
            with self.subTest(proyecto=nombre):
                self.assertAlmostEqual(sum(dist(paths).values()), 1.0, places=2)

    def test_notebook_es_python(self):
        self.assertEqual(dist(["notebooks/QA Agent/crewai.ipynb"]), {"python": 1.0})

    def test_nombre_sin_extension(self):
        """Dockerfile y Makefile no tienen extension; LICENSE no es codigo."""
        for archivo, familia in (("Dockerfile", "config"), ("docker/Dockerfile", "config"),
                                 ("Makefile", "config"), ("LICENSE", "docs")):
            with self.subTest(archivo=archivo):
                self.assertEqual(lenguajes.clasificar(archivo, self.ext, self.nom)[1], familia)

    def test_dotfiles_y_ejemplos_no_cuentan(self):
        for archivo in (".gitignore", ".env.example", ".editorconfig"):
            with self.subTest(archivo=archivo):
                _, familia = lenguajes.clasificar(archivo, self.ext, self.nom)
                self.assertNotIn(familia, self.cuentan)

    def test_rutas_de_windows(self):
        self.assertEqual(dist(["src\\core\\main.py", "src\\web\\app.py"]), {"python": 1.0})

    def test_lo_desconocido_se_reporta_no_se_esconde(self):
        r = lenguajes.distribucion(["main.py", "raro.qwerty", "otro.qwerty"])
        self.assertEqual(r["language_distribution"], {"python": 1.0})
        self.assertEqual(r["sin_clasificar"], {"qwerty": 2})

    def test_sin_archivos_no_divide_por_cero(self):
        r = lenguajes.distribucion([])
        self.assertEqual(r["language_distribution"], {})
        self.assertEqual(r["archivos_contados"], 0)

    def test_la_tabla_no_tiene_familias_inventadas(self):
        validas = {"codigo", "front", "datos", "config", "docs", "activo"}
        for clave, e in list(self.ext.items()) + list(self.nom.items()):
            with self.subTest(clave=clave):
                self.assertIn(e.get("familia"), validas)

    def test_lo_que_cuenta_tiene_nombre_de_lenguaje(self):
        """Una extension que cuenta sin lenguaje caeria en `otro` y ensuciaria la ficha."""
        for clave, e in self.ext.items():
            if e.get("familia") in self.cuentan:
                with self.subTest(clave=clave):
                    self.assertIsNotNone(e.get("lenguaje"))


class TestEnVivo(unittest.TestCase):
    """Contra los inventarios reales de esta maquina. Se salta donde no existan."""

    BANCOS = "C:/Proyectos_MOFV/Nexus_bancos"

    def _inv(self, proyecto):
        ruta = os.path.join(self.BANCOS, proyecto, ".nexus", "inventory.yaml")
        if not os.path.exists(ruta):
            self.skipTest("sin %s en esta maquina" % proyecto)
        return lenguajes.de_inventario(ruta)

    def test_react_rw_real(self):
        d = dist(self._inv("react_rw"))
        self.assertGreater(d.get("javascript", 0), 0.9)

    def test_eshop_real(self):
        d = dist(self._inv("eshop"))
        self.assertGreater(d.get("csharp", 0), 0.8)

    def test_microdemo_real_es_poliglota(self):
        """5 lenguajes de aplicacion: si sale uno solo, la tabla perdio extensiones."""
        d = dist(self._inv("microdemo"))
        self.assertGreaterEqual(len({"go", "python", "csharp", "java", "javascript"} & set(d)), 4)


if __name__ == "__main__":
    vivo = "--vivo" in sys.argv
    if vivo:
        sys.argv.remove("--vivo")
    carga = unittest.TestLoader()
    suite = carga.loadTestsFromTestCase(TestClasificacion)
    if vivo:
        suite.addTests(carga.loadTestsFromTestCase(TestEnVivo))
    r = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if r.wasSuccessful() else 1)
