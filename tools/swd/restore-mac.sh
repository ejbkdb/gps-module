#!/bin/sh
# Write CUSTOMER[0] and CUSTOMER[1] back from the newest UICR backup.
# Only needed if you want the label's public MAC; Zephyr uses the FICR
# random static address by default.
set -eu
f=$(ls -1 /work/backups/uicr-*.bin | tail -1)
w0=$(od -An -tx4 -j $((0x80)) -N4 "$f" | tr -d ' ')
w1=$(od -An -tx4 -j $((0x84)) -N4 "$f" | tr -d ' ')
echo "Restoring CUSTOMER[0]=0x$w0 CUSTOMER[1]=0x$w1 from $f"
pyocd cmd -t nrf52832 -c "write32 0x4001e504 1" -c "write32 0x10001080 0x$w0 0x$w1" \
                      -c "write32 0x4001e504 0" -c "read32 0x10001080 2" -c "reset"
