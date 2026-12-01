"""
blockchain.py
=============
Proyecto final IH063 - Criptografía
"Base de datos encadenada con hash (mini-blockchain)"

Este módulo contiene toda la lógica criptográfica y de datos:

  * Bloque  -> representa un registro de la base de datos.
  * Cadena  -> lista ordenada de bloques con persistencia en JSON,
               alta de registros y verificación de integridad.

Fórmula del hash de cada bloque (SHA-256):

    hash_actual = SHA256( ID || timestamp || datos || prev_hash )

donde "||" es la concatenación. Para que la concatenación no sea ambigua
se usa el separador "|" entre campos (ver Bloque.contenido_a_hashear).
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime

# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------

# prev_hash del bloque génesis: 64 ceros (no existe un bloque anterior).
HASH_GENESIS = "0" * 64

# Separador entre campos al construir la cadena que se hashea.
SEPARADOR = "|"

# Formato de la marca de tiempo guardada en cada bloque.
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"


# --------------------------------------------------------------------------
# Función hash
# --------------------------------------------------------------------------

def sha256_hex(texto: str) -> str:
    """Devuelve el hash SHA-256 de `texto` (codificado en UTF-8) en hexadecimal."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# Bloque (registro)
# --------------------------------------------------------------------------

@dataclass
class Bloque:
    """Un registro de la base de datos encadenada.

    Atributos:
        id          Número de bloque (0 = génesis, luego 1, 2, 3...).
        timestamp   Fecha y hora de creación del registro.
        datos       Contenido del registro (p. ej. una transacción).
        prev_hash   hash_actual del bloque anterior.
        hash_actual Hash propio, calculado con calcular_hash().
    """
    id: int
    timestamp: str
    datos: str
    prev_hash: str
    hash_actual: str = ""

    def contenido_a_hashear(self) -> str:
        """Concatena ID || timestamp || datos || prev_hash con un separador.

        El separador evita ambigüedades: sin él, ID=1 y timestamp="2..." daría
        el mismo texto que ID=12 y timestamp="...".
        """
        return SEPARADOR.join([str(self.id), self.timestamp, self.datos, self.prev_hash])

    def calcular_hash(self) -> str:
        """Calcula el hash SHA-256 del bloque a partir de sus 4 campos."""
        return sha256_hex(self.contenido_a_hashear())

    def a_dict(self) -> dict:
        """Convierte el bloque a diccionario (para guardarlo en JSON)."""
        return asdict(self)

    @staticmethod
    def desde_dict(d: dict) -> "Bloque":
        """Reconstruye un bloque leído del archivo JSON."""
        return Bloque(
            id=int(d["id"]),
            timestamp=str(d["timestamp"]),
            datos=str(d["datos"]),
            prev_hash=str(d["prev_hash"]),
            hash_actual=str(d["hash_actual"]),
        )


# --------------------------------------------------------------------------
# Resultado de la verificación
# --------------------------------------------------------------------------

@dataclass
class Problema:
    """Una alteración detectada durante la verificación."""
    id_bloque: int
    tipo: str          # "HASH", "ENLACE", "SECUENCIA" o "GENESIS"
    detalle: str


@dataclass
class ResultadoVerificacion:
    """Resumen de verificar la cadena completa."""
    valida: bool
    total_bloques: int
    problemas: list

    @property
    def bloques_corruptos(self) -> list:
        """IDs de los bloques con algún problema, sin repetir y en orden."""
        return sorted({p.id_bloque for p in self.problemas})

    @property
    def primer_bloque_corrupto(self):
        """Primer punto de la cadena donde se rompe la integridad (o None)."""
        corruptos = self.bloques_corruptos
        return corruptos[0] if corruptos else None


# --------------------------------------------------------------------------
# Cadena (la "base de datos")
# --------------------------------------------------------------------------

