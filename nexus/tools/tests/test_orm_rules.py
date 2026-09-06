#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_orm_rules.py — las `orm_rules` de los perfiles ORM resuelven los tres saltos sobre codigo
real (contrato §2, MAP 4b.2b), y no se disparan con getters.

Los fixtures son fragmentos de spring-petclinic (JPA) y de un esquema Prisma tipico. Medido el
2026-09-06 con el ensayo mecanico sobre el repo entero: `owners` la escriben OwnerController:84,159,
PetController:126,199 y VisitController:109 — la verdad de referencia de EVAL_pipeline-repo-nuevo.md.

USO
  python nexus/tools/tests/test_orm_rules.py
"""
import io
import os
import re
import sys
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
PERFILES = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "stack_profiles")

OWNER_JAVA = '''
@Entity
@Table(name = "owners")
public class Owner extends Person {
	@Column(name = "address")
	private String address;
}
'''
PET_JAVA = '''
@Entity
public class PetType extends NamedEntity {
}
'''
REPO_JAVA = '''
public interface OwnerRepository extends JpaRepository<Owner, Integer> {
	Page<Owner> findByLastNameStartingWith(String lastName, Pageable pageable);
}
interface VetRepository extends Repository<Vet, Integer> {
	Collection<Vet> findAll() throws DataAccessException;
}
'''
CONTROLLER_JAVA = '''
class OwnerController {
	private final OwnerRepository owners;
	public OwnerController(OwnerRepository owners) { this.owners = owners; }
	public String processCreationForm(Owner owner) {
		String name = owner.getFirstName();
		this.owners.save(owner);
		return "redirect";
	}
	public Owner findOwner(int ownerId) {
		return this.owners.findById(ownerId).orElseThrow();
	}
}
'''
PRISMA_SCHEMA = '''
model Owner {
  id   Int    @id
  name String
  @@map("owners")
}
model Visit {
  id Int @id
}
'''
PRISMA_TS = '''
const o = await prisma.owner.create({ data: { name } });
const v = await prisma.visit.findMany({ where: { ownerId: o.id } });
'''


def perfil(nombre):
    return yaml.safe_load(io.open(os.path.join(PERFILES, nombre), encoding="utf-8"))


def matches(patron, texto):
    return list(re.finditer(patron, texto))


class TestJpa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orm = perfil("orm-jpa.yaml")["data_rules"]["orm_rules"]

    def test_J1_entidad_a_tabla_con_y_sin_table(self):
        con, sin = self.orm["entity_table"]
        m = matches(con["pattern"], OWNER_JAVA)[0]
        self.assertEqual((m.group("entity"), m.group("target")), ("Owner", "owners"))
        m2 = matches(sin["pattern"], PET_JAVA)[0]
        self.assertEqual(m2.group("entity"), "PetType")
        self.assertEqual(sin["default_table"], "entity_name")
        self.assertEqual(matches(sin["pattern"], OWNER_JAVA), [], "con @Table no aplica la regla sin nombre")

    def test_J2_repositorio_a_entidad_incluye_Repository_a_secas(self):
        r = self.orm["repository_entity"][0]
        pares = {m.group("repo"): m.group("entity") for m in matches(r["pattern"], REPO_JAVA)}
        self.assertEqual(pares, {"OwnerRepository": "Owner", "VetRepository": "Vet"})

    def test_J3_accesos_escriben_y_leen_y_los_getters_no(self):
        w, rd = self.orm["access"]
        ws = [(m.group("repo"), CONTROLLER_JAVA[:m.start()].count("\n") + 1) for m in matches(w["pattern"], CONTROLLER_JAVA)]
        rs = [(m.group("repo"), CONTROLLER_JAVA[:m.start()].count("\n") + 1) for m in matches(rd["pattern"], CONTROLLER_JAVA)]
        self.assertEqual(ws, [("owners", 7)])
        self.assertEqual(rs, [("owners", 11)])
        self.assertFalse(any(v == "owner" for v, _ in rs), "owner.getFirstName() es un getter, no una lectura")
        tipos = dict(re.findall(r"(\w+Repository)\s+(\w+)\s*[;,)=]", CONTROLLER_JAVA))
        self.assertEqual({v: k for k, v in tipos.items()}["owners"], "OwnerRepository", "la variable resuelve a su tipo en el mismo archivo")


class TestPrisma(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = perfil("orm-prisma.yaml")
        cls.orm = cls.p["data_rules"]["orm_rules"]

    def test_P1_modelo_a_tabla_con_y_sin_map(self):
        con, sin = self.orm["entity_table"]
        m = matches(con["pattern"], PRISMA_SCHEMA)[0]
        self.assertEqual((m.group("entity"), m.group("target")), ("Owner", "owners"))
        self.assertEqual([m.group("entity") for m in matches(sin["pattern"], PRISMA_SCHEMA)], ["Visit"])

    def test_P2_accesos(self):
        w, rd = self.orm["access"]
        self.assertEqual([m.group("entity") for m in matches(w["pattern"], PRISMA_TS)], ["owner"])
        self.assertEqual([m.group("entity") for m in matches(rd["pattern"], PRISMA_TS)], ["visit"])

    def test_P3_declara_las_tablas_como_unidades(self):
        st = self.p["inventory_rules"]["state_rules"][0]
        self.assertEqual([m.group("name") for m in re.finditer(st["pattern"], PRISMA_SCHEMA, re.M)], ["Owner", "Visit"])


class TestIndice(unittest.TestCase):
    def test_I1_los_dos_perfiles_estan_en_el_indice_y_son_aditivos(self):
        idx = perfil("_index.yaml")
        por_id = {p["profile_id"]: p for p in idx["profiles"]}
        for pid in ("orm-jpa", "orm-prisma"):
            self.assertIn(pid, por_id)
            self.assertEqual(por_id[pid]["composition"], "additive")
            self.assertTrue(os.path.isfile(os.path.join(PERFILES, por_id[pid]["file"])))

    def test_I2_sql_escanea_codigo_con_sql_embebido(self):
        ext = perfil("sql.yaml")["data_rules"]["scan_extensions"]
        for e in (".xml", ".java", ".py", ".cs"):
            self.assertIn(e, ext)


if __name__ == "__main__":
    unittest.main(verbosity=1)
