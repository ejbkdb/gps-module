# Same overlap suppression as the upstream nRF52832 boards.
list(APPEND EXTRA_DTC_FLAGS "-Wno-unique_unit_address_if_enabled")
