# Bring-up (B05): power, program, test

## You need

| Item | When |
| --- | --- |
| USB-C cable | Always: programming, console, charging |
| Raspberry Pi Debug Probe | **Once per board**, to load the UF2 bootloader into the blank E73 (TP1–TP3) |
| Adafruit 1570 pack | Running off USB |
| Multimeter, optional USB power meter | Rails, charge current |
| Soldering iron, J1 (C3029440 or JST S2B-PH-SM4-TB) | Once: JLC does not fit J1 |

One-time host setup:

```bash
make image
```

```bash
sudo cp tools/udev/99-rc15-probe.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger
```

## 0. Fit J1

JLC assembles everything except the battery connector. Solder J1 on the **bottom** side, mouth facing the left board edge: the two signal pads first, then the two mounting tabs. Pad 1 (marked +) is PACK+. Before plugging in a pack, check that its red lead goes to +.

## 1. Inspect

With nothing plugged in, check 3V3 (TP5) and BAT (TP6) against GND (TP2). Neither should be a short.

## 2. First power from USB, no pack

Plug in USB-C, ideally through a USB power meter. You should see:
- current around 10 mA or less;
- 3.3 V at TP5;
- the red charge LED off or flickering, because there's no pack yet.

## 3. Load the bootloader (once)

1. Connect the Pi Debug Probe's 0.1-inch lead to TP1 SWCLK, TP2 GND and TP3 SWDIO. The pads are on 2.54 mm pitch, so a 3-pin header held against them works. Keep USB-C plugged in to power the board.
2. Load the bootloader:

```bash
make probe
```

```bash
make bootloader
```

This erases the E73 and writes Adafruit's `feather_nrf52840_express` bootloader 0.11.0 from `tools/bootloader/`. The file's checksum is verified first.

3. Unplug and replug USB while holding SW1. A drive named **FTHR840BOOT** should appear. You won't need the probe again unless the bootloader is erased.

## 4. Program over USB (every time)

1. Build both images:

   ```bash
   make fw
   ```

2. Hold SW1 while plugging in USB-C, then flash the bring-up test:

   ```bash
   make flash-blinky
   ```

   D1 pulses once per second. Pressing SW1 lights it solid.

3. Hold SW1 while plugging in USB-C again, then flash the logger:

   ```bash
   make flash
   ```

4. Open the log:

   ```bash
   make console
   ```

   It shows `GPS power on`, then `sent CFG-VALSET`, then `UBX-ACK-ACK`. Outdoors, the LED goes from 1 blink to 2 blinks per second once there's a fix.

If the drive doesn't appear, check `dmesg`. On some desktops you mount it by clicking it. `UF2_DRIVE=/path make flash` overrides the mount path.

## 5. Battery and charging

1. Plug the pack into J1. The first time, check TP6 (BAT) with a meter.
2. Plug in USB: the red LED should light, with about 100 mA into the pack.
3. Unplug USB: the board keeps running from the pack, through Q4.

## 6. Record and download

1. Short-press SW1 to start recording; the LED stays mostly on. Press again to stop.
2. Phone: open `software/phone/index.html` over HTTPS in Chrome on Android, choose *Connect BLE* → RC15, enter the run ID and press *Download*.
   - Any BLE UART app also works: send `LIST`, `STATUS` or `GET 1 0`.
3. To erase all runs, hold SW1 for 5 s while the app is running.

## Pilot acceptance

- Speed is zero at rest, and matches a reference at steady speed. Confirm the rate is 10 Hz.
- A GPS dropout is logged as gaps, not zeros. Pulling the pack mid-run loses at most 3.2 s.
- The downloaded CSV's CRC matches, and the peak equals best-5.
- Check BLE range and GPS fix time in the final mounting position, with the motor running.
- Measure charge current, check termination with USB in and the board running, and measure runtime on the pack.
