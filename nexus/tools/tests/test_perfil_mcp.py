#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_mcp.py — el perfil python-mcp ve tools, resources y prompts como endpoints, el
servidor como comando con su transporte, y al cliente que abre otro servidor como fuente
externa; y calla ante Flask y Celery, que tambien decoran funciones.

Conteos de referencia medidos el 2026-09-06 con medir_perfil.py sobre modelcontextprotocol/
python-sdk examples (225 .py): 165 con firma, 119 @x.tool en 61 archivos, 16 @x.resource con
URI, 13 @x.prompt, 32 handlers de bajo nivel, 25 servidores, 5 clientes stdio.

USO
  python nexus/tools/tests/test_perfil_mcp.py
"""
import io
import os
import re
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFIL = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles", "python-mcp.yaml")
BANCO = "C:/Proyectos_MOFV/Nexus_bancos/mcp"

FASTMCP_PY = '''
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("inventario-almacen")

@mcp.tool()
def buscar_producto(sku: str) -> dict:
    """Busca un producto por SKU."""
    return db.find(sku)

@mcp.tool(name="alta_producto")
async def alta(sku: str, nombre: str) -> str:
    return "ok"

@mcp.resource("config://almacen")
def config() -> str:
    return "..."

@mcp.prompt()
def resumen(sku: str) -> str:
    return f"Resume {sku}"

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
'''

LOWLEVEL_PY = '''
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

server = Server("stateless-legacy-example", on_list_tools=list_tools, on_call_tool=call_tool)
app = Server("otro")

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    return [types.TextContent(type="text", text=str(arguments))]

@app.list_tools()
async def list_tools():
    return [types.Tool(name="ping", description="pong", inputSchema={})]

async def main():
    async with stdio_server() as streams:
        await app.run(streams[0], streams[1], app.create_initialization_options())
'''

CLIENT_PY = '''
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

params = StdioServerParameters(command="uv", args=["run", "server.py"])
async with stdio_client(params) as (r, w):
    async with ClientSession(r, w) as session:
        await session.initialize()
async with streamablehttp_client("http://localhost:8000/mcp") as (r, w, _):
    pass
'''

SIN_MCP_PY = '''
from flask import Flask
from celery import Celery

app = Flask(__name__)
celery = Celery(__name__)

@app.route("/tool")
def tool_view():
    return "x"

@celery.task()
def enviar_correo(to):
    return to

class Server:
    pass

srv = Server()
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilMcp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.ep = {r["rule_id"]: r for r in cls.p["inventory_rules"]["endpoint_rules"]}
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.cli = cls.p["map_hints"]["cli_patterns"][0]

    def test_M1_firma_mcp_y_no_flask(self):
        for t in (FASTMCP_PY, LOWLEVEL_PY, CLIENT_PY):
            self.assertTrue(any(_n(f, t) for f in self.firmas))
        self.assertFalse(any(_n(f, SIN_MCP_PY) for f in self.firmas))
        self.assertEqual(self.p["detection"]["manifest_dependency_names"], ["mcp", "fastmcp"])

    def test_M2_tools_resources_y_prompts_son_endpoints(self):
        self.assertEqual(_n(self.ep["RULE-EP-MCP-TOOL"]["pattern"], FASTMCP_PY), 2, "@mcp.tool() y @mcp.tool(name=)")
        self.assertEqual([m.group("name") for m in re.finditer(self.ep["RULE-EP-MCP-RESOURCE"]["pattern"], FASTMCP_PY, re.M)], ["config://almacen"])
        self.assertEqual(_n(self.ep["RULE-EP-MCP-PROMPT"]["pattern"], FASTMCP_PY), 1)
        for rid, r in self.ep.items():
            self.assertEqual(r["kind"], "endpoint", rid)
            self.assertEqual(_n(r["pattern"], SIN_MCP_PY), 0, "%s: @app.route y @celery.task no son MCP" % rid)

    def test_M3_bajo_nivel_por_decorador_o_por_argumento(self):
        self.assertEqual(_n(self.ep["RULE-EP-MCP-LOWLEVEL"]["pattern"], LOWLEVEL_PY), 3, "on_call_tool= en Server(...), @app.call_tool(), @app.list_tools()")
        self.assertEqual(self.ep["RULE-EP-MCP-LOWLEVEL"]["classification_confidence"], "medium")
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertGreaterEqual(sum(_n(s, LOWLEVEL_PY) for s in senales), 2, "Tool(name= y on_call_tool= : los nombres viven en datos")

    def test_M4_el_servidor_es_el_comando(self):
        self.assertEqual([m.group("name") for m in re.finditer(self.cli["pattern"], FASTMCP_PY)], ["inventario-almacen"])
        self.assertEqual([m.group("name") for m in re.finditer(self.cli["pattern"], LOWLEVEL_PY)], ["stateless-legacy-example", "otro"])
        self.assertEqual(_n(self.cli["pattern"], SIN_MCP_PY), 0, "srv = Server() sin nombre entre comillas: clase propia")
        self.assertEqual(_n(self.cli["pattern"], CLIENT_PY), 0)

    def test_M5_cliente_de_otro_servidor_es_fuente_externa(self):
        self.assertEqual([m.group("source") for m in re.finditer(self.lin["RULE-LIN-MCP-READS-STDIO-SERVER"]["pattern"], CLIENT_PY)], ["uv"])
        self.assertEqual([m.group("source") for m in re.finditer(self.lin["RULE-LIN-MCP-READS-HTTP-SERVER"]["pattern"], CLIENT_PY)], ["http://localhost:8000/mcp"])
        for r in self.lin.values():
            self.assertEqual(r["target_section"], "external_sources")
            self.assertEqual(_n(r["pattern"], FASTMCP_PY), 0)

    @unittest.skipUnless(os.path.isdir(BANCO), "banco mcp no clonado")
    def test_M6_conteos_de_referencia_sobre_el_banco(self):
        textos = []
        for root, dirs, files in os.walk(BANCO):
            dirs[:] = [d for d in dirs if d not in (".nexus", ".git")]
            textos += [io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files if f.endswith(".py")]
        n = lambda pat: sum(_n(pat, t) for t in textos)
        self.assertEqual(sum(1 for t in textos if any(re.search(f, t, re.M) for f in self.firmas)), 165)
        self.assertEqual(n(self.ep["RULE-EP-MCP-TOOL"]["pattern"]), 119)
        self.assertEqual(n(self.ep["RULE-EP-MCP-RESOURCE"]["pattern"]), 16)
        self.assertEqual(n(self.ep["RULE-EP-MCP-PROMPT"]["pattern"]), 13)
        self.assertEqual(n(self.ep["RULE-EP-MCP-LOWLEVEL"]["pattern"]), 32)
        self.assertEqual(n(self.cli["pattern"]), 24, "25 Server(: uno es Server(config), sin nombre literal")
        self.assertEqual(n(self.lin["RULE-LIN-MCP-READS-STDIO-SERVER"]["pattern"]), 5)


if __name__ == "__main__":
    unittest.main(verbosity=1)
