#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_nosql.py — el perfil nosql-vector ve colecciones, tablas e indices con nombre como
unidades `collection`, atribuye escrituras y lecturas por la llamada que las nombra o por la
variable que guarda el cliente (orm_rules), y NO confunde un dict, os.environ ni str.find con
un almacen.

Conteos de referencia medidos el 2026-09-06 con medir_perfil.py: flask-pymongo-example (7 .py)
11 db.movies.*, 3 escrituras a comments, 8 lecturas de movies; pinecone-io/examples (24 .py +
199 .ipynb por celdas) 11 Index/create_index con nombre en 7 archivos, 5 `index = pc.Index("x")`.
La primera version de entity_table para Mongo aceptaba cualquier `x = y["k"]`: 74 falsos en
pinecone-io y 37 en open_deep_research, que no usa Mongo (N5 lo atrapa).

USO
  python nexus/tools/tests/test_perfil_nosql.py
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

PERFIL = os.path.join(os.path.dirname(TOOLS), "stack_profiles", "nosql-vector.yaml")
BANCOS = {"mongo_flask": "C:/Proyectos_MOFV/Nexus_bancos/mongo_flask", "pinecone": "C:/Proyectos_MOFV/Nexus_bancos/pinecone"}

MONGO_PY = '''
from pymongo import MongoClient
from mongoengine import Document

client = MongoClient(uri)
db = client["sample_mflix"]
comentarios = client["sample_mflix"]["comments"]
db.movies.find_one({"_id": id})
db.movies.aggregate(pipeline)
db["users"].insert_one({"name": n})
comentarios.insert_one({"text": t})
comentarios.find({"movie_id": m})
usuarios = db.get_collection("users")
usuarios.update_one({"_id": i}, {"$set": {"x": 1}})

class Pelicula(Document):
    titulo = StringField()
'''

VECTOR_PY = '''
import boto3
import redis
import weaviate
from pinecone import Pinecone
from elasticsearch import Elasticsearch
from pymilvus import Collection
import chromadb

pc = Pinecone(api_key=key)
pc.create_index(name="semantic-search", dimension=1536)
index = pc.Index("semantic-search")
index.upsert(vectors=batch)
res = index.query(vector=q, top_k=5)
dyn = boto3.resource("dynamodb")
pedidos = dyn.Table("pedidos")
pedidos.put_item(Item=item)
pedidos.query(KeyConditionExpression=k)
es = Elasticsearch(hosts)
es.index(index="productos", document=doc)
hits = es.search(index="productos", query=q)
wc = weaviate.connect_to_local()
articulos = wc.collections.get("Articulo")
articulos.data.insert(props)
articulos.query.near_text(query="x")
col = Collection("embeddings_docs")
cache = redis.Redis(host="localhost", db=1)
cache.hset("user:1", mapping=data)
cache.hgetall("user:1")
chroma = chromadb.Client()
faq = chroma.get_or_create_collection("faq")
faq.upsert(ids=ids, documents=docs)
'''

