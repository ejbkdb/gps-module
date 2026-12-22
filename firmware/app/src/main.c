/* RC15 logger: records GPS ground speed at 10 Hz to flash, serves runs over BLE.
 *
 * Button: short press = start/stop recording, hold 5 s = erase all runs.
 * LED:    1 short blink/s = no fix, 2 blinks/s = fix, mostly on = recording,
 *         fast flicker = low battery (GPS switched off).
 * Debug output goes to the USB serial port (CDC ACM). */
#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>
#include "rc15.h"
#include "app.h"

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

#define LOW_MV 3450      /* stop + GPS off below this under load (provisional) */
#define RESUME_MV 3700   /* re-enable GPS after a pack swap/charge */
#define WEEK_MS 604800000u

static const struct gpio_dt_spec led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);
static const struct gpio_dt_spec btn = GPIO_DT_SPEC_GET(DT_ALIAS(sw0), gpios);
static bool low_batt;
static uint32_t last_tow;
static bool have_tow;

/* GPS epoch -> log slot. With GPS time, missing 100 ms epochs become gaps
 * (never zero speed) and repeated epochs are dropped. */
static void on_epoch(uint16_t cms, uint32_t tow, bool has_tow)
{
	if (!runlog_active()) {
		have_tow = false;
		return;
	}
	if (has_tow) {
		if (have_tow) {
			uint32_t d = (tow + WEEK_MS - last_tow) % WEEK_MS;
			uint32_t slots = (d + 50) / 100;

			if (slots == 0) {
				return; /* duplicate epoch */
			}
			if (slots <= 600) { /* longer outages are not padded */
				for (uint32_t i = 1; i < slots; i++) {
					runlog_append(RC_GAP);
				}
			}
		}
		last_tow = tow;
		have_tow = true;
	}
	runlog_append(cms);
}

int app_record_start(void)
{
	uint16_t run;

	if (low_batt) {
		return -EPERM;
	}
	have_tow = false;
	int err = runlog_start(&run);

	if (!err) {
		LOG_INF("recording run %u", run);
	}
	return err;
}

int app_record_stop(void)
{
	return runlog_stop();
}

static void led_pattern(int phase)
{
	/* phase: 0..9, 100 ms steps */
	bool on;

	if (low_batt) {
		on = phase & 1;
	} else if (runlog_active()) {
		on = phase != 0;
	} else if (gps_has_fix()) {
		on = phase == 0 || phase == 2;
	} else {
		on = phase == 0;
	}
	gpio_pin_set_dt(&led, on);
}

int main(void)
{
	int err;

	gpio_pin_configure_dt(&led, GPIO_OUTPUT_INACTIVE);
	gpio_pin_configure_dt(&btn, GPIO_INPUT);
	err = runlog_init();
	if (err) {
		LOG_ERR("runlog init %d", err);
	}
	err = battery_init();
	if (err) {
		LOG_ERR("battery init %d", err);
	}
	err = gps_init(on_epoch);
	if (err) {
		LOG_ERR("gps init %d", err);
	}
	err = ble_init();
	if (err) {
		LOG_ERR("ble init %d", err);
	}
	int mv = battery_mv();

	LOG_INF("RC15 B05 logger, VBAT %d mV", mv);
	if (mv < 0 || mv >= LOW_MV) {
		gps_power(true);
	} else {
		low_batt = true;
	}

	int held = 0, low_count = 0;
	bool was_pressed = false;

	for (uint32_t tick = 0;; tick++) {
		led_pattern(tick % 10);

		bool pressed = gpio_pin_get_dt(&btn) > 0;

		if (pressed) {
			held++;
			if (held == 50) { /* 5 s */
				app_record_stop();
				err = runlog_erase_all();
				LOG_INF("erase all: %d", err);
				for (int i = 0; i < 20; i++) {
					gpio_pin_toggle_dt(&led);
					k_msleep(50);
				}
			}
		} else if (was_pressed && held < 50) {
			err = runlog_active() ? app_record_stop() : app_record_start();
			LOG_INF("button: %s (%d)", runlog_active() ? "recording" : "stopped", err);
		}
		if (!pressed) {
			held = 0;
		}
		was_pressed = pressed;

		if (tick % 50 == 0) { /* battery every 5 s */
			mv = battery_mv();
			if (mv > 0 && mv < LOW_MV) {
				if (++low_count >= 3 && !low_batt) {
					LOG_WRN("battery low (%d mV): stop + GPS off", mv);
					app_record_stop();
					gps_power(false);
					low_batt = true;
				}
			} else {
				low_count = 0;
				if (low_batt && mv >= RESUME_MV) {
					low_batt = false;
					gps_power(true);
				}
			}
		}
		k_msleep(100);
	}
	return 0;
}
