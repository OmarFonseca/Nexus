#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_ml.py — el perfil python-ml ve el modelo cuando tiene nombre registrado o archivo
literal, lo que se carga del registro, del disco o del Hub, el entrenamiento como comando; y no
confunde `df.to_csv` ni un `load_dataset("csv")` con una fuente.

Conteos de referencia medidos el 2026-09-07 con medir_perfil.py: mlflow/mlflow examples (188
archivos, celdas incluidas) 178 con firma, 11 modelos registrados, 2 cargas de archivo, 4 del
Hub, 2 datasets, 17 entrypoints; transformers examples/pytorch (59 .py) 54 con firma, 11
datasets, 70 rutas por variable, 47 entrypoints.
Controles en 0: pyspark, mongo_flask, kafka, openai_sdk.
ROJO atrapado: `load_dataset("csv"|"json"|"imagefolder")` daba 17 falsos — es el FORMATO del
archivo local, no un dataset del Hub.

USO
  python nexus/tools/tests/test_perfil_ml.py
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

PERFIL = os.path.join(os.path.dirname(TOOLS), "stack_profiles", "python-ml.yaml")
BANCOS = {"mlflow_ex": "C:/Proyectos_MOFV/Nexus_bancos/mlflow_ex", "hf_ex": "C:/Proyectos_MOFV/Nexus_bancos/hf_ex"}

TRAIN_PY = '''
import argparse
import joblib
import mlflow
import mlflow.sklearn
from sklearn.linear_model import ElasticNet

def compute_metrics(pred):
    return {"rmse": rmse(pred)}

def main(args):
    modelo = ElasticNet(alpha=args.alpha)
    modelo.fit(X, y)
    with mlflow.start_run():
        mlflow.sklearn.log_model(modelo, "model", registered_model_name="ElasticnetWineModel")
    joblib.dump(modelo, "artefactos/elasticnet.pkl")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--alpha", type=float)
    main(parser.parse_args())
'''

HF_PY = '''
import torch
from datasets import load_dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, HfArgumentParser, Trainer

def preprocess_function(ejemplos):
    return tok(ejemplos["texto"])

def entrenar(args):
    datos = load_dataset("nyu-mll/glue", "mrpc")
    locales = load_dataset("csv", data_files={"train": args.train_file})
    modelo = AutoModelForSequenceClassification.from_pretrained("distilbert-base-uncased")
    otro = AutoModelForSequenceClassification.from_pretrained(args.model_name_or_path)
    trainer = Trainer(model=modelo, compute_metrics=compute_metrics)
    trainer.train()
    modelo.save_pretrained(args.output_dir)
    torch.save(modelo.state_dict(), "checkpoints/final.pt")

if __name__ == "__main__":
    entrenar(HfArgumentParser(Args).parse_args_into_dataclasses()[0])
'''

INFER_PY = '''
import mlflow.pyfunc

modelo = mlflow.pyfunc.load_model("models:/ElasticnetWineModel/Production")
local = mlflow.sklearn.load_model("/tmp/sk_model_01")
'''

