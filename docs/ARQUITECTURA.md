# Arquitectura

![Diagrama de arquitectura](img/arquitectura.png)

El diagrama se genera con `python3 docs/img/make_diagram.py` (español e inglés).

## Piezas

| Archivo | Qué hace |
|---|---|
| `puente.py` | Mini TAK Server TCP (sin TLS) + nodo Reticulum. Une los clientes ATAK locales con la red. |
| `cotcodec.py` | Pasa los eventos CoT de XML a un paquete binario compacto y al revés. |
| `nodos/nodoA`, `nodos/nodoB` | Configuraciones de Reticulum de ejemplo (un RNode cada una, sin AutoInterface). |
| `atak/puente-reticulum.pref` | Preferencias de ATAK para conectarse al puente. |
| `pruebas/` | Cliente que imita a ATAK y eventos CoT de ejemplo. |
| `tests/` | Pruebas unitarias del códec. |

## Recorrido de un evento

1. ATAK manda un `<event>` CoT por TCP. `CotStreamSplitter` separa el flujo en eventos completos.
2. Si es un **ping** (`t-x-c-t`), el puente responde con un pong y el evento no sale por radio.
3. El evento se reenvía tal cual al resto de clientes ATAK conectados **al mismo puente**.
4. Si es la **posición propia** (PLI, `a-f-*` con `<contact endpoint>`), pasa por el limitador: se envía como mucho
   una cada `--pli-interval` segundos, salvo que el equipo se haya movido más de `--pli-distance` metros. La última
   posición retenida se envía cuando vence el intervalo, así que nunca se pierde la más reciente.
5. `cotcodec.encode` lo comprime (ver [FORMATO.md](FORMATO.md)). Si pasa de 383 B cifrado (`ENCRYPTED_MDU`) o
   464 B sin cifrar (`PLAIN_MDU`), se descarta y se registra.
6. Se envía como **un paquete Reticulum** al destino `atakcot.broadcast`:
   - Con `--clave` es un destino **GROUP**, cifrado con AES-256-CBC + HMAC-SHA256 (RNS `Token`) con la clave de la
     red. Reticulum exige una identidad para los GROUP, así que se deriva de la clave con HKDF. Todos los puentes con
     la misma clave tienen la misma identidad y, por tanto, la misma dirección. Una red con otra clave queda en otra
     dirección y no se ven.
   - Con `--sin-cifrar` es un destino **PLAIN**: sin identidad, el hash depende solo del nombre.
   - Reticulum solo entrega un paquete a destinos de su mismo tipo, así que los puentes cifrados y sin cifrar no se
     mezclan.
7. Al otro lado, `on_rns_packet` lo descomprime, rehace el XML con `time`/`start` = ahora y lo entrega a todos sus
   clientes ATAK.
8. Lo recibido se guarda en una **caché por uid** hasta su `stale`. Un ATAK que se conecta tarde recibe ese estado
   nada más conectar. Un evento `t-x-d-d` (borrado) lo quita de la caché.

## Por qué un puente y no un plugin

- Funciona con cualquier ATAK (CIV, iTAK con TCP, WinTAK) sin compilar nada contra el SDK.
- Reticulum es Python; en Android haría falta empotrarlo (Chaquopy) o reescribirlo.
- El puente puede ir en el PC, en una Raspberry Pi con el RNode o en Termux.

El plugin de ATAK está en la hoja de ruta: llevaría el puente dentro del móvil y hablaría con el RNode por USB o
Bluetooth.

## Limitaciones conocidas

- Solo difusión: todos los puentes ven todo. Los mensajes directos llegan, pero no se filtran por destinatario.
- Sin confirmaciones ni reintentos (`create_receipt=False`): en radio cada byte cuenta.
- Eventos de más de 383 B comprimidos (464 B sin cifrar), como dibujos grandes o rutas largas, se descartan.
- Clave simétrica única para toda la red: no hay secreto hacia adelante ni revocación por equipo. Si se pierde uno,
  hay que cambiar la clave en todos.
- El `endpoint` del contacto se cambia a `*:-1:stcp` para que ATAK no intente conectar a una IP inalcanzable.
