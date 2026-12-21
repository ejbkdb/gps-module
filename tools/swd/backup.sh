#!/bin/sh
# Save the BMD-350 factory image and UICR before the first erase. A chip erase
# wipes UICR CUSTOMER[0..1], which holds the module's public BLE address
# (datasheet UBX-19033354 p.17). Run via `make backup`.
set -eu
stamp=$(date +%Y%m%d-%H%M%S)
out=/work/backups
mkdir -p "$out"
pyocd cmd -t nrf52832 -c "savemem 0x10001000 0x400 $out/uicr-$stamp.bin" \
                      -c "savemem 0x00000000 0x80000 $out/flash-$stamp.bin" \
                      -c "read32 0x10001080 2" | tee "$out/mac-$stamp.txt"
echo "Saved to backups/*-$stamp.* (UICR, full flash, CUSTOMER[0..1])"