SIN_ML_PY = '''
import json
import pandas as pd

df = pd.read_csv("ventas.csv")
df.to_csv("salida.csv", index=False)
with open("config.json") as f:
    cfg = json.load(f)

class Modelo:
    def save(self, destino):
        with open(destino, "w") as f:
            f.write("x")

Modelo().save("reporte.txt")
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilMl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.st = {r["rule_id"]: r for r in cls.p["inventory_rules"]["state_rules"]}
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.cli = {r["rule_id"]: r for r in cls.p["map_hints"]["cli_patterns"]}
        cls.tpl = cls.p["data_rules"]["template_rules"][0]

    def _nom(self, tabla, rid, texto):
        return [next(v for v in m.groupdict().values() if v) for m in re.finditer(tabla[rid]["pattern"], texto, re.M)]

    def test_L1_firma_y_no_pandas_solo(self):
        self.assertTrue(any(_n(f, TRAIN_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, HF_PY) for f in self.firmas))
        self.assertEqual(sum(_n(f, SIN_ML_PY) for f in self.firmas), 0, "pandas y json no son un stack de ML")

    def test_L2_el_modelo_registrado_y_el_archivo_son_unidades(self):
        self.assertEqual(self._nom(self.st, "RULE-ST-ML-REGISTERED-MODEL", TRAIN_PY), ["ElasticnetWineModel"])
        self.assertEqual(self._nom(self.st, "RULE-ST-ML-SAVED-FILE", TRAIN_PY), ["artefactos/elasticnet.pkl"])
        self.assertEqual(self._nom(self.st, "RULE-ST-ML-SAVED-FILE", HF_PY), ["checkpoints/final.pt"])
        for r in self.st.values():
            self.assertEqual(r["state_kind"], "model")
        self.assertEqual(self._nom(self.st, "RULE-ST-ML-SAVED-FILE", SIN_ML_PY), [], "Modelo().save('reporte.txt') no tiene extension de modelo")

    def test_L3_guardar_escribe_y_cargar_lee(self):
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-WRITES-REGISTERED", TRAIN_PY), ["ElasticnetWineModel"])
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-WRITES-FILE", TRAIN_PY), ["artefactos/elasticnet.pkl"])
        self.assertEqual(self.lin["RULE-LIN-ML-WRITES-FILE"]["target_section"], "storage_locations")
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-READS-REGISTRY", INFER_PY), ["ElasticnetWineModel"], "models:/<nombre>/<stage>")
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-READS-FILE", INFER_PY), ["/tmp/sk_model_01"], "la URI del registro no cuenta como archivo")
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-READS-HUB", HF_PY), ["distilbert-base-uncased"], "from_pretrained(args...) no es un id literal")

    def test_L4_dataset_del_hub_pero_no_el_formato(self):
        self.assertEqual(self._nom(self.lin, "RULE-LIN-ML-READS-DATASET", HF_PY), ["nyu-mll/glue"],
                         "load_dataset('csv', data_files=...) nombra el formato, no un dataset")
        self.assertEqual(self.lin["RULE-LIN-ML-READS-DATASET"]["target_section"], "external_sources")

    def test_L5_entrenamiento_como_comando_y_la_ruta_por_variable(self):
        # El parser NO se declara en este perfil: `MAP-CLI-PY-ARGPARSE` del base ya matchea
        # `ArgumentParser\(`, incluido `HfArgumentParser(`. Declararlo otra vez era duplicar.
        base = yaml.safe_load(io.open(os.path.join(os.path.dirname(PERFIL), "python.yaml"), encoding="utf-8"))
        argparse_base = next(r for r in base["map_hints"]["cli_patterns"] if r["rule_id"] == "MAP-CLI-PY-ARGPARSE")
        self.assertEqual(_n(argparse_base["pattern"], TRAIN_PY), 1)
        self.assertEqual(_n(argparse_base["pattern"], HF_PY), 1, "HfArgumentParser cae dentro de ArgumentParser(")
        self.assertNotIn("MAP-CLI-ML-ARGPARSE-ENTRY", self.cli, "no duplicar lo que el perfil base ya cubre")
        self.assertEqual([m.group("var") for m in re.finditer(self.tpl["placeholder_pattern"], HF_PY, re.M)], ["args.output_dir"])
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertEqual(sum(_n(s, HF_PY) for s in senales), 2, "save_pretrained y from_pretrained con args.*: la ruta del artefacto no vive en el repo")
        handlers = self.p["inventory_rules"]["handler_hint_patterns"]
        self.assertEqual(sorted(m.group("name") for h in handlers for m in re.finditer(h, HF_PY + TRAIN_PY, re.M)),
                         ["compute_metrics", "preprocess_function"])

    def test_L6_un_repo_de_pandas_no_produce_nada(self):
        for tabla in (self.st, self.lin):
            for rid, r in tabla.items():
                self.assertEqual(_n(r["pattern"], SIN_ML_PY), 0, "%s dispara sobre pandas y open()" % rid)
        self.assertEqual(_n(self.cli["MAP-CLI-ML-HYDRA"]["pattern"], SIN_ML_PY), 0)

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos de ML no clonados")
    def test_L7_conteos_de_referencia_sobre_los_bancos(self):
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
        ml, hf = textos(BANCOS["mlflow_ex"]), textos(BANCOS["hf_ex"])
        n = lambda pat, ts: sum(_n(pat, t) for t in ts)
        firma = lambda ts: sum(1 for t in ts if any(re.search(f, t, re.M) for f in self.firmas))
        self.assertEqual((firma(ml), firma(hf)), (178, 54))
        self.assertEqual(n(self.st["RULE-ST-ML-REGISTERED-MODEL"]["pattern"], ml), 11)
        self.assertEqual(n(self.lin["RULE-LIN-ML-READS-HUB"]["pattern"], ml), 4)
        self.assertEqual(n(self.lin["RULE-LIN-ML-READS-DATASET"]["pattern"], ml), 2)
        self.assertEqual(n(self.lin["RULE-LIN-ML-READS-DATASET"]["pattern"], hf), 11, "17 con los formatos genericos incluidos")
        self.assertEqual(n(self.cli["MAP-CLI-ML-HYDRA"]["pattern"], ml), 0, "mlflow examples no usa hydra; el parser lo cuenta el perfil base")
        self.assertEqual(n(self.tpl["placeholder_pattern"], hf), 70)


if __name__ == "__main__":
    unittest.main(verbosity=1)