class Cadena:
    """Base de datos encadenada con hash, persistida en un archivo JSON."""

    def __init__(self, ruta_archivo: str):
        self.ruta_archivo = ruta_archivo
        self.bloques: list[Bloque] = []
        self.cargar()

    # ---------------------------- Persistencia ----------------------------

    def cargar(self) -> None:
        """Lee los bloques desde el archivo. Si no existe, crea el génesis."""
        if not os.path.exists(self.ruta_archivo):
            self.bloques = [self._crear_genesis()]
            self.guardar()
            return

        with open(self.ruta_archivo, "r", encoding="utf-8") as f:
            contenido = json.load(f)  # puede lanzar json.JSONDecodeError
        self.bloques = [Bloque.desde_dict(d) for d in contenido["bloques"]]

    def guardar(self) -> None:
        """Escribe todos los bloques en el archivo JSON.

        Se escribe primero en un archivo temporal y luego se reemplaza el
        original, para no dejar el archivo a medias si el programa se cierra
        en mitad de la escritura.
        """
        carpeta = os.path.dirname(os.path.abspath(self.ruta_archivo))
        os.makedirs(carpeta, exist_ok=True)
        temporal = self.ruta_archivo + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(
                {"algoritmo": "SHA-256", "bloques": [b.a_dict() for b in self.bloques]},
                f, ensure_ascii=False, indent=2,
            )
        os.replace(temporal, self.ruta_archivo)

    # ------------------------------ Altas ---------------------------------

    @staticmethod
    def _ahora() -> str:
        return datetime.now().strftime(FORMATO_FECHA)

    def _crear_genesis(self) -> Bloque:
        """Bloque 0: no tiene anterior, así que su prev_hash son 64 ceros."""
        genesis = Bloque(0, self._ahora(), "Bloque génesis", HASH_GENESIS)
        genesis.hash_actual = genesis.calcular_hash()
        return genesis

    def agregar(self, datos: str) -> Bloque:
        """Agrega un registro al FINAL de la cadena y lo guarda en disco.

        El nuevo bloque toma como prev_hash el hash_actual del último bloque;
        así queda "encadenado" a toda la historia anterior.
        """
        datos = datos.strip()
        if not datos:
            raise ValueError("Los datos del registro no pueden estar vacíos.")

        ultimo = self.bloques[-1]
        nuevo = Bloque(
            id=ultimo.id + 1,
            timestamp=self._ahora(),
            datos=datos,
            prev_hash=ultimo.hash_actual,
        )
        nuevo.hash_actual = nuevo.calcular_hash()
        self.bloques.append(nuevo)
        self.guardar()
        return nuevo

    # --------------------------- Verificación -----------------------------

    def verificar(self) -> ResultadoVerificacion:
        """Recorre TODOS los bloques y revisa cuatro reglas:

        1. GENESIS   El bloque 0 debe tener prev_hash = 64 ceros.
        2. SECUENCIA Los IDs deben ser 0, 1, 2, ... sin huecos (detecta
                     bloques borrados, insertados o reordenados).
        3. HASH      El hash recalculado debe ser igual al hash guardado
                     (detecta cambios en id, timestamp, datos o prev_hash).
        4. ENLACE    prev_hash de cada bloque = hash_actual del anterior
                     (detecta a quien altera un bloque y recalcula su hash).

        No se detiene en el primer error: reporta todos los problemas.
        """
        problemas: list[Problema] = []

        if not self.bloques:
            problemas.append(Problema(-1, "GENESIS", "La cadena está vacía."))
            return ResultadoVerificacion(False, 0, problemas)

        for i, bloque in enumerate(self.bloques):
            # Regla 1: génesis
            if i == 0 and bloque.prev_hash != HASH_GENESIS:
                problemas.append(Problema(
                    bloque.id, "GENESIS",
                    "El bloque génesis no tiene prev_hash = 000...0.",
                ))

            # Regla 2: secuencia de IDs
            if bloque.id != i:
                problemas.append(Problema(
                    bloque.id, "SECUENCIA",
                    f"Se esperaba el ID {i} en la posición {i} y se encontró {bloque.id} "
                    "(¿bloque eliminado, insertado o reordenado?).",
                ))

            # Regla 3: hash propio
            recalculado = bloque.calcular_hash()
            if recalculado != bloque.hash_actual:
                problemas.append(Problema(
                    bloque.id, "HASH",
                    "El contenido no corresponde a su hash. "
                    f"Guardado: {bloque.hash_actual[:16]}...  "
                    f"Recalculado: {recalculado[:16]}...",
                ))

            # Regla 4: enlace con el anterior
            if i > 0:
                anterior = self.bloques[i - 1]
                if bloque.prev_hash != anterior.hash_actual:
                    problemas.append(Problema(
                        bloque.id, "ENLACE",
                        f"prev_hash ({bloque.prev_hash[:16]}...) no coincide con el "
                        f"hash del bloque {anterior.id} ({anterior.hash_actual[:16]}...).",
                    ))

        return ResultadoVerificacion(not problemas, len(self.bloques), problemas)

    # ---------------------- Simulación de ataques -------------------------
    # Estas funciones existen SOLO para la prueba de alteración (punto 4.4).
    # Modifican el archivo directamente, como lo haría un atacante, sin usar
    # agregar() y sin respetar el encadenamiento.

    def buscar(self, id_bloque: int) -> Bloque:
        for b in self.bloques:
            if b.id == id_bloque:
                return b
        raise KeyError(f"No existe el bloque con ID {id_bloque}.")

    def atacar_modificar(self, id_bloque: int, nuevos_datos: str) -> None:
        """Ataque 1: cambia los datos de un bloque y NO recalcula su hash."""
        self.buscar(id_bloque).datos = nuevos_datos
        self.guardar()

    def atacar_modificar_y_rehashear(self, id_bloque: int, nuevos_datos: str) -> None:
        """Ataque 2 (atacante "listo"): cambia los datos y recalcula el hash
        de ese bloque para que parezca válido. Aun así el bloque siguiente
        guarda el hash viejo en su prev_hash, así que el enlace se rompe."""
        bloque = self.buscar(id_bloque)
        bloque.datos = nuevos_datos
        bloque.hash_actual = bloque.calcular_hash()
        self.guardar()

    def atacar_eliminar(self, id_bloque: int) -> None:
        """Ataque 3: borra un bloque intermedio de la cadena."""
        self.bloques.remove(self.buscar(id_bloque))
        self.guardar()
