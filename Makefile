# RC15: every tool runs inside the pinned rc15-tools container.
# `make help` lists targets. Nothing here needs KiCad/Zephyr on the host.

IMAGE   ?= rc15-tools
UID_GID := $(shell id -u):$(shell id -g)
PLUGDEV := $(shell getent group plugdev | cut -d: -f3)
RUN      = docker run --rm -u $(UID_GID) -v $(CURDIR):/work -w /work $(IMAGE)
RUN_IT   = docker run --rm -it -u $(UID_GID) -v $(CURDIR):/work -w /work $(IMAGE)
# USB for the debug probe (hot-plug safe): bind /dev/bus/usb + allow USB char devices.
USB      = -v /dev/bus/usb:/dev/bus/usb --device-cgroup-rule='c 189:* rmw' $(if $(PLUGDEV),--group-add $(PLUGDEV))
RUN_USB  = docker run --rm -it -u $(UID_GID) $(USB) -v $(CURDIR):/work -w /work $(IMAGE)
PYOCD    = pyocd
REV     := $(shell sed -n 's/^REV = "\(.*\)"/\1/p' hardware/gen/design.py)
TARGET   = -t nrf52840

.PHONY: help image shell hw hw-finish fw test flash flash-blinky console probe bootloader erase kicad dist clean

help:
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-13s %s\n", $$1, $$2}'

image: ## Build the tool container (once; ~13 GB, then fully offline)
	docker build -t $(IMAGE) -f tools/docker/Dockerfile tools/docker

shell: ## Interactive shell with every tool on PATH
	$(RUN_IT) bash

hw: ## Regenerate schematic + PCB, autoroute, ERC/DRC, Gerbers, JLC files (+ panel if design.PANEL)
	$(RUN) python3 hardware/gen/build.py all

hw-finish: ## After hand-editing the PCB in KiCad: checks + fab outputs only (no re-route)
	$(RUN) python3 hardware/gen/build.py finish panel

fw: ## Build logger + blinky firmware (zephyr.uf2) for rc15/nrf52840
	$(RUN) west build -p auto -b rc15/nrf52840 -d build/app firmware/app
	$(RUN) west build -p auto -b rc15/nrf52840 -d build/blinky firmware/blinky

test: ## Host tests: C parsers + phone viewer logic
	$(RUN) bash -c 'cd software && gcc -std=c11 -Wall -Wextra -Werror rc15.c check.c -o /tmp/check && /tmp/check && node check-phone.cjs'

# ---- Everyday programming: USB-C + UF2 drag-and-drop (no probe) ------------
# Hold SW1 while plugging in USB-C: the board mounts as drive FTHR840BOOT.
UF2_DRIVE ?= $(firstword $(wildcard /media/$(USER)/FTHR840BOOT /run/media/$(USER)/FTHR840BOOT))

flash: ## Copy the logger UF2 to the FTHR840BOOT drive (hold SW1 while plugging USB)
	@test -n "$(UF2_DRIVE)" || { echo "FTHR840BOOT drive not mounted: hold SW1 and plug in USB-C"; exit 1; }
	cp build/app/zephyr/zephyr.uf2 "$(UF2_DRIVE)/" && sync && echo "flashed -> $(UF2_DRIVE)"

flash-blinky: ## Same, bring-up test (LED pulses 1/s)
	@test -n "$(UF2_DRIVE)" || { echo "FTHR840BOOT drive not mounted: hold SW1 and plug in USB-C"; exit 1; }
	cp build/blinky/zephyr/zephyr.uf2 "$(UF2_DRIVE)/" && sync && echo "flashed -> $(UF2_DRIVE)"

PORT ?= $(firstword $(wildcard /dev/serial/by-id/usb-ZEPHYR* /dev/ttyACM0))
console: ## Logger log/console over USB serial (Ctrl-] to quit)
	docker run --rm -it -u $(UID_GID) --device=$(PORT) $(if $(PLUGDEV),--group-add $(PLUGDEV)) $(shell getent group dialout | cut -d: -f3 | sed 's/^/--group-add /') $(IMAGE) python3 -m serial.tools.miniterm $(PORT) 115200

# ---- One time per board: load the UF2 bootloader over SWD (TP1-TP3) --------
BOOTLOADER = tools/bootloader/feather_nrf52840_express_bootloader-0.11.0_s140_6.1.1.hex
probe: ## List connected SWD probes (Raspberry Pi Debug Probe)
	$(RUN_USB) $(PYOCD) list

bootloader: ## ONE TIME: erase a blank E73 and load the Adafruit UF2 bootloader via SWD
	@cd tools/bootloader && sha256sum -c SHA256SUMS
	$(RUN_USB) $(PYOCD) flash $(TARGET) --erase chip $(BOOTLOADER)

erase: ## Full chip erase / unlock over SWD (asks first; removes the bootloader too)
	@read -p "Erase the whole nRF52840 incl. bootloader? [y/N] " a && [ "$$a" = y ]
	$(RUN_USB) $(PYOCD) erase $(TARGET) --mass

kicad: ## Open the project in the KiCad 10 GUI (X11/XWayland)
	xhost +SI:localuser:$(shell id -un) >/dev/null 2>&1 || true
	docker run --rm -it -u $(UID_GID) -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
	  -v $(CURDIR):/work -w /work/hardware $(IMAGE) kicad RC15.kicad_pro

dist: ## Zip the committed tree (no build outputs, no local files) into build/
	@git diff --quiet && git diff --cached --quiet || { echo "Uncommitted changes: commit first"; exit 1; }
	@mkdir -p build
	git archive --format=zip --prefix=rc15/ -o build/rc15-$(REV)-$$(git rev-parse --short HEAD).zip HEAD
	@ls -la build/rc15-*.zip

clean: ## Remove build outputs (not the committed fab files)
	rm -rf build
