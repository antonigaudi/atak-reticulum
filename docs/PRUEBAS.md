# Pruebas

## Sin hardware

```bash
python3 -m unittest discover -s tests -v
```

Comprueban la ida y vuelta del códec (PLI, chat, marcador), el ping, el rechazo de versiones desconocidas y la
separación del flujo TCP en eventos.

## Con dos RNode en un mismo PC

1. Conecta los dos RNode y comprueba los puertos con
   `venv/bin/python -m RNS.Utilities.rnodeconf /dev/ttyUSB0 --info`. Al reconectar los USB, `ttyUSB0` y `ttyUSB1`
   pueden intercambiarse.
2. Las configuraciones `nodos/nodoA` y `nodos/nodoB` no tienen AutoInterface ni instancia compartida: **el único
   camino entre los nodos es la radio**.
3. Arranca los dos puentes: `./arrancar.sh` (A en `:8087`, B en `:8088`; registros en `logs/`).
4. Inyecta eventos en B y escúchalos en A:

```bash
venv/bin/python pruebas/cliente_prueba.py --port 8087 --listen 30 --expect 3 &
venv/bin/python pruebas/cliente_prueba.py --port 8088 --send pli,chat,marker --callsign BRAVO-1
```

5. Para parar: `pkill -f puente.py`. Los puentes ocupan los puertos serie: páralos antes de usar `rnsd`.

## Con ATAK real

- **Waydroid:** el PC es `192.168.240.1` para Android. Importa `atak/puente-reticulum.pref` (*Import → Local SD*). Si
  la ventana de Waydroid no está visible, el contenedor se congela y `adb` deja de responder: abre antes
  `waydroid show-full-ui`.
- **Móvil:** misma Wi-Fi que el PC y su IP en el servidor TAK.

Resultado esperado en el registro del puente:

```
INFO Cliente ATAK conectado: ('192.168.240.112', 37416)
INFO -> RNS ANDROID-d848aefacf267c52 (105 B)
INFO <- RNS ANDROID-b7a10000000b7a10 (103 B, RSSI -54, SNR 11.75)
INFO <- RNS GeoChat.ANDROID-b7a1….All Chat Rooms.ed8f… (186 B, RSSI -55, SNR 12.25)
```
