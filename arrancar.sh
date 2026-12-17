#!/bin/bash
# Arranca los dos puentes (nodo A -> ttyUSB0 :8087, nodo B -> ttyUSB1 :8088).
# ATAK (Waydroid) se conecta a 192.168.240.1:8087 (atak/puente-reticulum.pref).
cd "$(dirname "$0")"
mkdir -p logs
venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087 >> logs/puenteA.log 2>&1 &
echo "Puente A PID $!"
venv/bin/python puente.py --rnsconfig nodos/nodoB --port 8088 >> logs/puenteB.log 2>&1 &
echo "Puente B PID $!"
