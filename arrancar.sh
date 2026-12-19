#!/bin/bash
# Arranca los dos puentes (nodo A -> ttyUSB0 :8087, nodo B -> ttyUSB1 :8088).
# ATAK (Waydroid) se conecta a 192.168.240.1:8087 (atak/puente-reticulum.pref).
# La radio va cifrada con nodos/red.clave (se crea si no existe; no se sube a git).
cd "$(dirname "$0")"
mkdir -p logs
CLAVE=nodos/red.clave
[ -f "$CLAVE" ] || venv/bin/python puente.py --generar-clave "$CLAVE"
venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087 --clave "$CLAVE" >> logs/puenteA.log 2>&1 &
echo "Puente A PID $!"
venv/bin/python puente.py --rnsconfig nodos/nodoB --port 8088 --clave "$CLAVE" >> logs/puenteB.log 2>&1 &
echo "Puente B PID $!"
