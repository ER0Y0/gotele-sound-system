#!/bin/bash
# ronda.sh MODO ESCALA MUESTRAS PASO: render de prueba y revelado
cd "$(dirname "$0")"; MODO=$1 ESCALA=$2 MUESTRAS=$3 PASO=$4 ${PYTHON:-python3} escena.py | grep -E 'Error|error|Traceback|line|hecho'
${PYTHON:-python3} componer.py $1
