#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_langchain.py — el perfil python-langchain ve grafos, tools, nodos, vector stores con
nombre y lo que leen los cargadores, sobre fragmentos reales de open_deep_research y
chat-langchain; y calla ante networkx, re.search y clientes HTTP.

Conteos de referencia medidos el 2026-09-06 con medir_perfil.py: chat_langchain (35 .py) 13 con
firma, 5 @tool; open_deep_research (22 .py) 13 con firma, 7 StateGraph en 3 archivos, 23 add_node
con funcion, 5 @tool, 2 AsyncTavilyClient, 1 add_documents, 1 similarity_search. Ninguno de los
dos nombra su vector store (InMemoryVectorStore): la unidad `collection` se prueba con fixtures.
La primera version de los verbos de acceso (`.search(`, `.delete(`) daba 7 falsos sobre re.search
y clientes HTTP: L5 lo atrapa.

USO
  python nexus/tools/tests/test_perfil_langchain.py
"""
import io
import os
import re
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFIL = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles", "python-langchain.yaml")
BANCOS = {"chat_langchain": "C:/Proyectos_MOFV/Nexus_bancos/chat_langchain", "deep_research": "C:/Proyectos_MOFV/Nexus_bancos/deep_research"}

GRAPH_PY = '''
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, Send, interrupt
from langchain.chat_models import init_chat_model

async def generate_report_plan(state: ReportState, config: RunnableConfig):
    return Command(goto="human_feedback")

def human_feedback(state: ReportState, config: RunnableConfig):
    feedback = interrupt("Please provide feedback")
    return [Send("build_section_with_web_research", {"topic": t}) for t in state["sections"]]

section_builder = StateGraph(SectionState, output=SectionOutputState)
section_builder.add_node("generate_queries", generate_queries)
section_builder.add_node("search_web", search_web)
builder = StateGraph(ReportState, input=ReportStateInput, config_schema=Configuration)
builder.add_node("generate_report_plan", generate_report_plan)
builder.add_node("human_feedback", human_feedback)
builder.add_node("build_section_with_web_research", section_builder.compile())
builder.add_edge(START, "generate_report_plan")
builder.add_conditional_edges("human_feedback", route)
graph = builder.compile()
'''

RAG_PY = '''
from langchain_core.tools import tool
from langchain_community.document_loaders import WebBaseLoader, PyPDFLoader
from langchain_postgres import PGVector
from langchain_chroma import Chroma
from langchain_tavily import TavilySearch
from langchain_mcp_adapters.client import MultiServerMCPClient

docs = WebBaseLoader(web_paths=("https://lilianweng.github.io/posts/2023-06-23-agent/",)).load()
manual = PyPDFLoader("data/manual_operativo.pdf").load()
vector_store = PGVector(embeddings=embeddings, collection_name="docs_soporte", connection=conn)
vector_store.add_documents(documents=all_splits)
retriever = vector_store.as_retriever(search_kwargs={"k": 4})
faq = Chroma.from_documents(splits, embeddings, collection_name="faq_ventas")
hits = faq.similarity_search(query, k=3)
search = TavilySearch(max_results=5)
client = MultiServerMCPClient({"jira": {"url": "http://localhost:8000/mcp", "transport": "streamable_http"}})

@tool
def search_database(query: str) -> str:
    """Busca en la base de conocimiento."""
    return retriever.invoke(query)
'''

SIN_LANGCHAIN_PY = '''
import re
import networkx as nx
import httpx

G = nx.DiGraph()
G.add_node("a")
G.add_edge("a", "b")
client = httpx.Client()
resp = client.search("q")
m = re.search(r"x", "text")
db.delete("k")

class Agent:
    def run(self, state):
        return state
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilLangchain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.st = cls.p["inventory_rules"]["state_rules"][0]
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.orm = cls.p["data_rules"]["orm_rules"]
        cls.cli = cls.p["map_hints"]["cli_patterns"][0]

    def _src(self, rid, texto, grupo="source"):
        return [m.group(grupo) for m in re.finditer(self.lin[rid]["pattern"], texto, re.M)]

    def test_L1_firma_langchain_langgraph_y_no_networkx(self):
        self.assertTrue(any(_n(f, GRAPH_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, RAG_PY) for f in self.firmas), "langchain_postgres, langchain_chroma, langchain_tavily cuentan")
        self.assertFalse(any(_n(f, SIN_LANGCHAIN_PY) for f in self.firmas))
        self.assertIn("langgraph.json", self.p["detection"]["manifest_files"])

    def test_L2_grafo_es_comando_y_nodos_son_handlers(self):
        self.assertEqual(_n(self.cli["pattern"], GRAPH_PY), 2, "dos StateGraph: el subgrafo y el padre")
        self.assertEqual(_n(self.cli["pattern"], SIN_LANGCHAIN_PY), 0)
        nodos = [m.group("name") for h in self.hints for m in re.finditer(h, GRAPH_PY, re.M) if "name" in m.groupdict() and m.group("name")]
        self.assertEqual(nodos, ["generate_queries", "search_web", "generate_report_plan", "human_feedback", "build_section_with_web_research"])
        self.assertEqual(sum(_n(h, GRAPH_PY) for h in self.hints), 7, "5 add_node + 2 def con state")
        self.assertEqual(sum(_n(h, SIN_LANGCHAIN_PY) for h in self.hints), 0, "G.add_node('a') de networkx y un metodo run(self, state) no son nodos")

    def test_L3_tool_es_handler(self):
        self.assertEqual(_n(self.hints[0], RAG_PY), 1)
        self.assertEqual(self.hints[0], r"^\s*@tool\b")

    def test_L4_vector_store_con_nombre_es_collection(self):
        nombres = [m.group("name") for m in re.finditer(self.st["pattern"], RAG_PY)]
        self.assertEqual(nombres, ["docs_soporte", "faq_ventas"], "PGVector(collection_name=) y Chroma.from_documents(collection_name=)")
        self.assertEqual(self.st["state_kind"], "collection")
        self.assertEqual(self._src("RULE-LIN-LANGCHAIN-WRITES-FROM-DOCUMENTS", RAG_PY, "target"), ["faq_ventas"])

    def test_L5_orm_resuelve_variable_a_coleccion(self):
        ent = self.orm["entity_table"][0]["pattern"]
        pares = [(m.group("entity"), m.group("target")) for m in re.finditer(ent, RAG_PY)]
        self.assertEqual(pares, [("vector_store", "docs_soporte")])
        w = [m.group("entity") for m in re.finditer(self.orm["access"][0]["pattern"], RAG_PY)]
        r = [m.group("entity") for m in re.finditer(self.orm["access"][1]["pattern"], RAG_PY)]
        self.assertEqual(w, ["vector_store"])
        self.assertEqual(r, ["vector_store", "faq"], "as_retriever y similarity_search")
        for grupo in ("access",):
            for regla in self.orm[grupo]:
                self.assertEqual(_n(regla["pattern"], SIN_LANGCHAIN_PY), 0, "%s: client.search, re.search y db.delete no son vector store" % regla["rule_id"])

    def test_L6_lo_que_lee_el_grafo(self):
        self.assertEqual(self._src("RULE-LIN-LANGCHAIN-READS-LOADER-URL", RAG_PY), ["https://lilianweng.github.io/posts/2023-06-23-agent/"])
        self.assertEqual(self._src("RULE-LIN-LANGCHAIN-READS-LOADER-FILE", RAG_PY), ["data/manual_operativo.pdf"])
        self.assertEqual(self._src("RULE-LIN-LANGCHAIN-READS-SEARCH-TOOL", RAG_PY), ["TavilySearch"])
        self.assertEqual(self._src("RULE-LIN-LANGCHAIN-READS-MCP", RAG_PY), ["jira"])
        for rid, r in self.lin.items():
            self.assertEqual(_n(r["pattern"], SIN_LANGCHAIN_PY), 0, rid)
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertEqual(sum(_n(s, GRAPH_PY) for s in senales), 3, "Send, interrupt, add_conditional_edges (init_chat_model solo se importa)")

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos langchain no clonados")
    def test_L7_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".nexus", ".git", "node_modules")]
                out += [io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files if f.endswith(".py")]
            return out
        cl, dr = textos(BANCOS["chat_langchain"]), textos(BANCOS["deep_research"])
        firma = lambda ts: sum(1 for t in ts if any(re.search(f, t, re.M) for f in self.firmas))
        self.assertEqual((firma(cl), firma(dr)), (13, 13))
        self.assertEqual(sum(_n(self.cli["pattern"], t) for t in dr), 7)
        self.assertEqual(sum(_n(self.hints[2], t) for t in dr), 23, "add_node con funcion")
        self.assertEqual(sum(_n(self.hints[0], t) for t in cl + dr), 10, "@tool")
        self.assertEqual(sum(_n(self.lin["RULE-LIN-LANGCHAIN-READS-SEARCH-TOOL"]["pattern"], t) for t in dr), 2)
        self.assertEqual(sum(_n(self.orm["access"][0]["pattern"], t) for t in dr), 1, "vector_store.add_documents")
        self.assertEqual(sum(_n(self.orm["access"][1]["pattern"], t) for t in cl + dr), 1, "vector_store.similarity_search; client.search, re.search y db.search ya no cuentan (antes 7 falsos)")


if __name__ == "__main__":
    unittest.main(verbosity=1)
