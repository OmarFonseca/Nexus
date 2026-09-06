#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_crewai.py — el perfil python-crewai reconoce agentes, tareas, crews, flows y lo que
sus herramientas leen, sobre fragmentos reales de crewAI-examples; y no se dispara sin CrewAI.

Conteos de referencia medidos el 2026-09-06 sobre el banco entero (124 .py): 44 @agent, 53 @task,
21 @crew, 5 flows, 35 kickoff, 32 herramientas web en 9 archivos, 1 FileReadTool con ruta. Si el
banco esta clonado en Nexus_bancos/agentes, el test C6 lo vuelve a medir.

USO
  python nexus/tools/tests/test_perfil_crewai.py
"""
import io
import os
import re
import sys
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFIL = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles", "python-crewai.yaml")
BANCO = "C:/Proyectos_MOFV/Nexus_bancos/agentes"

CREW_PY = '''
from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import SerperDevTool, ScrapeWebsiteTool, FileReadTool

@CrewBase
class GameBuilderCrew:
    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    @agent
    def senior_engineer_agent(self) -> Agent:
        return Agent(config=self.agents_config['senior_engineer_agent'], allow_delegation=False)

    @agent
    def qa_engineer_agent(self) -> Agent:
        return Agent(config=self.agents_config['qa_engineer_agent'], tools=[SerperDevTool(), ScrapeWebsiteTool()])

    @task
    def code_task(self) -> Task:
        return Task(config=self.tasks_config['code_task'], agent=self.senior_engineer_agent())

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.hierarchical)

read_tool = FileReadTool(file_path='job_description_example.md')
'''

FLOW_PY = '''
from crewai.flow.flow import Flow, listen, start, router

class EmailAutoResponderFlow(Flow[AutoResponderState]):
    @start("wait_next_run")
    def fetch_new_emails(self):
        with open("meeting_notes.txt") as f:
            return f.read()

    @listen(fetch_new_emails)
    def generate_draft_responses(self):
        result = EmailFilterCrew().crew().kickoff(inputs={"emails": self.state.emails})
        with open("x_post.txt", "w") as f:
            f.write(str(result))
        with open("new_tasks.csv", mode="a") as f:
            f.write("x")

    @router(generate_draft_responses)
    def decide(self):
        return "done"

def kickoff():
    EmailAutoResponderFlow().kickoff()

def plot():
    EmailAutoResponderFlow().plot()

if __name__ == "__main__":
    kickoff()
'''

SIN_CREWAI_PY = '''
import argparse
from fastapi import FastAPI
app = FastAPI()

@app.get("/health")
def health():
    return {"ok": True}

def run():
    with open("config.txt") as f:
        return f.read()

class Agent:
    pass

def make():
    x = Agent()
    return x
'''


def _matches(patrones, texto):
    return sum(len(re.findall(p, texto, re.M)) for p in patrones)


class TestPerfilCrewai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.hints = cls.p["inventory_rules"]["handler_hint_patterns"]
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.cli = {r["rule_id"]: r for r in cls.p["map_hints"]["cli_patterns"]}

    def test_C1_deteccion_por_firma_y_no_por_nombre_de_clase(self):
        firmas = self.p["detection"]["signature_patterns"]
        self.assertEqual(_matches(firmas, CREW_PY), 3)
        self.assertEqual(_matches(firmas, FLOW_PY), 1)
        self.assertEqual(_matches(firmas, SIN_CREWAI_PY), 0, "una clase propia llamada Agent no es CrewAI")
        self.assertIn("crewai", self.p["detection"]["manifest_dependency_names"])

    def test_C2_agentes_tareas_y_pasos_son_handlers(self):
        h = lambda pat: len(re.findall(pat, CREW_PY + FLOW_PY, re.M))
        self.assertEqual(h(r"^\s*@agent\b"), 2)
        self.assertEqual(h(r"^\s*@task\b"), 1)
        self.assertEqual(h(r"^\s*@start\("), 1)
        self.assertEqual(h(r"^\s*@listen\("), 1)
        self.assertEqual(h(r"^\s*@router\("), 1)
        self.assertTrue(all(any(re.search(x, pat) for pat in self.hints) for x in ("@agent", "@task", "@start", "@listen", "@router")))
        self.assertEqual(_matches(self.hints, SIN_CREWAI_PY), 0, "FastAPI y una clase Agent propia no producen handlers de CrewAI")

    def test_C3_crew_y_flow_son_comandos(self):
        self.assertEqual(len(re.findall(self.cli["MAP-CLI-CREWAI-CREW"]["pattern"], CREW_PY, re.M)), 2, "@crew y return Crew(")
        self.assertEqual(len(re.findall(self.cli["MAP-CLI-CREWAI-FLOW"]["pattern"], FLOW_PY, re.M)), 1)
        self.assertEqual(len(re.findall(self.cli["MAP-CLI-CREWAI-ENTRYPOINT"]["pattern"], FLOW_PY, re.M)), 2, "kickoff y plot")
        self.assertEqual(len(re.findall(self.cli["MAP-CLI-CREWAI-CREW"]["pattern"], SIN_CREWAI_PY, re.M)), 0)

    def test_C4_lo_que_leen_las_herramientas(self):
        r = self.lin["RULE-LIN-CREWAI-READS-FILE-TOOL"]
        self.assertEqual([m.group("source") for m in re.finditer(r["pattern"], CREW_PY)], ["job_description_example.md"])
        self.assertEqual(r["target_section"], "storage_locations")
        r = self.lin["RULE-LIN-CREWAI-READS-OPEN"]
        self.assertEqual([m.group("source") for m in re.finditer(r["pattern"], FLOW_PY)], ["meeting_notes.txt"], "open en modo w/a no es lectura")
        r = self.lin["RULE-LIN-CREWAI-WRITES-OPEN"]
        self.assertEqual([m.group("target") for m in re.finditer(r["pattern"], FLOW_PY)], ["x_post.txt", "new_tasks.csv"])
        self.assertEqual(r["edge_kind"], "writes")
        r = self.lin["RULE-LIN-CREWAI-READS-WEB-TOOL"]
        self.assertEqual(sorted(m.group("source") for m in re.finditer(r["pattern"], CREW_PY)), ["ScrapeWebsiteTool", "SerperDevTool"])
        self.assertEqual(r["target_section"], "external_sources")
        for rid, rr in self.lin.items():
            self.assertIn("classification_confidence", rr, rid)
            self.assertEqual(rr["edge_kind"], "writes" if rid.endswith("WRITES-OPEN") else "reads", rid)

    def test_C5_el_yaml_de_config_es_senal_de_dispatch(self):
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertGreaterEqual(_matches(senales, CREW_PY), 4, "agents_config x2, tasks_config, Process.hierarchical")
        self.assertGreaterEqual(_matches(senales, FLOW_PY), 1, "kickoff(inputs=")

    @unittest.skipUnless(os.path.isdir(BANCO), "banco agentes no clonado")
    def test_C6_conteos_de_referencia_sobre_el_banco(self):
        textos = []
        for root, dirs, files in os.walk(BANCO):
            dirs[:] = [d for d in dirs if d not in (".nexus", ".git", "node_modules", ".venv", "db")]
            textos += [io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files if f.endswith(".py")]
        todo = "\n".join(textos)
        n = lambda pat: len(re.findall(pat, todo, re.M))
        self.assertEqual(n(r"^\s*@agent\b"), 44); self.assertEqual(n(r"^\s*@task\b"), 53); self.assertEqual(n(r"^\s*@crew\b"), 21)
        self.assertEqual(n(self.cli["MAP-CLI-CREWAI-FLOW"]["pattern"]), 5)
        self.assertEqual(n(self.lin["RULE-LIN-CREWAI-READS-WEB-TOOL"]["pattern"]), 32)
        self.assertEqual(n(self.lin["RULE-LIN-CREWAI-READS-FILE-TOOL"]["pattern"]), 1)
        self.assertGreaterEqual(sum(1 for t in textos if _matches(self.p["detection"]["signature_patterns"], t)), 46)


if __name__ == "__main__":
    unittest.main(verbosity=1)
