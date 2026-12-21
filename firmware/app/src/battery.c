/* Battery voltage: VSENSE = VBAT / 2 (R1/R2 100k + C9) on AIN2. */
#include <zephyr/kernel.h>
#include <zephyr/drivers/adc.h>
#include "app.h"

static const struct adc_dt_spec ch = ADC_DT_SPEC_GET(DT_PATH(zephyr_user));
static K_MUTEX_DEFINE(lock);

int battery_init(void)
{
	return adc_is_ready_dt(&ch) ? adc_channel_setup_dt(&ch) : -ENODEV;
}

int battery_mv(void)
{
	int16_t raw;
	struct adc_sequence seq = {.buffer = &raw, .buffer_size = sizeof(raw)};
	int err;

	k_mutex_lock(&lock, K_FOREVER);
	err = adc_sequence_init_dt(&ch, &seq);
	if (!err) {
		err = adc_read_dt(&ch, &seq);
	}
	k_mutex_unlock(&lock);
	if (err) {
		return err;
	}
	int32_t mv = raw;

	err = adc_raw_to_millivolts_dt(&ch, &mv);
	return err ? err : (int)(mv * 2); /* undo the divider; calibrate per board */
}
