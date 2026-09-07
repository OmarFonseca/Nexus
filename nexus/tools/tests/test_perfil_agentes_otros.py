#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_agentes_otros.py — el perfil python-agents-otros ve agentes con nombre, funciones
registradas y modulos de DSPy como handlers, equipos y kernels como comandos, el modelo de DSPy
como fuente externa; y no confunde una clase propia llamada Agent con AutoGen.

Conteos de referencia medidos el 2026-09-07 con medir_perfil.py: microsoft/autogen python/samples
(62 .py) 47 con firma, 15 agentes con nombre, 7 equipos; microsoft/semantic-kernel python/samples
(385 archivos) 342 con firma, 84 agentes, 180 `@kernel_function`, 136 kernels, 280 senales de
plugin; stanfordnlp/dspy docs (25 archivos) 22 con firma, 36 modulos, 18 `dspy.LM(`, 14 programas.
Controles en 0: agentes (CrewAI), llamaindex, kafka. El acierto en `mlflow_ex` es REAL
(`examples/ag2/tracing.py`, el fork de AutoGen 0.2), no un falso.

USO
  python nexus/tools/tests/test_perfil_agentes_otros.py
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

PERFIL = os.path.join(os.path.dirname(TOOLS), "stack_profiles", "python-agents-otros.yaml")
BANCOS = {"autogen": "C:/Proyectos_MOFV/Nexus_bancos/autogen",
          "semkernel": "C:/Proyectos_MOFV/Nexus_bancos/semkernel",
          "dspy": "C:/Proyectos_MOFV/Nexus_bancos/dspy"}

AUTOGEN_PY = '''
import asyncio
from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.teams import RoundRobinGroupChat

def buscar_vuelo(origen: str, destino: str) -> str:
    return "AR1234"

asistente = AssistantAgent(
    name="planificador",
    model_client=cliente,
    tools=[buscar_vuelo],
)
humano = UserProxyAgent(name="usuario")
equipo = RoundRobinGroupChat([asistente, humano], max_turns=6)

async def main():
    await equipo.run(task="Planea un viaje a Oaxaca")
'''

SEMKERNEL_PY = '''
from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function
from semantic_kernel.agents import ChatCompletionAgent

class PluginInventario:
    @kernel_function(description="Consulta existencias")
    def existencias(self, sku: str) -> int:
        return 42

kernel = Kernel()
kernel.add_plugin(PluginInventario(), plugin_name="inventario")
agente = ChatCompletionAgent(
    kernel=kernel,
    name="soporte",
)
respuesta = await kernel.invoke(funcion, sku="ABC")
'''

DSPY_PY = '''
import dspy

lm = dspy.LM("openai/gpt-4o-mini")
dspy.configure(lm=lm)
retriever = dspy.Retrieve(url="http://20.102.90.50:2017/wiki17_abstracts", k=3)

class GenerarRespuesta(dspy.Signature):
    """Responde con contexto."""

class RAG(dspy.Module):
    def __init__(self):
        self.responder = dspy.ChainOfThought(GenerarRespuesta)

    def forward(self, pregunta):
        return self.responder(pregunta=pregunta)

compilado = optimizador.compile(student=RAG(), trainset=datos)
'''

