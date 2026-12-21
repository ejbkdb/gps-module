/* RC15 logger: module interfaces. */
#ifndef RC15_APP_H
#define RC15_APP_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define RC15_RATE_HZ 10

/* gps.c: GPS power switch, UART framing, M10 configuration. */
typedef void (*gps_epoch_cb)(uint16_t cms, uint32_t tow_ms, bool has_tow);
int gps_init(gps_epoch_cb cb);
void gps_power(bool on);
bool gps_powered(void);
bool gps_has_fix(void);
uint32_t gps_frames_ok(void);
uint32_t gps_frames_bad(void);

/* runlog.c: speed log in the "runlog" flash partition. */
int runlog_init(void);
int runlog_start(uint16_t *run_id);
int runlog_append(uint16_t cms); /* RC_GAP for a missing epoch */
int runlog_stop(void);
bool runlog_active(void);
uint16_t runlog_current(void);
uint32_t runlog_current_count(void);
int runlog_list(uint16_t *ids, uint32_t *counts, int max);
uint32_t runlog_length(uint16_t run); /* 0 = no such completed run */
int runlog_read(uint16_t run, uint32_t index, uint16_t *out, uint32_t n);
int runlog_free_pages(void);
int runlog_erase_all(void);

/* ble.c: Nordic UART Service + download protocol (software/README.md). */
int ble_init(void);

/* battery.c */
int battery_init(void);
int battery_mv(void); /* VBAT in mV, <0 on error */

/* main.c: recording control shared with ble.c */
int app_record_start(void);
int app_record_stop(void);

#endif
