"""
main.py
=======
Interfaz de consola de la mini-blockchain.

Uso interactivo (menú):
    python3 main.py

Uso por comandos (útil para la demostración):
    python3 main.py agregar "Ana transfiere $500 a Luis"
    python3 main.py mostrar
    python3 main.py verificar
    python3 main.py atacar 2 "Ana transfiere $5 a Luis"          # sin recalcular hash
    python3 main.py atacar-rehash 2 "Ana transfiere $5 a Luis"   # recalculando hash
    python3 main.py eliminar 2
    python3 main.py restaurar
    python3 main.py reiniciar

Opción global:  --archivo RUTA   (por defecto: datos/cadena.json)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

from blockchain import Cadena, ResultadoVerificacion

# Archivo de la base de datos por defecto (junto a este script).
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_POR_DEFECTO = os.path.join(CARPETA_SCRIPT, "datos", "cadena.json")


# --------------------------------------------------------------------------
# Colores ANSI (se desactivan con la variable de entorno NO_COLOR)
# --------------------------------------------------------------------------

_USAR_COLOR = sys.stdout.isatty() or os.environ.get("FORCE_COLOR")
_USAR_COLOR = bool(_USAR_COLOR) and not os.environ.get("NO_COLOR")


def _c(codigo: str, texto: str) -> str:
    return f"\033[{codigo}m{texto}\033[0m" if _USAR_COLOR else texto


def verde(t): return _c("32", t)
def rojo(t): return _c("31", t)
def amarillo(t): return _c("33", t)
def cian(t): return _c("36", t)
def negrita(t): return _c("1", t)
def tenue(t): return _c("2", t)


# --------------------------------------------------------------------------
# Presentación
# --------------------------------------------------------------------------

def titulo(texto: str) -> None:
    print()
    print(negrita("=" * 72))
    print(negrita(f"  {texto}"))
    print(negrita("=" * 72))


def mostrar_cadena(cadena: Cadena) -> None:
    """Imprime todos los bloques en orden, con sus hashes completos."""
    titulo(f"CADENA DE REGISTROS  ({len(cadena.bloques)} bloques)")
    # Se verifica para marcar visualmente los bloques con problemas.
    corruptos = set(cadena.verificar().bloques_corruptos)

    for b in cadena.bloques:
        marca = rojo("  [ALTERADO]") if b.id in corruptos else ""
        print()
        print(cian(f"  Bloque #{b.id}") + marca)
        print(f"    Timestamp   : {b.timestamp}")
        print(f"    Datos       : {b.datos}")
        print(f"    prev_hash   : {tenue(b.prev_hash)}")
        print(f"    hash_actual : {amarillo(b.hash_actual)}")
        if b is not cadena.bloques[-1]:
            print(tenue("        |"))
            print(tenue("        v   (el siguiente bloque guarda este hash en su prev_hash)"))
    print()


def mostrar_verificacion(res: ResultadoVerificacion) -> None:
    """Imprime el resultado de verificar la integridad."""
    titulo("VERIFICACIÓN DE INTEGRIDAD")
    print(f"  Bloques revisados: {res.total_bloques}")
    print("  Reglas: génesis, secuencia de IDs, hash propio y enlace prev_hash.")
    print()
    if res.valida:
        print(verde("  [OK] CADENA VÁLIDA: todos los hashes y enlaces coinciden."))
        print()
        return

    print(rojo(f"  [X] CADENA CORRUPTA: {len(res.problemas)} problema(s) detectado(s)."))
    print(rojo(f"      Bloques afectados: {', '.join('#' + str(i) for i in res.bloques_corruptos)}"))
    print(rojo(f"      Primer punto de ruptura: bloque #{res.primer_bloque_corrupto}"))
    print()
    for p in res.problemas:
        print(f"   - Bloque #{p.id_bloque}  [{amarillo(p.tipo)}]  {p.detalle}")
    print()
    print(tenue("  Leyenda: HASH = el contenido del bloque fue modificado;"))
    print(tenue("           ENLACE = prev_hash no apunta al hash del bloque anterior;"))
    print(tenue("           SECUENCIA = falta, sobra o se reordenó un bloque."))
    print()


# --------------------------------------------------------------------------
# Respaldo (para poder deshacer la simulación de ataque)
# --------------------------------------------------------------------------

def _ruta_respaldo(archivo: str) -> str:
    return archivo + ".respaldo"


def respaldar(archivo: str) -> None:
    """Copia el archivo antes de un ataque, solo si aún no hay respaldo."""
    if not os.path.exists(_ruta_respaldo(archivo)):
        shutil.copy2(archivo, _ruta_respaldo(archivo))
        print(tenue(f"  (Respaldo guardado en {os.path.basename(_ruta_respaldo(archivo))})"))


def restaurar(archivo: str) -> bool:
    if not os.path.exists(_ruta_respaldo(archivo)):
        print(amarillo("  No hay respaldo que restaurar."))
        return False
    shutil.move(_ruta_respaldo(archivo), archivo)
    print(verde("  Cadena restaurada desde el respaldo."))
    return True


# --------------------------------------------------------------------------
# Acciones (las usan tanto el menú como los comandos)
# --------------------------------------------------------------------------

def accion_agregar(cadena: Cadena, datos: str) -> None:
    res = cadena.verificar()
    if not res.valida:
        # No se permite crecer una cadena corrupta: el nuevo bloque
        # quedaría encadenado a datos falsos.
        print(rojo("  No se puede agregar: la cadena actual está corrupta."))
        print(rojo("  Ejecute 'verificar' para ver el detalle o 'restaurar'."))
        return
    bloque = cadena.agregar(datos)
    print(verde(f"  [+] Registro agregado como bloque #{bloque.id}"))
    print(f"      Timestamp   : {bloque.timestamp}")
    print(f"      Datos       : {bloque.datos}")
    print(f"      prev_hash   : {tenue(bloque.prev_hash)}")
    print(f"      hash_actual : {amarillo(bloque.hash_actual)}")
    print(tenue(f"      Texto hasheado: \"{bloque.contenido_a_hashear()}\""))


def accion_atacar(cadena: Cadena, id_bloque: int, datos: str, rehash: bool) -> None:
    bloque = cadena.buscar(id_bloque)  # KeyError si no existe
    respaldar(cadena.ruta_archivo)
    print(rojo(f"  [!] SIMULANDO ATAQUE sobre el bloque #{id_bloque}"))
    print(f"      Datos originales : {bloque.datos}")
    print(f"      Datos falsos     : {datos}")
    if rehash:
        cadena.atacar_modificar_y_rehashear(id_bloque, datos)
        print(amarillo("      El atacante también recalculó el hash del bloque."))
    else:
        cadena.atacar_modificar(id_bloque, datos)
        print(amarillo("      El hash guardado NO se modificó."))
    print("      Ejecute 'verificar' para comprobar si se detecta.")


def accion_eliminar(cadena: Cadena, id_bloque: int) -> None:
    cadena.buscar(id_bloque)
    respaldar(cadena.ruta_archivo)
    cadena.atacar_eliminar(id_bloque)
    print(rojo(f"  [!] SIMULANDO ATAQUE: bloque #{id_bloque} eliminado del archivo."))


def accion_reiniciar(archivo: str) -> Cadena:
    for ruta in (archivo, _ruta_respaldo(archivo)):
        if os.path.exists(ruta):
            os.remove(ruta)
    print(verde("  Base de datos reiniciada (solo queda el bloque génesis)."))
    return Cadena(archivo)


# --------------------------------------------------------------------------
# Menú interactivo
# --------------------------------------------------------------------------

MENU = """
  1) Agregar registro
  2) Mostrar cadena
  3) Verificar integridad
  4) Simular ataque: modificar datos de un bloque (sin recalcular hash)
  5) Simular ataque: modificar datos y recalcular el hash del bloque
  6) Simular ataque: eliminar un bloque
  7) Restaurar cadena desde el respaldo
  8) Reiniciar base de datos
  0) Salir
