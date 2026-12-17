# Contribuir

- Abre un *issue* antes de cambios grandes.
- Ejecuta `python3 -m unittest discover -s tests -v` antes de enviar un *pull request*.
- Si cambias el formato del paquete (`HDR` o `ZDICT` en `cotcodec.py`), sube `VERSION` y actualiza
  `docs/FORMATO.md`.
- Si pruebas con radio, indica en el PR el hardware, la frecuencia, el SF/BW y los resultados (RSSI/SNR).
- No subas `nodos/*/storage/`: contiene la identidad privada del nodo.
