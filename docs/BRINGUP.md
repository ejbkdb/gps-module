# Bring-up: power, program, test

## You need

| Item | Why |
| --- | --- |
| Raspberry Pi Debug Probe | SWD programming and RTT log. Its JST-SH "D" cable plugs straight into J2 |
| Current-limited bench supply | First power-up |
| Adafruit 1570 pack, 4410 charger, USB-C supply | Normal power |
| 4-pin JST-SH 1.0 mm pigtail | GPS cable: plug into J3, solder the bare end to the Flywoo pads |
| Multimeter, optional logic analyser | Rails, polarity and UART levels |

One-time host setup:

```bash
make image
```

```bash
sudo cp tools/udev/99-rc15-probe.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger
```

## 1. Inspect before power

- With nothing plugged in, check VBAT, 3V3 and V_GPS against GND (TP1, TP2, TP5 vs TP3). None of them should read as a short.
- In the JLC X-ray, check the BMD-350 joints.

## 2. First power: bench supply, no GPS

1. Set the supply to 3.8 V with a 100 mA current limit. Connect it to J1, + to pin 1. If you can, use a JST-PH lead.
2. Current should be a few mA. If it sits at the limit or anything gets warm, stop.
3. TP2 should read 3.3 V ±2 %. TP5 (V_GPS) should read 0 V, because the GPS switch is off by default.

## 3. Program

Plug the probe's USB into the PC and its D cable into J2. Keep the bench supply on: the probe does not power the target.

```bash
make probe
```

```bash
make backup
```

`make backup` saves the factory flash and UICR. The UICR holds the module's public BLE MAC, and a chip erase wipes it. **Do this before anything else.**

```bash
make fw
```

```bash
make flash-blinky
```

D1 should pulse once per second, and pressing SW1 should light it solid. If the probe can't connect, the module may be locked from the factory: run `make erase` (it asks for confirmation), then `make restore-mac` if you want the label MAC back.

## 4. GPS

1. Remove power. Make the GPS lead with pin 1 VCC, 2 GND, 3 GPS TX, 4 GPS RX, and solder it to the Flywoo's `3.3-5V`, `GND`, `TX` and `RX` pads.
2. Flash the logger:

   ```bash
   make flash
   ```

   ```bash
   make rtt
   ```

3. RTT should show `GPS power on`, then `sent CFG-VALSET` and `UBX-ACK-ACK`. Outdoors, the LED changes from one blink to two blinks per second once there is a fix.
4. Measure V_GPS (TP5) and the supply current during cold start.

## 5. Battery

Charge the pack on the 4410 off the board, then plug it into J1. The first time, confirm polarity with a meter at TP1. With a reversed pack, Q1 blocks it and TP1 reads about 0 V.

## 6. Record and download

1. Short-press SW1. The LED stays mostly on while recording. Drive, then short-press again to stop.
2. Phone: serve `software/phone/index.html` over HTTPS and open it in Chrome on Android. Choose *Connect BLE* → RC15, enter the run ID (1 for the first run) and press *Download*.
   - Any BLE UART app also works: send `LIST`, `STATUS` or `GET 1 0`.
3. To erase all runs, hold SW1 for 5 s. The LED flickers to confirm.

## Pilot acceptance (from B02's list, still valid)

- **Rails:** VBAT and V_GPS hold up across acquisition, logging and download over the full pack discharge. Low-battery cut-off happens at about 3.45 V.
- **Speed:** zero at rest. At a steady speed it matches an independent reference. Check again with the motor running.
- **Logging:** a GPS dropout is logged as gaps. Pulling the pack mid-run loses at most 3.2 s, and the run is recovered on next boot (RTT shows `recovered uncommitted page`).
- **Download:** the downloaded CSV matches the flash log, the CRC matches, and the viewer's peak equals the best-5 value.
- **BLE range:** test it in the final mounting position.
