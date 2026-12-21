cmake_minimum_required(VERSION 3.20.0)
list(APPEND BOARD_ROOT ${CMAKE_CURRENT_LIST_DIR}/..)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(rc15_logger)
target_include_directories(app PRIVATE ${CMAKE_CURRENT_LIST_DIR}/../../software)
target_sources(app PRIVATE
  src/main.c src/gps.c src/runlog.c src/ble.c src/battery.c
  ${CMAKE_CURRENT_LIST_DIR}/../../software/rc15.c)
