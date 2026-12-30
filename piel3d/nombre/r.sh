#!/bin/bash
# r.sh D ESCALA MUESTRAS PASO
cd "$(dirname "$0")"; D=$1 ESCALA=$2 MUESTRAS=$3 PASO=$4 ${PYTHON:-python3} nombre.py | grep -E 'Error|error|Traceback|line|hecho|largo'