SIN_NOSQL_PY = '''
import os
import pandas as pd
from sqlalchemy.orm import Session

row = {"_id": 1, "source": "x"}
a = row["_id"]
fuente = row["source"]
key = os.environ.get("API_KEY")
df = pd.read_csv("x.csv")
sub = df.query("a > 1")
pos = "hola mundo".find("m")
done = set()
done.add(1)
session = Session()
q = session.query(User).all()
config = {"index": "x"}
nombre = config.get("index")
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilNosql(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.st = {r["rule_id"]: r for r in cls.p["inventory_rules"]["state_rules"]}
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.ent = {r["rule_id"]: r for r in cls.p["data_rules"]["orm_rules"]["entity_table"]}
        cls.acc = {r["rule_id"]: r for r in cls.p["data_rules"]["orm_rules"]["access"]}

    def _nombres(self, rid, texto, tabla=None):
        out = []
        for m in re.finditer((tabla or self.st)[rid]["pattern"], texto, re.M):
            out.append(next(v for k, v in m.groupdict().items() if v))
        return out

    def test_V1_firma_y_no_pandas(self):
        self.assertTrue(any(_n(f, MONGO_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, VECTOR_PY) for f in self.firmas))
        self.assertFalse(any(_n(f, SIN_NOSQL_PY) for f in self.firmas))
        for r in self.st.values():
            self.assertEqual(r["state_kind"], "collection")

    def test_V2_colecciones_de_mongo(self):
        self.assertEqual(sorted(set(self._nombres("RULE-ST-NOSQL-MONGO-ATTR", MONGO_PY))), ["movies"])
        self.assertEqual(sorted(set(self._nombres("RULE-ST-NOSQL-MONGO-ITEM", MONGO_PY))), ["users"])
        self.assertEqual(self._nombres("RULE-ST-NOSQL-MONGOENGINE-DOC", MONGO_PY), ["Pelicula"])
        self.assertEqual(self._nombres("RULE-LIN-NOSQL-MONGO-WRITES", MONGO_PY, self.lin), ["users"])
        self.assertEqual(self._nombres("RULE-LIN-NOSQL-MONGO-READS", MONGO_PY, self.lin), ["movies", "movies"])

    def test_V3_tablas_indices_y_colecciones_vectoriales(self):
        self.assertEqual(self._nombres("RULE-ST-NOSQL-DYNAMO-TABLE", VECTOR_PY), ["pedidos"])
        self.assertEqual(sorted(set(self._nombres("RULE-ST-NOSQL-ELASTIC-INDEX", VECTOR_PY))), ["productos"])
        self.assertEqual(self._nombres("RULE-ST-NOSQL-PINECONE-INDEX", VECTOR_PY), ["semantic-search", "semantic-search"])
        self.assertEqual(self._nombres("RULE-ST-NOSQL-VECTOR-COLLECTION", VECTOR_PY), ["Articulo", "embeddings_docs", "faq"])
        self.assertEqual(self._nombres("RULE-LIN-NOSQL-ELASTIC-WRITES", VECTOR_PY, self.lin), ["productos"])
        self.assertEqual(self._nombres("RULE-LIN-NOSQL-ELASTIC-READS", VECTOR_PY, self.lin), ["productos"])

    def test_V4_la_variable_resuelve_a_la_coleccion(self):
        def pares(rid, texto):
            out = []
            for m in re.finditer(self.ent[rid]["pattern"], texto, re.M):
                g = m.groupdict()
                out.append((g.get("entity") or g.get("entity2"), g.get("target") or g.get("target2")))
            return out
        self.assertEqual(pares("RULE-ORM-ENT-NOSQL-MONGO-COLL", MONGO_PY), [("comentarios", "comments"), ("usuarios", "users")])
        self.assertEqual(pares("RULE-ORM-ENT-NOSQL-DYNAMO-TABLE", VECTOR_PY), [("pedidos", "pedidos")])
        self.assertEqual(pares("RULE-ORM-ENT-NOSQL-PINECONE-INDEX", VECTOR_PY), [("index", "semantic-search")])
        self.assertEqual(pares("RULE-ORM-ENT-NOSQL-VECTOR-COLL", VECTOR_PY), [("articulos", "Articulo"), ("col", "embeddings_docs"), ("faq", "faq")])
        self.assertEqual(pares("RULE-ORM-ENT-NOSQL-REDIS-CLIENT", VECTOR_PY), [("cache", None)])
        self.assertEqual(self.ent["RULE-ORM-ENT-NOSQL-REDIS-CLIENT"]["default_table"], "entity_name")
        ent = lambda m: m.group("entity") or m.group("entity2")
        w = [ent(m) for m in re.finditer(self.acc["RULE-ORM-W-NOSQL"]["pattern"], VECTOR_PY)]
        r = [ent(m) for m in re.finditer(self.acc["RULE-ORM-R-NOSQL"]["pattern"], VECTOR_PY)]
        self.assertEqual(w, ["index", "pedidos", "articulos", "cache", "faq"], "articulos.data.insert cuenta como escritura de Weaviate")
        self.assertEqual(r, ["index", "pedidos", "articulos", "cache"], "articulos.query.near_text: la variable es articulos, no query")

    def test_V5_un_dict_environ_o_str_no_son_un_almacen(self):
        for rid, r in list(self.st.items()) + list(self.lin.items()) + list(self.ent.items()):
            self.assertEqual(_n(r["pattern"], SIN_NOSQL_PY), 0, "%s dispara sobre codigo sin NoSQL" % rid)
        self.assertEqual(_n(self.acc["RULE-ORM-W-NOSQL"]["pattern"], SIN_NOSQL_PY), 0, "done.add y config.get no son escrituras")
        sueltos = [m.group("entity") for m in re.finditer(self.acc["RULE-ORM-R-NOSQL"]["pattern"], SIN_NOSQL_PY)]
        self.assertEqual(sueltos, ["df", "session"], "df.query y session.query NO resuelven por entity_table y MAP los descarta contando")

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos nosql no clonados")
    def test_V6_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".nexus", ".git", "node_modules", ".ipynb_checkpoints")]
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
        n = lambda pat, ts: sum(_n(pat, t) for t in ts)
        mf, pc = textos(BANCOS["mongo_flask"]), textos(BANCOS["pinecone"])
        self.assertEqual(n(self.st["RULE-ST-NOSQL-MONGO-ATTR"]["pattern"], mf), 11)
        self.assertEqual(n(self.lin["RULE-LIN-NOSQL-MONGO-WRITES"]["pattern"], mf), 3)
        self.assertEqual(n(self.lin["RULE-LIN-NOSQL-MONGO-READS"]["pattern"], mf), 8)
        self.assertEqual(n(self.st["RULE-ST-NOSQL-PINECONE-INDEX"]["pattern"], pc), 11)
        self.assertEqual(n(self.ent["RULE-ORM-ENT-NOSQL-PINECONE-INDEX"]["pattern"], pc), 5)
        self.assertEqual(n(self.ent["RULE-ORM-ENT-NOSQL-MONGO-COLL"]["pattern"], pc), 0, "pinecone-io no usa Mongo: antes 74 falsos")


if __name__ == "__main__":
    unittest.main(verbosity=1)
