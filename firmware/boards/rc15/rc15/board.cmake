# Default runner is pyOCD (Raspberry Pi Debug Probe / any CMSIS-DAP probe).
board_runner_args(pyocd "--target=nrf52832" "--frequency=4000000")
board_runner_args(jlink "--device=nRF52832_xxAA" "--speed=4000")
board_runner_args(openocd "--cmd-pre-init=source [find interface/cmsis-dap.cfg]" "--cmd-pre-init=transport select swd")
include(${ZEPHYR_BASE}/boards/common/pyocd.board.cmake)
include(${ZEPHYR_BASE}/boards/common/openocd-nrf5.board.cmake)
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