"""


def pedir_id() -> int:
    return int(input("  ID del bloque: ").strip())


def menu(archivo: str) -> None:
    cadena = abrir_cadena(archivo)
    while True:
        titulo("MINI-BLOCKCHAIN  -  Base de datos encadenada con SHA-256")
        print(tenue(f"  Archivo: {os.path.relpath(archivo)}   |   Bloques: {len(cadena.bloques)}"))
        print(MENU)
        opcion = input("  Elija una opción: ").strip()
        try:
            if opcion == "1":
                accion_agregar(cadena, input("  Datos del registro: "))
            elif opcion == "2":
                mostrar_cadena(cadena)
            elif opcion == "3":
                mostrar_verificacion(cadena.verificar())
            elif opcion in ("4", "5"):
                id_bloque = pedir_id()
                accion_atacar(cadena, id_bloque, input("  Nuevos datos (falsos): "),
                              rehash=(opcion == "5"))
            elif opcion == "6":
                accion_eliminar(cadena, pedir_id())
            elif opcion == "7":
                if restaurar(archivo):
                    cadena = Cadena(archivo)
            elif opcion == "8":
                if input("  ¿Seguro? Se borran todos los registros (s/n): ").lower() == "s":
                    cadena = accion_reiniciar(archivo)
            elif opcion == "0":
                print("  Hasta luego.")
                return
            else:
                print(amarillo("  Opción no válida."))
        except (ValueError, KeyError) as e:
            print(rojo(f"  Error: {e}"))
        input(tenue("\n  [Enter para continuar]"))


# --------------------------------------------------------------------------
# Punto de entrada
# --------------------------------------------------------------------------

def abrir_cadena(archivo: str) -> Cadena:
    """Abre la base de datos; si el JSON está dañado, avisa y termina."""
    try:
        return Cadena(archivo)
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        print(rojo(f"  El archivo {archivo} está dañado y no se puede leer: {e}"))
        print(rojo("  Esto también es una alteración. Use 'restaurar' o 'reiniciar'."))
        sys.exit(2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini-blockchain con SHA-256 (IH063).")
    parser.add_argument("--archivo", default=ARCHIVO_POR_DEFECTO,
                        help="Ruta del archivo JSON de la base de datos.")
    sub = parser.add_subparsers(dest="comando")

    p = sub.add_parser("agregar", help="Agregar un registro al final.")
    p.add_argument("datos")
    sub.add_parser("mostrar", help="Mostrar todos los bloques.")
    sub.add_parser("verificar", help="Verificar la integridad de la cadena.")
    p = sub.add_parser("atacar", help="Modificar datos de un bloque sin recalcular su hash.")
    p.add_argument("id", type=int)
    p.add_argument("datos")
    p = sub.add_parser("atacar-rehash", help="Modificar datos y recalcular el hash del bloque.")
    p.add_argument("id", type=int)
    p.add_argument("datos")
    p = sub.add_parser("eliminar", help="Eliminar un bloque del archivo.")
    p.add_argument("id", type=int)
    sub.add_parser("restaurar", help="Restaurar la cadena desde el respaldo.")
    sub.add_parser("reiniciar", help="Borrar todo y empezar con el bloque génesis.")

    args = parser.parse_args()
    archivo = os.path.abspath(args.archivo)

    if args.comando is None:
        menu(archivo)
        return
    if args.comando == "reiniciar":
        accion_reiniciar(archivo)
        return
    if args.comando == "restaurar":
        restaurar(archivo)
        return

    cadena = abrir_cadena(archivo)
    try:
        if args.comando == "agregar":
            accion_agregar(cadena, args.datos)
        elif args.comando == "mostrar":
            mostrar_cadena(cadena)
        elif args.comando == "verificar":
            res = cadena.verificar()
            mostrar_verificacion(res)
            sys.exit(0 if res.valida else 1)
        elif args.comando == "atacar":
            accion_atacar(cadena, args.id, args.datos, rehash=False)
        elif args.comando == "atacar-rehash":
            accion_atacar(cadena, args.id, args.datos, rehash=True)
        elif args.comando == "eliminar":
            accion_eliminar(cadena, args.id)
    except (ValueError, KeyError) as e:
        print(rojo(f"  Error: {e}"))
        sys.exit(2)


if __name__ == "__main__":
    main()
