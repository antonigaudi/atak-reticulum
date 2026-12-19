# Uso en bandas de radioaficionado

En la mayoría de países, en las bandas de radioaficionado:

- **No se permite cifrar** el contenido. Arranca el puente con `--sin-cifrar`: usa un destino Reticulum `PLAIN` y
  no cifra nada. No actives el cifrado de ATAK. (En las bandas ISM/SRD sí se puede cifrar: usa `--clave`.)
- **Hay que identificarse** con el indicativo cada cierto tiempo. Las interfaces `KISSInterface` y `AX25KISSInterface`
  de Reticulum lo hacen solas:

```ini
[[Direwolf 1200]]
  type = KISSInterface
  port = /dev/pts/3          # o el TCP KISS de Direwolf
  speed = 1200
  id_callsign = EA0XXX       # tu indicativo
  id_interval = 600
```

- **Frecuencias y potencia**: las que permita tu licencia. LoRa en 433 MHz puede usarse también como SRD (sin
  licencia), pero con potencia y ciclo de trabajo limitados.

## Walkie Quansheng UV-K5 (en desarrollo)

El plan es `puente.py` → Reticulum → `KISSInterface` → **Direwolf** (AFSK 1200) → tarjeta de sonido USB con PTT
(AIOC o Digirig) → UV-K5. A 1200 baudios en semidúplex hay muy poca capacidad: un PLI cada 60 s como mínimo.

> [!NOTE]
> El UV-K5 no está homologado para PMR446 (antena desmontable y más potencia de la permitida).
