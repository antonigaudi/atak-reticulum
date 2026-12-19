# Pruebas

## Sin hardware

```bash
python3 -m unittest discover -s tests -v
```

Comprueban la ida y vuelta del códec (PLI, chat, marcador), el ping, el rechazo de versiones desconocidas, la
separación del flujo TCP en eventos y la clave de red: que se crea con permisos `600`, que el hash del destino es el
mismo con la misma clave y que otra clave no descifra.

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

## Cifrado (19-12-2026)

### Por LoRa 433 MHz con dos RNode

Dos Heltec LoRa32 v2 (RNode 1.86), 433,575 MHz, SF8, 10 dBm, ambos puentes con `nodos/red.clave`:

- B → A y A → B: PLI, GeoChat y marcador, **6 de 6** por radio cifrada (RSSI −77…−88 dBm, SNR 11–12,5 dB).
- B reiniciado con **otra clave**: A envía PLI, chat y marcador y B **no recibe nada**. Misma radio y frecuencia, pero
  otra dirección de Reticulum y sin la clave para descifrar.
- ATAK real (Waydroid) conectado a A: BRAVO-1, su marcador y sus GeoChat llegan por radio cifrada.

![Registros de la prueba de cifrado por LoRa](img/pruebas/cifrado-lora-433.png)

![ATAK con BRAVO-1, su marcador y el GeoChat recibidos por LoRa cifrada](img/pruebas/atak-cifrado-mapa-chat.png)

> [!NOTE]
> En el chat de ATAK aparecen también mensajes de ALFA-1 inyectados en el puente A. Esos no pasan por la radio: A
> los reparte directamente a sus clientes ATAK locales.

Durante la prueba hubo una colisión: A emitió la posición del ATAK real a la vez que B enviaba un chat, y el chat se
perdió. LoRa es semidúplex y el puente no tiene confirmaciones ni reintentos (ver
[ARQUITECTURA.md](ARQUITECTURA.md#limitaciones-conocidas)); no tiene relación con el cifrado.

### Sin radio: tres puentes por TCP local

A y B con la misma clave, C con otra, unidos por `TCPServerInterface`/`TCPClientInterface` de Reticulum. B recibe los
3 eventos; C, ninguno.

![Prueba de cifrado con tres puentes](img/pruebas/cifrado-tres-puentes.png)

![Pruebas unitarias](img/pruebas/tests-unitarios.png)
