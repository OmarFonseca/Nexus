#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_perfil_kafka.py — el perfil python-kafka ve el topic o la cola cuando su nombre esta
literal, atribuye producir y consumir por la variable cuando no lo esta, marca el bucle de
consumo como worker, y no confunde un websocket con un productor.

Conteos de referencia medidos el 2026-09-07 con medir_perfil.py: confluent-kafka-python examples
(38 .py) 37 con firma, 2 topics literales, 14 productores, 11 consumidores, 21 escrituras,
17 lecturas, 29 bucles de poll; pika examples (34 .py) 33 con firma, 14 colas declaradas,
4 publicaciones y 6 consumos con nombre, 13 start_consuming.
Controles en 0: pyspark, mongo_flask, openai_sdk, anthropic_sdk, mcp, agentes. Los dos ultimos
atraparon `.send(` generico: `connection.send({...})` de websockets y
`anthropic.beta.sessions.events.send(id, ...)`.

USO
  python nexus/tools/tests/test_perfil_kafka.py
"""
import io
import os
import re
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFIL = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles", "python-kafka.yaml")
BANCOS = {"kafka": "C:/Proyectos_MOFV/Nexus_bancos/kafka", "pika": "C:/Proyectos_MOFV/Nexus_bancos/pika"}

KAFKA_PY = '''
from confluent_kafka import Producer, Consumer

def delivery_report(err, msg):
    print(msg.topic())

producer = Producer({"bootstrap.servers": "localhost:9092"})
producer.produce("ventas.crudas", key="k", value=v, callback=delivery_report)
producer.produce(topic=args.topic, value=serializado)

consumer = Consumer({"group.id": "grupo-1"})
consumer.subscribe(["ventas.crudas"])
consumer.subscribe([args.topic])

while True:
    msg = consumer.poll(1.0)
    if msg is None:
        continue
'''

PIKA_PY = '''
import pika

def on_message(ch, method, properties, body):
    ch.basic_ack(method.delivery_tag)

connection = pika.BlockingConnection()
channel = connection.channel()
channel.queue_declare(queue="pedidos", durable=True)
channel.basic_publish(
    exchange="",
    routing_key="pedidos",
    body=cuerpo,
)
channel.basic_consume("pedidos", on_message)
efimera = channel.queue_declare('', exclusive=True).method.queue
channel.start_consuming()
'''

SIN_KAFKA_PY = '''
import asyncio
import anthropic
from openai import AsyncOpenAI

client = AsyncOpenAI()

async def main(connection, session_id):
    await connection.send({"type": "response.create"})
    anthropic.beta.sessions.events.send(
        session_id,
        events=[{"type": "user_message"}],
    )
    queue = asyncio.Queue()
    await queue.put(1)
    item = await queue.get()
    return item
'''


def _n(pat, texto):
    return len(re.findall(pat, texto, re.M))


class TestPerfilKafka(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = yaml.safe_load(io.open(PERFIL, encoding="utf-8"))
        cls.firmas = cls.p["detection"]["signature_patterns"]
        cls.st = {r["rule_id"]: r for r in cls.p["inventory_rules"]["state_rules"]}
        cls.lin = {r["rule_id"]: r for r in cls.p["data_rules"]["lineage_rules"]}
        cls.ent = {r["rule_id"]: r for r in cls.p["data_rules"]["orm_rules"]["entity_table"]}
        cls.acc = {r["rule_id"]: r for r in cls.p["data_rules"]["orm_rules"]["access"]}
        cls.wrk = {r["rule_id"]: r for r in cls.p["map_hints"]["worker_patterns"]}

    def _nombres(self, tabla, rid, texto):
        return [next(v for v in m.groupdict().values() if v) for m in re.finditer(tabla[rid]["pattern"], texto, re.M)]

    def test_K1_firma_y_no_una_cola_de_asyncio(self):
        self.assertTrue(any(_n(f, KAFKA_PY) for f in self.firmas))
        self.assertTrue(any(_n(f, PIKA_PY) for f in self.firmas))
        self.assertEqual(sum(_n(f, SIN_KAFKA_PY) for f in self.firmas), 0, "asyncio.Queue no es una cola de mensajes")

    def test_K2_topic_y_cola_literales_son_unidades(self):
        self.assertEqual(self._nombres(self.st, "RULE-ST-KAFKA-TOPIC", KAFKA_PY), ["ventas.crudas", "ventas.crudas"],
                         "produce y subscribe con nombre literal; args.topic no")
        self.assertEqual(self._nombres(self.st, "RULE-ST-AMQP-QUEUE", PIKA_PY), ["pedidos", "pedidos"],
                         "queue_declare('') es anonima: la nombra el broker, no el repo")
        for r in self.st.values():
            self.assertEqual(r["state_kind"], "collection")

    def test_K3_aristas_con_nombre(self):
        self.assertEqual(self._nombres(self.lin, "RULE-LIN-KAFKA-WRITES", KAFKA_PY), ["ventas.crudas"])
        self.assertEqual(self._nombres(self.lin, "RULE-LIN-KAFKA-READS", KAFKA_PY), ["ventas.crudas"])
        self.assertEqual(self._nombres(self.lin, "RULE-LIN-AMQP-WRITES", PIKA_PY), ["pedidos"], "routing_key cae tres renglones despues de basic_publish(")
        self.assertEqual(self._nombres(self.lin, "RULE-LIN-AMQP-READS", PIKA_PY), ["pedidos"])

    def test_K4_sin_nombre_se_atribuye_por_la_variable(self):
        self.assertEqual(self._nombres(self.ent, "RULE-ORM-ENT-KAFKA-PRODUCER", KAFKA_PY), ["producer"])
        self.assertEqual(self._nombres(self.ent, "RULE-ORM-ENT-KAFKA-CONSUMER", KAFKA_PY), ["consumer"])
        self.assertEqual(self._nombres(self.ent, "RULE-ORM-ENT-AMQP-CHANNEL", PIKA_PY), ["channel"])
        for r in self.ent.values():
            self.assertEqual(r["default_table"], "entity_name", "la unidad es el productor o la cola, no una tabla")
        ent = lambda m: m.group("entity") or m.group("entity2")
        self.assertEqual([ent(m) for m in re.finditer(self.acc["RULE-ORM-W-KAFKA"]["pattern"], KAFKA_PY, re.M)], ["producer", "producer"])
        self.assertEqual([m.group("entity") for m in re.finditer(self.acc["RULE-ORM-R-KAFKA"]["pattern"], KAFKA_PY, re.M)], ["consumer", "consumer"])
        senales = self.p["discover_hints"]["dynamic_dispatch_signals"]
        self.assertGreaterEqual(sum(_n(s, KAFKA_PY) for s in senales), 4, "args.topic en produce y en subscribe, group.id, bootstrap.servers")

    def test_K5_el_consumidor_es_un_worker_y_el_websocket_no_es_kafka(self):
        self.assertEqual(_n(self.wrk["MAP-WRK-KAFKA-POLL-LOOP"]["pattern"], KAFKA_PY), 1)
        self.assertEqual(_n(self.wrk["MAP-WRK-AMQP-START-CONSUMING"]["pattern"], PIKA_PY), 1)
        self.assertEqual(self.p["map_hints"]["cli_patterns"], [], "un consumidor no es un cli")
        for tabla in (self.st, self.lin, self.ent):
            for rid, r in tabla.items():
                self.assertEqual(_n(r["pattern"], SIN_KAFKA_PY), 0, "%s dispara sin Kafka" % rid)
        for rid, r in self.acc.items():
            self.assertEqual(_n(r["pattern"], SIN_KAFKA_PY), 0,
                             "%s: connection.send({...}) y beta.sessions.events.send(id, ...) no son producir" % rid)

    @unittest.skipUnless(all(os.path.isdir(b) for b in BANCOS.values()), "bancos de kafka no clonados")
    def test_K6_conteos_de_referencia_sobre_los_bancos(self):
        def textos(raiz):
            out = []
            for root, dirs, files in os.walk(raiz):
                dirs[:] = [d for d in dirs if d not in (".git", ".nexus")]
                out += [io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files if f.endswith(".py")]
            return out
        k, pk = textos(BANCOS["kafka"]), textos(BANCOS["pika"])
        n = lambda pat, ts: sum(_n(pat, t) for t in ts)
        firma = lambda ts: sum(1 for t in ts if any(re.search(f, t, re.M) for f in self.firmas))
        self.assertEqual((firma(k), firma(pk)), (37, 33))
        self.assertEqual(n(self.st["RULE-ST-KAFKA-TOPIC"]["pattern"], k), 2)
        self.assertEqual(n(self.ent["RULE-ORM-ENT-KAFKA-PRODUCER"]["pattern"], k), 14)
        self.assertEqual(n(self.ent["RULE-ORM-ENT-KAFKA-CONSUMER"]["pattern"], k), 11)
        self.assertEqual(n(self.acc["RULE-ORM-W-KAFKA"]["pattern"], k), 21)
        self.assertEqual(n(self.wrk["MAP-WRK-KAFKA-POLL-LOOP"]["pattern"], k), 29)
        self.assertEqual(n(self.st["RULE-ST-AMQP-QUEUE"]["pattern"], pk), 14)
        self.assertEqual(n(self.lin["RULE-LIN-AMQP-WRITES"]["pattern"], pk), 4)
        self.assertEqual(n(self.wrk["MAP-WRK-AMQP-START-CONSUMING"]["pattern"], pk), 13)


if __name__ == "__main__":
    unittest.main(verbosity=1)
