#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_llamaindex.py — el perfil python-llamaindex ve el indice con nombre como unidad,
resuelve por la variable cuando no lo tiene, distingue cargar de consultar, ve workflows y
agentes como comandos, y no confunde `sys.path.insert` con una escritura.

Conteos de referencia medidos el 2026-09-07 con medir_perfil.py sobre run-llama/llama_index
docs/examples (677 archivos, 674 notebooks leidos por celdas): 666 con firma, 46 stores con
nombre, 248 lecturas de directorio, 29 persist, 544 indices por variable, 40 escrituras,
1137 lecturas, 37 workflows, 120 `@step`.
Controles en 0: chat_langchain, deep_research, kafka, mongo_flask. Los aciertos en `mlflow_ex`
y `pinecone` son REALES (ambos traen ejemplos de LlamaIndex), no falsos.
ROJO atrapado: `sys.path.insert(0, ...)` contaba como escritura de un indice.

USO
  python nexus/tools/tests/test_perfil_llamaindex.py
"""
import io
import os
import re
import sys
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(AQUI)
sys.path.insert(0, TOOLS)
import celdas as ce  # noqa: E402

PERFIL = os.path.join(os.path.dirname(TOOLS), "stack_profiles", "python-llamaindex.yaml")
BANCO = "C:/Proyectos_MOFV/Nexus_bancos/llamaindex"

RAG_PY = '''
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, StorageContext, Settings
from llama_index.core import load_index_from_storage
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.vector_stores.pinecone import PineconeVectorStore

Settings.llm = OpenAI(model="gpt-4o-mini")

documentos = SimpleDirectoryReader("./datos/manuales").load_data()
store = PineconeVectorStore(
    pinecone_index=pi,
    index_name="soporte-tecnico",
)
contexto = StorageContext.from_defaults(vector_store=store, persist_dir="./storage")
indice = VectorStoreIndex.from_documents(documentos, storage_context=contexto)
indice.insert(documento_nuevo)
indice.storage_context.persist("./storage")

motor = indice.as_query_engine(similarity_top_k=3)
recuperador = indice.as_retriever()
otro = load_index_from_storage(contexto)
'''

WORKFLOW_PY = '''
from llama_index.core.workflow import Workflow, step, StartEvent, StopEvent
from llama_index.core.tools import FunctionTool
from llama_index.core.agent import ReActAgent

def sumar(a: int, b: int) -> int:
    return a + b

herramienta = FunctionTool.from_defaults(fn=sumar)
agente = ReActAgent.from_tools([herramienta])

class InvestigacionWorkflow(Workflow):
    @step
    async def buscar(self, ev: StartEvent) -> ConsultaEvent:
        return ConsultaEvent(texto=ev.texto)

    @step
    async def responder(self, ev: ConsultaEvent) -> StopEvent:
        return StopEvent(result=ev.texto)
'''

SIN_LLAMAINDEX_PY = '''
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))

df = pd.read_csv("ventas.csv")
resultado = df.query("importe > 100")
index = df.set_index("id")
registros = index.to_dict()

class Cache:
    def persist(self, destino):
        with open(destino, "w") as f:
            f.write("x")
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilLlamaindex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.st = cls.p["inventory_rules"]["state_rules"][0]
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.ent = cls.p["data_rules"]["orm_rules"]["entity_table"][0]
        cls.acc = {r["rule_id"]: r for r in cls.p["data_rules"]["orm_rules"]["access"]}
        cls.cli = {r["rule_id"]: r for r in cls.p["map_hints"]["cli_patterns"]}

    def _nom(self, tabla, rid, texto):
        return [next(v for v in m.groupdict().values() if v) for m in re.finditer(tabla[rid]["pattern"], texto, re.M)]

    def test_I1_firma_y_no_pandas(self):
        self.assertTrue(any(_n(f, RAG_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, WORKFLOW_PY) for f in self.firmas))
        self.assertEqual(sum(_n(f, SIN_LLAMAINDEX_PY) for f in self.firmas), 0)

    def test_I2_el_store_con_nombre_es_una_coleccion(self):
        self.assertEqual([m.group("name") for m in re.finditer(self.st["pattern"], RAG_PY, re.M)], ["soporte-tecnico"],
                         "index_name= cae dos renglones despues del constructor")
        self.assertEqual(self.st["state_kind"], "collection")

    def test_I3_leer_el_directorio_persistir_y_cargar(self):
        self.assertEqual(self._nom(self.lin, "RULE-LIN-LLAMAINDEX-READS-DIR", RAG_PY), ["./datos/manuales"])
        self.assertEqual(self._nom(self.lin, "RULE-LIN-LLAMAINDEX-READS-STORAGE", RAG_PY), ["./storage"])
        self.assertEqual(self._nom(self.lin, "RULE-LIN-LLAMAINDEX-WRITES-PERSIST", RAG_PY), ["./storage"])
        for rid in ("RULE-LIN-LLAMAINDEX-READS-DIR", "RULE-LIN-LLAMAINDEX-READS-STORAGE", "RULE-LIN-LLAMAINDEX-WRITES-PERSIST"):
            self.assertEqual(self.lin[rid]["target_section"], "storage_locations")

    def test_I4_sin_nombre_la_unidad_es_la_variable(self):
        pares = [(m.group("entity") or m.group("entity2")) for m in re.finditer(self.ent["pattern"], RAG_PY, re.M)]
        self.assertEqual(pares, ["indice", "otro"], "from_documents y load_index_from_storage")
        self.assertEqual(self.ent["default_table"], "entity_name")
        w = [m.group("entity") for m in re.finditer(self.acc["RULE-ORM-W-LLAMAINDEX"]["pattern"], RAG_PY, re.M)]
        r = [m.group("entity") for m in re.finditer(self.acc["RULE-ORM-R-LLAMAINDEX"]["pattern"], RAG_PY, re.M)]
        self.assertEqual(w, ["indice"], "insert; `indice.storage_context.persist(...)` NO cuenta por la guarda de "
                                       "variable raiz, y esa escritura ya la registra RULE-LIN-...-WRITES-PERSIST con su ruta (I3)")
        self.assertEqual(r, ["indice", "indice"], "as_query_engine y as_retriever")

    def test_I5_workflow_y_agente_son_comandos_los_tools_handlers(self):
        self.assertEqual([m.group("name") for m in re.finditer(self.cli["MAP-CLI-LLAMAINDEX-WORKFLOW"]["pattern"], WORKFLOW_PY, re.M)],
                         ["InvestigacionWorkflow"])
        self.assertEqual(_n(self.cli["MAP-CLI-LLAMAINDEX-AGENT"]["pattern"], WORKFLOW_PY), 1)
        self.assertEqual(_n(self.hints[1], WORKFLOW_PY), 2, "dos @step")
        self.assertEqual([m.group("name") for m in re.finditer(self.hints[0], WORKFLOW_PY, re.M)], ["sumar"])
        self.assertEqual(_n(self.hints[2], WORKFLOW_PY), 2, "los pasos reciben un Event")

    def test_I6_un_repo_de_pandas_no_produce_nada(self):
        for tabla in (self.lin, self.acc):
            for rid, r in tabla.items():
                self.assertEqual(_n(r["pattern"], SIN_LLAMAINDEX_PY), 0,
                                 "%s: sys.path.insert, df.query e index.to_dict no son LlamaIndex" % rid)
        self.assertEqual(_n(self.st["pattern"], SIN_LLAMAINDEX_PY), 0)
        self.assertEqual(_n(self.ent["pattern"], SIN_LLAMAINDEX_PY), 0)

    @unittest.skipUnless(os.path.isdir(BANCO), "banco llamaindex no clonado")
    def test_I7_conteos_de_referencia_sobre_el_banco(self):
        textos = []
        for root, dirs, files in os.walk(BANCO):
            dirs[:] = [d for d in dirs if d not in (".git", ".nexus", ".ipynb_checkpoints")]
            for f in files:
                p = os.path.join(root, f)
                if f.endswith(".py"):
                    textos.append(io.open(p, encoding="utf-8", errors="replace").read())
                elif f.endswith(".ipynb"):
                    try:
                        textos.append(ce.texto(p))
                    except ValueError:
                        pass
        n = lambda pat: sum(_n(pat, t) for t in textos)
        self.assertEqual(len(textos), 677)
        self.assertEqual(sum(1 for t in textos if any(re.search(f, t, re.M) for f in self.firmas)), 666)
        self.assertEqual(n(self.st["pattern"]), 46)
        self.assertEqual(n(self.lin["RULE-LIN-LLAMAINDEX-READS-DIR"]["pattern"]), 248)
        self.assertEqual(n(self.lin["RULE-LIN-LLAMAINDEX-WRITES-PERSIST"]["pattern"]), 29)
        self.assertEqual(n(self.ent["pattern"]), 544)
        self.assertEqual(n(self.acc["RULE-ORM-W-LLAMAINDEX"]["pattern"]), 40, "77 sin la guarda de variable raiz")
        self.assertEqual(n(self.cli["MAP-CLI-LLAMAINDEX-WORKFLOW"]["pattern"]), 37)
        self.assertEqual(n(self.hints[1]), 120)


if __name__ == "__main__":
    unittest.main(verbosity=1)
