#!/usr/bin/env bash
# demo.sh — Demostración completa de la mini-blockchain (punto 3 de entregables).
# Ejecuta, paso a paso: agregar registros, mostrar, verificar y los ataques.
# Uso:  bash demo.sh        (presione Enter entre pasos)

cd "$(dirname "$0")"
export FORCE_COLOR=1
DB="datos/demo.json"            # archivo aparte para no tocar la base principal
APP="python3 main.py --archivo $DB"

paso() {
  echo
  echo -e "\033[1;35m>>> $1\033[0m"
  echo -e "\033[2m\$ $2\033[0m"
  eval "$2"
  read -r -p $'\n[Enter para continuar] ' _
}

paso "1. Empezar con una base de datos nueva" "$APP reiniciar"
paso "2. Agregar registros" "$APP agregar 'Ana transfiere \$500 a Luis'; $APP agregar 'Luis transfiere \$120 a Eva'; $APP agregar 'Eva transfiere \$75 a Carlos'"
paso "3. Mostrar la cadena" "$APP mostrar"
paso "4. Verificar integridad (debe ser VÁLIDA)" "$APP verificar"
paso "5. ATAQUE: cambiar los datos del bloque 2 sin recalcular su hash" "$APP atacar 2 'Luis transfiere \$12000 a Eva'"
paso "6. Verificar (debe detectar error HASH en el bloque 2)" "$APP verificar"
paso "7. Restaurar y probar un atacante que SÍ recalcula el hash" "$APP restaurar; $APP atacar-rehash 2 'Luis transfiere \$12000 a Eva'"
paso "8. Verificar (debe detectar error ENLACE en el bloque 3)" "$APP verificar"
paso "9. Restaurar y eliminar un bloque" "$APP restaurar; $APP eliminar 2; $APP verificar"
paso "10. Restaurar: la cadena vuelve a ser válida" "$APP restaurar; $APP verificar"
rm -f "$DB" "$DB.respaldo"
echo "Fin de la demostración."
