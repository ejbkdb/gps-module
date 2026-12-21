/* GPS: power switch (Q2), UART receive, UBX/NMEA framing and SAM-M10Q setup.
 *
 * The SAM-M10Q powers up at 9600 baud, NMEA, 4 Hz-capable default
 * constellations. At every power-up we (RAM layer only, nothing permanent):
 *   1. switch its UART1 to 115200 and follow with the nRF UART,
 *   2. reduce to GPS + Galileo (u-blox: required for 10 Hz on M10),
 *   3. set 100 ms measurement rate, enable UBX-NAV-PVT, disable NMEA.
 * RMC sentences are still parsed as a fallback.
 * Key IDs: u-blox M10 SPG 5.10 interface description (UBX-21035062). */
#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/pm/device.h>
#include <zephyr/sys/ring_buffer.h>
#include <zephyr/logging/log.h>
#include <string.h>
#include "rc15.h"
#include "app.h"

LOG_MODULE_REGISTER(gps, LOG_LEVEL_INF);

static const struct device *const uart = DEVICE_DT_GET(DT_ALIAS(gps_uart));
static const struct gpio_dt_spec gps_on = GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), gps_on_gpios);

RING_BUF_DECLARE(rx_ring, 1024);
static K_SEM_DEFINE(rx_sem, 0, 1);
static gps_epoch_cb epoch_cb;
static bool powered, fix;
static uint32_t ok_frames, bad_frames;
static int64_t last_pvt_ms;

static void uart_isr(const struct device *dev, void *user_data)
{
	ARG_UNUSED(user_data);
	uint8_t buf[32];

	uart_irq_update(dev);
	while (uart_irq_rx_ready(dev)) {
		int n = uart_fifo_read(dev, buf, sizeof(buf));

		if (n <= 0) {
			break;
		}
		if (ring_buf_put(&rx_ring, buf, n) < (uint32_t)n) {
			bad_frames++; /* overflow: parser resynchronises */
		}
		k_sem_give(&rx_sem);
	}
}

static void ubx_send(uint8_t cls, uint8_t id, const uint8_t *payload, uint16_t len)
{
	uint8_t hdr[6] = {0xb5, 0x62, cls, id, len & 0xff, len >> 8};
	uint8_t a = 0, b = 0;

	for (int i = 2; i < 6; i++) {
		a += hdr[i];
		b += a;
	}
	for (int i = 0; i < len; i++) {
		a += payload[i];
		b += a;
	}
	for (int i = 0; i < 6; i++) {
		uart_poll_out(uart, hdr[i]);
	}
	for (int i = 0; i < len; i++) {
		uart_poll_out(uart, payload[i]);
	}
	uart_poll_out(uart, a);
	uart_poll_out(uart, b);
}

static void set_baud(uint32_t baud)
{
	struct uart_config c;

	if (!uart_config_get(uart, &c) && c.baudrate != baud) {
		c.baudrate = baud;
		uart_configure(uart, &c);
	}
}

/* UBX-CFG-VALSET, RAM layer only. */
static void gps_configure(void)
{
	static const uint8_t baud[] = {
		0x00, 0x01, 0x00, 0x00,                         /* version 0, layer RAM */
		0x01, 0x00, 0x52, 0x40, 0x00, 0xc2, 0x01, 0x00, /* CFG-UART1-BAUDRATE = 115200 */
	};
	static const uint8_t cfg[] = {
		0x00, 0x01, 0x00, 0x00,
		0x1f, 0x00, 0x31, 0x10, 1,                      /* CFG-SIGNAL-GPS_ENA = 1 */
		0x21, 0x00, 0x31, 0x10, 1,                      /* CFG-SIGNAL-GAL_ENA = 1 */
		0x22, 0x00, 0x31, 0x10, 0,                      /* CFG-SIGNAL-BDS_ENA = 0 */
		0x24, 0x00, 0x31, 0x10, 0,                      /* CFG-SIGNAL-QZSS_ENA = 0 */
		0x25, 0x00, 0x31, 0x10, 0,                      /* CFG-SIGNAL-GLO_ENA = 0 */
		0x01, 0x00, 0x21, 0x30, 100, 0,                 /* CFG-RATE-MEAS = 100 ms */
		0x07, 0x00, 0x91, 0x20, 1,                      /* CFG-MSGOUT-UBX_NAV_PVT_UART1 = 1 */
		0x02, 0x00, 0x74, 0x10, 0,                      /* CFG-UART1OUTPROT-NMEA = 0 */
	};
	set_baud(9600);                 /* module default after power-up */
	ubx_send(0x06, 0x8a, baud, sizeof(baud));
	k_msleep(20);                   /* let the last bytes leave, module switches */
	set_baud(115200);
	k_msleep(20);
	ubx_send(0x06, 0x8a, cfg, sizeof(cfg));
	LOG_INF("sent CFG-VALSET: 115200, GPS+GAL, 10 Hz NAV-PVT, NMEA off");
}

