# Proyecto final IH063 – Criptografía
## Base de datos encadenada con hash (mini-blockchain)

Aplicación de consola en **Python 3** que guarda registros (transacciones) en una cadena
donde cada bloque contiene el hash SHA-256 del bloque anterior. Si se modifica, borra o
reordena cualquier registro pasado, la verificación lo detecta e indica qué bloque fue alterado.

```
hash_actual = SHA256( ID | timestamp | datos | prev_hash )
```

---

### Estructura de carpetas

```
Codigo_MiniBlockchain/
├── README.md              ← este archivo
├── blockchain.py          ← lógica: Bloque, Cadena, hash, verificación, ataques
├── main.py                ← interfaz de consola (menú y comandos)
├── test_blockchain.py     ← 13 pruebas automáticas
├── demo.sh                ← demostración guiada paso a paso
└── datos/cadena.json      ← base de datos (se crea sola al primer uso)
```

El informe técnico (Word) se entrega por separado.

**Integrantes:** Braulio Esquivel Preciado (223977303) · Francisco Dueñas Iñiguez (223977443) ·
Esteban Ramos Nuñez (220605731)

### Requisitos

* Python 3.8 o superior. **No necesita instalar nada más** (solo biblioteca estándar).
* Comprobar la versión: `python3 --version` (en Windows: `python --version`).

### Cómo ejecutar

Abrir una terminal dentro de la carpeta `Codigo_MiniBlockchain/`.

**Menú interactivo:**

```bash
python3 main.py
```

```
  1) Agregar registro
  2) Mostrar cadena
  3) Verificar integridad
  4) Simular ataque: modificar datos de un bloque (sin recalcular hash)
  5) Simular ataque: modificar datos y recalcular el hash del bloque
  6) Simular ataque: eliminar un bloque
  7) Restaurar cadena desde el respaldo
  8) Reiniciar base de datos
  0) Salir
```

**Por comandos:**

| Comando | Qué hace |
|---|---|
| `python3 main.py agregar 'Ana transfiere $500 a Luis'` | Agrega un registro al final |
| `python3 main.py mostrar` | Muestra todos los bloques con sus hashes |
| `python3 main.py verificar` | Verifica la integridad (código de salida 0 = válida, 1 = corrupta) |
| `python3 main.py atacar 2 'datos falsos'` | Ataque: cambia datos del bloque 2 sin recalcular hash |
| `python3 main.py atacar-rehash 2 'datos falsos'` | Ataque: cambia datos y recalcula el hash del bloque 2 |
| `python3 main.py eliminar 2` | Ataque: borra el bloque 2 |
| `python3 main.py restaurar` | Deshace el ataque usando el respaldo automático |
| `python3 main.py reiniciar` | Borra todo y deja solo el bloque génesis |

Opción `--archivo RUTA` para usar otro archivo de base de datos.

> En macOS/Linux use comillas simples `'...'` cuando los datos lleven `$`, porque con comillas
> dobles la terminal interpreta `$500` como una variable.

**Demostración completa guiada** (macOS/Linux, o Git Bash en Windows):

```bash
bash demo.sh
```

**Pruebas automáticas:**

```bash
python3 -m unittest -v test_blockchain.py
```

### Simular un ataque a mano

1. Agregar algunos registros y verificar (sale **CADENA VÁLIDA**).
2. Abrir `datos/cadena.json` en cualquier editor de texto y cambiar el campo `"datos"`
   (o el `timestamp`) de cualquier bloque. Guardar.
3. Ejecutar `python3 main.py verificar` → sale **CADENA CORRUPTA** indicando el bloque alterado.

### Qué verifica la aplicación

| Regla | Comprobación | Detecta |
|---|---|---|
| GENESIS | El bloque 0 tiene `prev_hash` = 64 ceros | Sustitución del inicio |
| SECUENCIA | El bloque en la posición *i* tiene `id = i` | Bloques borrados, insertados o reordenados |
| HASH | Hash recalculado = hash guardado | Cambios en cualquier campo del bloque |
| ENLACE | `prev_hash` = hash del bloque anterior | Atacante que recalcula el hash de un bloque |