SIN_AGENTES_PY = '''
import pandas as pd

class Agent:
    def __init__(self, name):
        self.name = name

class Kernel:
    pass

agente = Agent(name="propio")
nucleo = Kernel()
df = pd.DataFrame()
resultado = df.compile if hasattr(df, "compile") else None
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilAgentesOtros(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.cli = {r["rule_id"]: r for r in cls.p["map_hints"]["cli_patterns"]}

    def test_A1_las_dos_apis_de_autogen_y_no_una_clase_propia(self):
        self.assertTrue(any(_n(f, AUTOGEN_PY) for f in self.firmas), "autogen_agentchat es 0.4")
        self.assertTrue(any(_n(f, "from autogen import ConversableAgent") for f in self.firmas), "autogen a secas es 0.2")
        self.assertTrue(any(_n(f, SEMKERNEL_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, DSPY_PY) for f in self.firmas))
        self.assertEqual(sum(_n(f, SIN_AGENTES_PY) for f in self.firmas), 0, "clases propias Agent y Kernel no son el framework")

    def test_A2_agentes_y_funciones_registradas_son_handlers(self):
        nombres = [m.group("name") for m in re.finditer(self.hints[0], AUTOGEN_PY, re.M)]
        self.assertEqual(nombres, ["planificador", "usuario"], "el name= cae un renglon despues del constructor")
        self.assertEqual([m.group("name") for m in re.finditer(self.hints[0], SEMKERNEL_PY, re.M)], ["soporte"])
        self.assertEqual(_n(self.hints[1], SEMKERNEL_PY), 1, "@kernel_function")
        self.assertEqual([m.group("name3") for m in re.finditer(self.hints[4], DSPY_PY, re.M)], ["GenerarRespuesta", "RAG"])
        self.assertEqual(sum(_n(h, SIN_AGENTES_PY) for h in self.hints), 0)

    def test_A3_equipo_kernel_y_programa_son_comandos(self):
        self.assertEqual(_n(self.cli["MAP-CLI-AGENTS-TEAM"]["pattern"], AUTOGEN_PY), 1)
        self.assertEqual(_n(self.cli["MAP-CLI-AGENTS-KERNEL"]["pattern"], SEMKERNEL_PY), 1)
        self.assertEqual([m.group("name") for m in re.finditer(self.cli["MAP-CLI-DSPY-PROGRAM"]["pattern"], DSPY_PY, re.M)], ["RAG"],
                         "dspy.Signature no es un programa, es la firma de uno")
        self.assertEqual(self.cli["MAP-CLI-AGENTS-KERNEL"]["confidence"], "medium", "un kernel recibido por parametro no es un punto de entrada")
        for rid in ("MAP-CLI-AGENTS-TEAM", "MAP-CLI-DSPY-PROGRAM"):
            self.assertEqual(_n(self.cli[rid]["pattern"], SIN_AGENTES_PY), 0, "%s dispara sin el framework" % rid)
        # `\bKernel\(` SI matchea una clase propia llamada Kernel. La proteccion no es el
        # patron sino la confirmacion del perfil (contrato §4): sus reglas solo se aplican en
        # un repo donde la firma `from semantic_kernel` esta presente, y este fixture no la
        # tiene. Se declara en vez de fingir precision.
        self.assertEqual(_n(self.cli["MAP-CLI-AGENTS-KERNEL"]["pattern"], SIN_AGENTES_PY), 1)
        self.assertEqual(sum(_n(f, SIN_AGENTES_PY) for f in self.firmas), 0, "sin firma el perfil no se confirma y la regla no corre")

    def test_A4_dspy_declara_su_modelo_y_su_retriever(self):
        self.assertEqual([m.group("source") for m in re.finditer(self.lin["RULE-LIN-DSPY-READS-LM"]["pattern"], DSPY_PY, re.M)],
                         ["openai/gpt-4o-mini"])
        self.assertEqual([m.group("source") for m in re.finditer(self.lin["RULE-LIN-DSPY-READS-RETRIEVE"]["pattern"], DSPY_PY, re.M)],
                         ["http://20.102.90.50:2017/wiki17_abstracts"])
        for r in self.lin.values():
            self.assertEqual((r["edge_kind"], r["target_section"]), ("reads", "external_sources"))
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertGreaterEqual(sum(_n(s, SEMKERNEL_PY) for s in senales), 1, "add_plugin decide en runtime que sabe hacer el kernel")
        self.assertGreaterEqual(sum(_n(s, DSPY_PY) for s in senales), 2, "configure y compile")

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos de agentes no clonados")
    def test_A5_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".git", ".nexus", ".ipynb_checkpoints")]
                for f in files:
                    p = os.path.join(root, f)
                    if f.endswith(".py"):
                        out.append(io.open(p, encoding="utf-8", errors="replace").read())
                    elif f.endswith(".ipynb"):
                        try:
                            out.append(ce.texto(p))
                        except ValueError:
                            pass
            return out
        ag, sk, ds = (textos(BANCOS[k]) for k in ("autogen", "semkernel", "dspy"))
        n = lambda pat, ts: sum(_n(pat, t) for t in ts)
        firma = lambda ts: sum(1 for t in ts if any(re.search(f, t, re.M) for f in self.firmas))
        self.assertEqual((firma(ag), firma(sk), firma(ds)), (47, 342, 22))
        self.assertEqual(n(self.hints[0], ag), 15)
        self.assertEqual(n(self.cli["MAP-CLI-AGENTS-TEAM"]["pattern"], ag), 7)
        self.assertEqual(n(self.hints[1], sk), 180)
        self.assertEqual(n(self.cli["MAP-CLI-AGENTS-KERNEL"]["pattern"], sk), 136)
        self.assertEqual(n(self.hints[4], ds), 36)
        self.assertEqual(n(self.lin["RULE-LIN-DSPY-READS-LM"]["pattern"], ds), 18)
        self.assertEqual(n(self.cli["MAP-CLI-DSPY-PROGRAM"]["pattern"], ds), 14)


if __name__ == "__main__":
    unittest.main(verbosity=1)
