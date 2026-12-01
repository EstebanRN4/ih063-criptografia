# Proyecto Final IH063 – Criptografía

## Base de datos encadenada con hash (mini-blockchain)

Aplicación de consola en **Python 3** que almacena registros (transacciones) en una cadena de bloques donde cada bloque guarda el hash SHA-256 del bloque anterior. Si un registro pasado se modifica, se elimina o se reordena, la verificación lo detecta e indica qué bloque fue alterado.

```
hash_actual = SHA256( ID | timestamp | datos | prev_hash )
```

**Integrantes:**

- Braulio Esquivel Preciado (223977303)
- Francisco Dueñas Iñiguez (223977443)
- Esteban Ramos Nuñez (220605731)

## Contenido del repositorio

| Ruta | Descripción |
|---|---|
| [`Codigo_MiniBlockchain/`](Codigo_MiniBlockchain/) | Código fuente, pruebas y demostración |
| [`Codigo_MiniBlockchain/README.md`](Codigo_MiniBlockchain/README.md) | Documentación detallada del uso |
| [`Informe/`](Informe/) | Informe técnico (`.docx`) y capturas de pantalla |

## Inicio rápido

```bash
cd Codigo_MiniBlockchain
python3 main.py            # menú interactivo
python3 main.py verificar  # verificar la integridad de la cadena
python3 -m unittest -v test_blockchain.py
```

No requiere dependencias externas: solo la biblioteca estándar de Python 3.8+.
