# RC15: every tool runs inside the pinned rc15-tools container.
# `make help` lists targets. Nothing here needs KiCad/Zephyr on the host.

IMAGE   ?= rc15-tools:b03
UID_GID := $(shell id -u):$(shell id -g)
PLUGDEV := $(shell getent group plugdev | cut -d: -f3)
RUN      = docker run --rm -u $(UID_GID) -v $(CURDIR):/work -w /work $(IMAGE)
RUN_IT   = docker run --rm -it -u $(UID_GID) -v $(CURDIR):/work -w /work $(IMAGE)
# USB for the debug probe (hot-plug safe): bind /dev/bus/usb + allow USB char devices.
USB      = -v /dev/bus/usb:/dev/bus/usb --device-cgroup-rule='c 189:* rmw' $(if $(PLUGDEV),--group-add $(PLUGDEV))
RUN_USB  = docker run --rm -it -u $(UID_GID) $(USB) -v $(CURDIR):/work -w /work $(IMAGE)
PYOCD    = pyocd
TARGET   = -t nrf52832

.PHONY: help image shell hw hw-finish panel fw blinky test probe backup flash flash-blinky rtt erase restore-mac kicad clean

help:
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-13s %s\n", $$1, $$2}'

image: ## Build the tool container (once; ~13 GB, then fully offline)
	docker build -t $(IMAGE) -f tools/docker/Dockerfile tools/docker

shell: ## Interactive shell with every tool on PATH
	$(RUN_IT) bash

hw: ## Regenerate schematic + PCB, autoroute, ERC/DRC, Gerbers, JLC files, panel
	$(RUN) python3 hardware/gen/build.py all

hw-finish: ## After hand-editing the PCB in KiCad: checks + fab outputs only (no re-route)
	$(RUN) python3 hardware/gen/build.py finish panel

fw: ## Build the logger firmware and the blinky bring-up test
	$(RUN) west build -p auto -b rc15/nrf52832 -d build/app firmware/app
	$(RUN) west build -p auto -b rc15/nrf52832 -d build/blinky firmware/blinky

test: ## Host tests: C parsers + phone viewer logic
	$(RUN) bash -c 'cd software && gcc -std=c11 -Wall -Wextra -Werror rc15.c check.c -o /tmp/check && /tmp/check && node check-phone.cjs'

probe: ## List connected debug probes
	$(RUN_USB) $(PYOCD) list

backup: ## FIRST THING on a new board: save factory flash + UICR (BLE MAC) to backups/
	@mkdir -p backups
	$(RUN_USB) bash tools/swd/backup.sh

flash-blinky: ## Program the bring-up test (LED pulses 1/s)
	$(RUN_USB) $(PYOCD) flash $(TARGET) --erase chip build/blinky/zephyr/zephyr.hex

flash: ## Program the logger firmware
	$(RUN_USB) $(PYOCD) flash $(TARGET) --erase chip build/app/zephyr/zephyr.hex

rtt: ## Live log over SWD (Ctrl-C to quit)
	$(RUN_USB) $(PYOCD) rtt $(TARGET)

erase: ## Full chip erase / unlock (asks first; run `make backup` before)
	@read -p "Erase the whole nRF52832 incl. UICR? [y/N] " a && [ "$$a" = y ]
	$(RUN_USB) $(PYOCD) erase $(TARGET) --mass

restore-mac: ## Write the backed-up factory BLE MAC back into UICR CUSTOMER[0..1]
	$(RUN_USB) bash tools/swd/restore-mac.sh

kicad: ## Open the project in the KiCad 10 GUI (X11/XWayland)
	xhost +SI:localuser:$(shell id -un) >/dev/null 2>&1 || true
	docker run --rm -it -u $(UID_GID) -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
	  -v $(CURDIR):/work -w /work/hardware $(IMAGE) kicad RC15.kicad_pro

clean: ## Remove build outputs (not the committed fab files)
	rm -rf build
