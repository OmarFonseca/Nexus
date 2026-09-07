#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_llm_clients.py — el perfil python-llm-clients ve el modelo cuando su nombre esta
literal en la llamada (aunque el `model=` caiga tres renglones despues del verbo), el proveedor
cuando llega por variable, y calla ante un repo que no llama a ningun modelo.

Conteos de referencia medidos el 2026-09-07 con medir_perfil.py: openai/openai-python examples
(43 .py) 42 con firma, 23 modelos literales, 45 proveedores; anthropic-sdk-python examples
(29 .py) 29 con firma, 16 literales, 39 proveedores; pinecone-io/examples (223 archivos, celdas
incluidas) 23 con firma, 8 literales, 15 proveedores, 45 modelos por variable.
Controles limpios: `pyspark` y `mongo_flask` (0 firmas). En `mcp` hay 1 acierto y es REAL
(examples/mcpserver/memory.py usa AsyncOpenAI), no un falso.

USO
  python nexus/tools/tests/test_perfil_llm_clients.py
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

PERFIL = os.path.join(os.path.dirname(TOOLS), "stack_profiles", "python-llm-clients.yaml")
BANCOS = {"openai_sdk": "C:/Proyectos_MOFV/Nexus_bancos/openai_sdk",
          "anthropic_sdk": "C:/Proyectos_MOFV/Nexus_bancos/anthropic_sdk"}

LLAMADAS_PY = '''
import os
from openai import AsyncOpenAI, AzureOpenAI
import anthropic
import litellm

client = AsyncOpenAI()
azure = AzureOpenAI(azure_endpoint=os.environ["AZ"])
claude = anthropic.Anthropic()

completion = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "hola"}],
)
resp = client.responses.create(model="gpt-4.1", input="hola")
msg = claude.messages.create(
    max_tokens=1024,
    model="claude-sonnet-4-6",
    messages=[{"role": "user", "content": "hola"}],
)
emb = client.embeddings.create(model="text-embedding-3-small", input=texto)
otra = litellm.completion(model="anthropic/claude-3-5-sonnet", messages=msgs)
'''

POR_VARIABLE_PY = '''
import boto3
from openai import OpenAI

MODELO = os.getenv("OPENAI_MODEL", "gpt-4o")
client = OpenAI()
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

def responder(prompt, model_name):
    r = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt}])
    b = bedrock.invoke_model(modelId=model_name, body=cuerpo)
    return r, b
'''

SIN_LLM_PY = '''
import pandas as pd
from sklearn.linear_model import LinearRegression

model = LinearRegression()
model.fit(X, y)
df = pd.read_csv("datos.csv")
config = {"model": "regresion", "messages": []}
resultado = df.groupby("a").agg({"b": "sum"})

class OpenAI:
    pass
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilLlmClients(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.tpl = cls.p["data_rules"]["template_rules"][0]

    def _src(self, rid, texto):
        return [m.group("source") for m in re.finditer(self.lin[rid]["pattern"], texto, re.M)]

    def test_C1_firma_por_sdk_y_no_por_una_clase_propia(self):
        self.assertTrue(any(_n(f, LLAMADAS_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, POR_VARIABLE_PY) for f in self.firmas), "boto3.client('bedrock-runtime') es firma")
        self.assertEqual(sum(_n(f, SIN_LLM_PY) for f in self.firmas), 0, "una clase propia llamada OpenAI no es el SDK")
        self.assertNotIn("boto3", self.p["detection"]["manifest_dependency_names"], "boto3 es toda AWS: Bedrock entra por firma")

    def test_C2_el_modelo_literal_es_la_fuente_aunque_parta_el_renglon(self):
        self.assertEqual(self._src("RULE-LIN-LLM-READS-MODEL-LITERAL", LLAMADAS_PY),
                         ["gpt-4o-mini", "gpt-4.1", "claude-sonnet-4-6", "text-embedding-3-small"],
                         "el model= de messages.create cae dos renglones despues del verbo")
        self.assertEqual(self._src("RULE-LIN-LLM-READS-LITELLM", LLAMADAS_PY), ["anthropic/claude-3-5-sonnet"])
        r = self.lin["RULE-LIN-LLM-READS-MODEL-LITERAL"]
        self.assertEqual((r["edge_kind"], r["target_section"], r["classification_confidence"]), ("reads", "external_sources", "high"))

    def test_C3_sin_modelo_literal_la_fuente_es_el_proveedor(self):
        self.assertEqual(self._src("RULE-LIN-LLM-READS-PROVIDER", POR_VARIABLE_PY), ["OpenAI"])
        self.assertEqual(self._src("RULE-LIN-LLM-READS-BEDROCK", POR_VARIABLE_PY), ["bedrock-runtime"])
        self.assertEqual(self._src("RULE-LIN-LLM-READS-MODEL-LITERAL", POR_VARIABLE_PY), [], "model=MODELO no es un nombre de modelo")
        variables = [m.group("var") for m in re.finditer(self.tpl["placeholder_pattern"], POR_VARIABLE_PY, re.M)]
        self.assertEqual(variables, ["MODELO", "model_name"])
        self.assertEqual(sorted(self._src("RULE-LIN-LLM-READS-PROVIDER", LLAMADAS_PY)), ["Anthropic", "AsyncOpenAI", "AzureOpenAI"])

    def test_C4_un_repo_sin_llamadas_no_produce_nada(self):
        for rid, r in self.lin.items():
            self.assertEqual(_n(r["pattern"], SIN_LLM_PY), 0, "%s dispara sobre sklearn y pandas" % rid)
        self.assertEqual(_n(self.tpl["placeholder_pattern"], SIN_LLM_PY), 0, "un dict con clave model no es una llamada")
        self.assertEqual(self.p["inventory_rules"]["endpoint_rules"], [], "una llamada no es un endpoint")
        self.assertEqual(self.p["map_hints"]["cli_patterns"], [], "una llamada no es un comando")

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos de SDK no clonados")
    def test_C5_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".git", ".nexus", "node_modules")]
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
        oa, an = textos(BANCOS["openai_sdk"]), textos(BANCOS["anthropic_sdk"])
        n = lambda pat, ts: sum(_n(pat, t) for t in ts)
        firma = lambda ts: sum(1 for t in ts if any(re.search(f, t, re.M) for f in self.firmas))
        self.assertEqual((firma(oa), firma(an)), (42, 29))
        self.assertEqual(n(self.lin["RULE-LIN-LLM-READS-MODEL-LITERAL"]["pattern"], oa), 23)
        self.assertEqual(n(self.lin["RULE-LIN-LLM-READS-PROVIDER"]["pattern"], oa), 45)
        self.assertEqual(n(self.lin["RULE-LIN-LLM-READS-MODEL-LITERAL"]["pattern"], an), 16)
        self.assertEqual(n(self.lin["RULE-LIN-LLM-READS-PROVIDER"]["pattern"], an), 39)


if __name__ == "__main__":
    unittest.main(verbosity=1)
