#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_seguridad.py — cada regla de seguridad acierta en su caso y NO acierta en el vecino.

El negativo importa mas que el positivo. Una regla de seguridad que marca de mas se aprende a
ignorar en una semana, y entonces no sirve para nada: es el mismo defecto que atraparon los
bancos de control de la Ola 2 de perfiles (`.send(` de websockets, `.table(` de ibis, el
`IDENTITY(` de Oracle). Por eso cada regla lleva su par: un fragmento que DEBE marcar y otro
parecido que NO.

USO
  python nexus/tools/tests/test_seguridad.py
"""
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import seguridad  # noqa: E402

# (rule_id, codigo que DEBE marcar, codigo parecido que NO)
CASOS = [
    ("SEC-PY-SQL-CONCAT",
     'cur.execute("SELECT * FROM t WHERE id = " + str(pedido))',
     'cur.execute("SELECT * FROM t WHERE id = %s", (pedido,))'),
    ("SEC-PY-SQL-CONCAT",
     'cur.execute(f"SELECT * FROM {tabla} WHERE id = {pedido}")',
     'cur.execute(CONSULTA_FIJA, params)'),
    ("SEC-PY-EVAL-EXEC",
     'valor = eval(entrada)',
     # `.eval()` de un objeto (pandas, torch) NO es la builtin: el patron mira que no haya punto.
     'modelo.eval()\ndf.eval("a + b")'),
    ("SEC-PY-PICKLE-LOAD",
     'datos = pickle.loads(cuerpo)',
     'datos = json.loads(cuerpo)'),
    ("SEC-PY-YAML-LOAD",
     'cfg = yaml.load(texto)',
     'cfg = yaml.safe_load(texto)\notro = yaml.load(texto, Loader=yaml.SafeLoader)'),
    ("SEC-PY-SHELL-TRUE",
     'subprocess.run(cmd, shell=True)',
     'subprocess.run(["git", "status"], capture_output=True)'),
    ("SEC-PY-CREDENCIAL-LITERAL",
     'password = "sup3rS3cret0!"',
     # `token="google_default"` es como gcsfs nombra su forma de autenticarse, medido en calitp:
     # un valor todo en minusculas con guiones bajos es un nombre de modo, no un secreto.
     'password = os.environ["PASSWORD"]\napi_key = "your_key_here"\ntoken = "${TOKEN}"\n'
     'secret = "xxx"\ntoken = "google_default"\napi_key = "default_credentials"'),
    ("SEC-PY-VERIFY-FALSE",
     'requests.get(url, verify=False)',
     'requests.get(url, verify=True)\nrequests.get(url, verify=CA_BUNDLE)'),
    ("SEC-PY-DEBUG-TRUE",
     'app.run(host="0.0.0.0", debug=True)',
     'app.run(host="127.0.0.1", debug=DEBUG)\nDEBUG = os.getenv("DEBUG") == "1"'),
    ("SEC-PY-CORS-ABIERTO",
     'app.add_middleware(CORSMiddleware, allow_origins=["*"])',
     'app.add_middleware(CORSMiddleware, allow_origins=["https://interno.example"])'),
    ("SEC-PY-HASH-DEBIL",
     'h = hashlib.md5(clave).hexdigest()',
     'h = hashlib.sha256(clave).hexdigest()'),
    ("SEC-PY-TEMPFILE-INSEGURO",
     'ruta = tempfile.mktemp()',
     'f = tempfile.NamedTemporaryFile()\nfd, ruta = tempfile.mkstemp()'),
]


def marcados(codigo):
    compiladas, malos = seguridad.compilar(seguridad.cargar("python"))
    assert not malos, "patrones invalidos: %s" % malos
    return {h["rule_id"] for h in seguridad.barrer_texto(codigo, compiladas)}


class TestReglasPython(unittest.TestCase):
    def test_cada_regla_acierta_en_su_caso(self):
        for rule_id, positivo, _ in CASOS:
            with self.subTest(regla=rule_id, caso="positivo"):
                self.assertIn(rule_id, marcados(positivo),
                              "%s no marco:\n%s" % (rule_id, positivo))

    def test_ninguna_regla_marca_el_caso_parecido(self):
        """El falso positivo es lo que mata a un check de seguridad."""
        for rule_id, _, negativo in CASOS:
            with self.subTest(regla=rule_id, caso="negativo"):
                self.assertNotIn(rule_id, marcados(negativo),
                                 "%s marco algo que esta bien:\n%s" % (rule_id, negativo))

    def test_todas_las_reglas_del_archivo_tienen_caso(self):
        """Una regla sin prueba es una regla en la que nadie puede confiar."""
        del_archivo = {r["rule_id"] for r in seguridad.cargar("python")}
        con_caso = {c[0] for c in CASOS}
        self.assertEqual(del_archivo - con_caso, set(),
                         "reglas sin caso de prueba")

    def test_los_patrones_compilan(self):
        for leng in seguridad.lenguajes_disponibles():
            with self.subTest(lenguaje=leng):
                _, malos = seguridad.compilar(seguridad.cargar(leng))
                self.assertEqual(malos, [])

    def test_cada_regla_declara_que_porque_y_accion(self):
        """Un hallazgo sin `accion` deja a quien lo lee sin saber que hacer."""
        for leng in seguridad.lenguajes_disponibles():
            for r in seguridad.cargar(leng):
                with self.subTest(regla=r["rule_id"]):
                    for campo in ("familia", "severity", "que", "porque", "accion"):
                        self.assertTrue(str(r.get(campo) or "").strip(),
                                        "%s sin %s" % (r["rule_id"], campo))
                    self.assertIn(r["severity"], ("alta", "media", "baja"))

    def test_la_severidad_ordena(self):
        codigo = "eval(x)\nh = hashlib.md5(b'x')\nruta = tempfile.mktemp()"
        compiladas, _ = seguridad.compilar(seguridad.cargar("python"))
        hs = seguridad.barrer_texto(codigo, compiladas)
        sevs = [h["severity"] for h in sorted(hs, key=lambda h: seguridad.ORDEN[h["severity"]])]
        self.assertEqual(sevs, ["alta", "media", "baja"])


class TestEnVivo(unittest.TestCase):
    """Contra codigo real de esta maquina: mide el ruido, que es lo que decide si esto sirve."""

    def test_un_banco_publico_no_se_llena_de_aciertos(self):
        repo = "C:/Proyectos_MOFV/Nexus_bancos/agentes"
        if not os.path.isdir(repo):
            self.skipTest("sin el banco en esta maquina")
        r = seguridad.barrer(repo, "python")
        # 116 archivos de ejemplos de crewAI. Mas de 1 acierto cada 10 archivos seria ruido.
        self.assertLessEqual(len(r["hallazgos"]), r["archivos"] / 10,
                             "demasiados aciertos: %s" % r["por_severidad"])


if __name__ == "__main__":
    r = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestLoader().loadTestsFromModule(sys.modules[__name__]))
    sys.exit(0 if r.wasSuccessful() else 1)
