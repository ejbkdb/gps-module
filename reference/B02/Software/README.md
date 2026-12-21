# RC15 software | B02

The HTML file and C helpers are runnable starting points. Blink is a target sketch for the first board test. There is no integrated GPS, flash and Bluetooth firmware image in this revision. The phone cannot retrieve a real run from a newly assembled board yet.

## First activity

Open Phone/index.html in a browser. The sample run is synthetic. Switch units, find the missing fixes on the curve and save the CSV. Reopen the CSV to check the score. A browser that blocks local scripts may require serving the file. The viewer is self-contained and uses no external scripts. It keeps the current run in memory. Save it before reloading or opening another run.

The reader targets [Web Bluetooth](https://developer.chrome.com/docs/capabilities/bluetooth) in a secure context, for example Chrome on Android over HTTPS. Browser support varies. The demo and CSV tools need no radio. For live downloads enable Bluetooth, choose Connect BLE, select the logger advertising the service below, enter a completed run ID and select Download. The app checks the transfer before replacing the previous run. A native iOS client is outside this revision. A BLE terminal such as [Bluefruit LE Connect](https://learn.adafruit.com/bluefruit-le-connect/features) can help inspect the UART service during development.

## Program the controller

1. Use START-HERE.pdf page 3 to wire the J-Link. J2 is a custom pin order. Connect the target reference to the board's regulated supply. The probe reads this voltage. Keep power separate. The nRF52832 does not have a native USB device port.
2. In Arduino IDE preferences, add https://sandeepmistry.github.io/arduino-nRF5/package_nRF5_boards_index.json to Additional Boards Manager URLs. Install Nordic Semiconductor nRF5 Boards using [the community core instructions](https://github.com/sandeepmistry/arduino-nRF5). Check OS-specific probe drivers. This is a legacy community toolchain.
3. Choose Generic nRF52, low-frequency RC oscillator, no SoftDevice and J-Link. Save any required factory firmware, UICR settings or identifying data before programming. Open Blink/Blink.ino and use the programmer upload command. If necessary, export a compiled HEX and use J-Link with SWD for nRF52832. Check the map and flash addresses before writing. There is no Arduino USB bootloader assumed.
4. The sketch directly toggles P0.07 once a second. It has not been compiled or flashed here. Verify board power, pad contact and the internal LF clock if it fails. The external 32.768 kHz crystal is absent. The generic board's default serial mapping is unsuitable for this PCB.
5. For the integrated firmware, use a custom nRF52832 board definition with internal LFRC and start from [Zephyr Peripheral NUS](https://docs.zephyrproject.org/latest/samples/bluetooth/peripheral_nus/README.html). Replace the sample notifications with the messages below. Keep debugging off the GPS UART. If staying on the Arduino core, BLE needs a compatible S132 stack, memory layout and application. The legacy core's SoftDevice helper has IDE version limitations. Never combine the two stacks.

| Function | nRF52832 | Module pad | Signal |
| --- | --- | --- | --- |
| UART RX | P0.12 | 13 | Buffered Flywoo TX |
| UART TX | P0.15 | 11 | GPS RX via 470 ohms. Start disconnected until its logic level is checked |
| LED | P0.07 | 22 | Active high |
| Battery | P0.04 / AIN2 | 27 | VBAT / 2 via two 100 kΩ resistors. Use sufficient acquisition time and calibrate |
| Optional reset | P0.21 | 7 | Requires reset configuration |
| SWD | SWCLK / SWDIO | 4 / 5 | Debug and recovery |

## Recording design to implement

- Start with 115200 8N1 TTL and no flow control. Capture the actual Flywoo stream before assuming it contains NAV-PVT. Use one speed source per epoch. Confirm 10 Hz before using the viewer. Use UART framing with bounded buffers, timeouts and resynchronization.
- Feed complete, checksum-verified UBX-NAV-PVT frames to rc_pvt. It also checks its own checksum. Use the reported ground speed, GPS time of week and speed accuracy. Check accuracy, freshness, wrap at the GPS week boundary and repeated timestamps in the caller. The helper accepts valid 2D or 3D fixes. Consider requiring 3D and an accuracy threshold after field testing. See the [M10 interface description](https://content.u-blox.com/sites/default/files/documents/u-blox-M10-SPG-5.20_InterfaceDescription_UBXDOC-304424225-20128.pdf).
- For GPS or GN RMC sentences, pass one NUL-terminated line to rc_rmc. It checks the checksum, status A and speed in knots. The caller must supply timing and quality policy. Discard malformed packets. Insert an invalid slot for every missing 100 ms epoch. Never turn a missing fix into zero speed.
- Store one unsigned 16-bit speed in cm/s per slot. Reserve 65535 for a gap. Keep coordinates out of flash and BLE. The displayed maximum is the rounded mean of the fastest five consecutive valid samples, then converted to mph or km/h. This smoothing rule has not been calibrated against a speed reference.
- Tentative allocation of 128 KiB out of 512 KiB allows 32 pages × (4096 − 64) / 2 = 64,512 slots or 107.52 minutes at 10 Hz. This is a storage ceiling. Real capacity depends on the final linker map, run boundaries and metadata. It says nothing about battery life.
- Reserve a partition separate from firmware, settings, bootloader and bonding data. Pre-erase safe pages, buffer aligned writes, include sequence, run ID, rate, count and checksum in the header, and write a valid marker last. Recover only valid pages after power loss. Stop when full. Test power cuts. Uncommitted samples can be lost on battery removal.
- Plan automatic recording after a valid fix with a quiet-period stop or add explicit controls in the client. The included reader only fetches completed runs. Confirm STOP completion before removing power. A low-voltage warning cannot switch off the Flywoo in this circuit.

## Proposed BLE protocol implemented by the reader

Advertise the Nordic UART Service. Require owner enrollment and encrypted access in firmware before field use. Do not expose raw GPS coordinates or unauthenticated erase commands.

| UUID | Role |
| --- | --- |
| 6e400001-b5a3-f393-e0a9-e50e24dcca9e | Service |
| 6e400002-b5a3-f393-e0a9-e50e24dcca9e | Phone writes with response |
| 6e400003-b5a3-f393-e0a9-e50e24dcca9e | Logger notifies phone |

Use ASCII with a single LF after each line. Split notifications at the negotiated payload size. Do not add CR. Apply flow control and keep gaps between notifications below 10 seconds.

1. Phone sends GET 7 0 followed by LF for completed run 7 starting at index zero. Run IDs are 1 through 65535.
2. Device replies BEGIN 7 N where N is the number of rows, from 1 to 64512.
3. Send exactly N decimal rows starting at index zero, in the format emitted by rc_csv. An example row is 0,1234 for 12.34 m/s. A missing value is an index followed by a comma alone. Omit the CSV header over BLE.
4. Finish with END followed by a space and eight hexadecimal digits. Use CRC-32/ISO-HDLC over the transmitted row bytes including every LF, excluding BEGIN and END. The check vector 123456789 yields cbf43926. Return ERR followed by a short reason on failure.
5. The viewer rejects missing indices, overflow and CRC mismatch. Retry from zero. Saved CSVs include an index,cm_s header. STATUS, LIST, START, STOP and partial resume are future extensions.

## Repeat the host checks

From the Software directory with GCC and Node.js installed, run these commands.

~~~sh
gcc -std=c11 -Wall -Wextra -Werror rc15.c check.c -o check
./check
node check-phone.cjs
~~~

The C test uses synthetic packets. The JavaScript test runs the viewer logic with simulated document and notification inputs. It does not render a browser window or use a physical radio.