void gps_power(bool on)
{
	if (on == powered) {
		return;
	}
	powered = on;
	fix = false;
	if (on) {
		pm_device_action_run(uart, PM_DEVICE_ACTION_RESUME);
		gpio_pin_set_dt(&gps_on, 1);
		uart_irq_rx_enable(uart);
	} else {
		/* Suspend the UART so its idle-high TX pin is released (sleep pinctrl)
		 * and cannot back-power the switched-off GPS through R3. */
		uart_irq_rx_disable(uart);
		gpio_pin_set_dt(&gps_on, 0);
		pm_device_action_run(uart, PM_DEVICE_ACTION_SUSPEND);
	}
	LOG_INF("GPS power %s", on ? "on" : "off");
}

bool gps_powered(void) { return powered; }
bool gps_has_fix(void) { return fix && k_uptime_get() - last_pvt_ms < 1500; }
uint32_t gps_frames_ok(void) { return ok_frames; }
uint32_t gps_frames_bad(void) { return bad_frames; }

/* Byte-wise framing for UBX (B5 62 ...) and NMEA ($ ... LF). */
static void parse_byte(uint8_t c)
{
	static uint8_t ubx[100];
	static size_t ubx_n, ubx_len;
	static char line[100];
	static size_t line_n;
	static bool in_line;

	/* UBX */
	if (ubx_n == 0 && c != 0xb5) {
		goto nmea;
	}
	if (ubx_n == 1 && c != 0x62) {
		ubx_n = 0;
		goto nmea;
	}
	ubx[ubx_n++] = c;
	if (ubx_n == 6) {
		ubx_len = ubx[4] | (ubx[5] << 8);
		if (ubx_len + 8 > sizeof(ubx)) {
			/* not a frame we keep (ACKs etc. are shorter; skip big ones) */
			ubx_n = 0;
		}
	}
	if (ubx_n >= 6 && ubx_n == ubx_len + 8) {
		if (ubx[2] == 0x01 && ubx[3] == 0x07) {
			uint32_t tow = 0, acc = 0;
			uint16_t cms;
			int r = rc_pvt(ubx, ubx_n, &tow, &acc, &cms);

			if (r < 0) {
				bad_frames++;
			} else {
				ok_frames++;
				fix = (r == 1);
				last_pvt_ms = k_uptime_get();
				if (epoch_cb) {
					epoch_cb(cms, tow, true);
				}
			}
		} else if (ubx[2] == 0x05) {
			LOG_INF("UBX-ACK-%s for %02x %02x", ubx[3] ? "ACK" : "NAK", ubx[6], ubx[7]);
		}
		ubx_n = 0;
	}
	return;

nmea:
	if (c == '$') {
		in_line = true;
		line_n = 0;
	}
	if (!in_line) {
		return;
	}
	if (line_n < sizeof(line) - 1) {
		line[line_n++] = c;
	} else {
		in_line = false;
		bad_frames++;
		return;
	}
	if (c == '\n') {
		line[line_n] = 0;
		in_line = false;
		if (!strncmp(line + 3, "RMC,", 4)) {
			uint16_t cms;
			int r = rc_rmc(line, &cms);

			if (r < 0) {
				bad_frames++;
			} else if (k_uptime_get() - last_pvt_ms > 2000) {
				/* NMEA only (NAV-PVT not active): no GPS time, so no gap detection. */
				ok_frames++;
				fix = (r == 1);
				if (epoch_cb) {
					epoch_cb(cms, 0, false);
				}
			}
		}
	}
}

static void gps_thread(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	int64_t powered_at = 0;
	int tries = 0;
	bool was_powered = false;

	for (;;) {
		k_sem_take(&rx_sem, K_MSEC(500));
		uint8_t buf[64];
		uint32_t n;

		while ((n = ring_buf_get(&rx_ring, buf, sizeof(buf))) > 0) {
			for (uint32_t i = 0; i < n; i++) {
				parse_byte(buf[i]);
			}
		}
		if (powered && !was_powered) {
			powered_at = k_uptime_get();
			tries = 0;
		}
		was_powered = powered;
		/* Configure ~1 s after power-up, retry every 3 s until NAV-PVT flows. */
		if (powered && tries < 5 && k_uptime_get() - last_pvt_ms > 3000 &&
		    k_uptime_get() - powered_at > 1000 + 3000 * tries) {
			gps_configure();
			tries++;
		}
	}
}

K_THREAD_DEFINE(gps_tid, 2048, gps_thread, NULL, NULL, NULL, 5, 0, 0);

int gps_init(gps_epoch_cb cb)
{
	epoch_cb = cb;
	if (!gpio_is_ready_dt(&gps_on) || !device_is_ready(uart)) {
		return -ENODEV;
	}
	gpio_pin_configure_dt(&gps_on, GPIO_OUTPUT_INACTIVE);
	uart_irq_callback_user_data_set(uart, uart_isr, NULL);
	pm_device_action_run(uart, PM_DEVICE_ACTION_SUSPEND); /* until gps_power(true) */
	return 0;
}
