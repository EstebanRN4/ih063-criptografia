"""
Pruebas automáticas de la mini-blockchain.
Ejecutar:  python3 -m unittest -v test_blockchain.py
"""

import json
import os
import tempfile
import unittest

from blockchain import Cadena, HASH_GENESIS, sha256_hex


class PruebasCadena(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = os.path.join(self.dir.name, "cadena.json")
        self.cadena = Cadena(self.ruta)
        for datos in ["Ana paga $100 a Luis", "Luis paga $40 a Eva", "Eva paga $10 a Ana"]:
            self.cadena.agregar(datos)

    def tearDown(self):
        self.dir.cleanup()

    def tipos(self, res):
        return {(p.id_bloque, p.tipo) for p in res.problemas}

    # --- Hash y encadenamiento ---------------------------------------------

    def test_sha256_vector_conocido(self):
        # Vector de prueba oficial de SHA-256 para "abc".
        self.assertEqual(
            sha256_hex("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_genesis(self):
        g = self.cadena.bloques[0]
        self.assertEqual(g.id, 0)
        self.assertEqual(g.prev_hash, HASH_GENESIS)

    def test_hash_formula(self):
        b = self.cadena.bloques[1]
        esperado = sha256_hex(f"{b.id}|{b.timestamp}|{b.datos}|{b.prev_hash}")
        self.assertEqual(b.hash_actual, esperado)

    def test_encadenamiento(self):
        for anterior, actual in zip(self.cadena.bloques, self.cadena.bloques[1:]):
            self.assertEqual(actual.prev_hash, anterior.hash_actual)
            self.assertEqual(actual.id, anterior.id + 1)

    def test_cadena_valida(self):
        self.assertTrue(self.cadena.verificar().valida)

    def test_datos_vacios(self):
        with self.assertRaises(ValueError):
            self.cadena.agregar("   ")

    # --- Persistencia --------------------------------------------------------

    def test_persistencia(self):
        reabierta = Cadena(self.ruta)
        self.assertEqual(len(reabierta.bloques), 4)
        self.assertEqual(reabierta.bloques[-1].datos, "Eva paga $10 a Ana")
        self.assertTrue(reabierta.verificar().valida)

    # --- Detección de alteraciones ------------------------------------------

    def test_modificar_datos_sin_rehash(self):
        self.cadena.atacar_modificar(2, "Luis paga $4000 a Eva")
        res = Cadena(self.ruta).verificar()
        self.assertFalse(res.valida)
        self.assertIn((2, "HASH"), self.tipos(res))
        self.assertEqual(res.primer_bloque_corrupto, 2)

    def test_modificar_con_rehash_rompe_enlace(self):
        self.cadena.atacar_modificar_y_rehashear(1, "Ana paga $1 a Luis")
        res = Cadena(self.ruta).verificar()
        self.assertFalse(res.valida)
        # El bloque 1 parece correcto por sí solo, pero el 2 ya no apunta a él.
        self.assertNotIn((1, "HASH"), self.tipos(res))
        self.assertIn((2, "ENLACE"), self.tipos(res))

    def test_eliminar_bloque(self):
        self.cadena.atacar_eliminar(2)
        res = Cadena(self.ruta).verificar()
        self.assertFalse(res.valida)
        self.assertIn((3, "SECUENCIA"), self.tipos(res))
        self.assertIn((3, "ENLACE"), self.tipos(res))

    def test_editar_archivo_a_mano(self):
        # Simula a alguien que abre el JSON en un editor de texto.
        with open(self.ruta, encoding="utf-8") as f:
            contenido = json.load(f)
        contenido["bloques"][3]["timestamp"] = "2020-01-01 00:00:00"
        with open(self.ruta, "w", encoding="utf-8") as f:
            json.dump(contenido, f)
        res = Cadena(self.ruta).verificar()
        self.assertIn((3, "HASH"), self.tipos(res))

    def test_modificar_genesis(self):
        self.cadena.bloques[0].prev_hash = "f" * 64
        res = self.cadena.verificar()
        self.assertIn((0, "GENESIS"), self.tipos(res))
        self.assertIn((0, "HASH"), self.tipos(res))

    def test_reporta_todos_los_problemas(self):
        self.cadena.atacar_modificar(1, "falso 1")
        self.cadena.atacar_modificar(3, "falso 3")
        res = self.cadena.verificar()
        self.assertEqual(res.bloques_corruptos, [1, 3])


if __name__ == "__main__":
    unittest.main()
