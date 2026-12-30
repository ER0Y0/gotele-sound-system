#!/bin/bash
# final.sh: todas las capas en calidad final y exportación a web/piel/ (unos 8 minutos)
cd "$(dirname "$0")"; P=${PASO:-1.25}
for m in cuerpo pulsado encendido; do ./ronda.sh $m 1 400 $P; done; for m in luz derrame; do ./ronda.sh $m 1 300 $P; done; ./ronda.sh ids 1 1 $P
for p in bola cuenta gotita cerrar cerrar_on minimizar minimizar_on sat0 sat1; do ./ronda.sh pieza_$p 1 400 2; done
${PYTHON:-python3} capas.py && ${PYTHON:-python3} comprobar.py; echo FIN
