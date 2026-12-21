/* BLE: Nordic UART Service carrying the RC15 line protocol.
 *
 *   GET <run> 0      -> BEGIN <run> <N>, N rows "i,cms" ("i," = gap), END <crc32>
 *   LIST             -> RUN <id> <n> ... OK
 *   STATUS           -> STATUS rec=<0|1> run=<id> n=<n> fix=<0|1> mv=<mV> free=<pages> ok=<frames> bad=<frames>
 *   START / STOP     -> OK <run> | ERR <reason>
 * CRC-32/ISO-HDLC covers the row bytes including every LF (check value of
 * "123456789" is cbf43926). Rows match rc_csv() and Phone/index.html.
 * Erasing is deliberately not exposed over BLE (5 s button press only). */
#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/services/nus.h>
#include <zephyr/sys/crc.h>
#include <zephyr/logging/log.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rc15.h"
#include "app.h"

LOG_MODULE_REGISTER(ble, LOG_LEVEL_INF);

static const struct bt_data ad[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),
	BT_DATA(BT_DATA_NAME_COMPLETE, CONFIG_BT_DEVICE_NAME, sizeof(CONFIG_BT_DEVICE_NAME) - 1),
};
static const struct bt_data sd[] = {
	BT_DATA_BYTES(BT_DATA_UUID128_ALL, BT_UUID_NUS_SRV_VAL),
};

static struct bt_conn *conn;
K_MSGQ_DEFINE(cmd_q, 32, 4, 4);

/* Outgoing bytes are packed into notifications of up to MTU-3 bytes. */
static uint8_t txbuf[244];
static size_t txlen;

static size_t payload_max(void)
{
	size_t m = conn ? bt_gatt_get_mtu(conn) - 3 : 20;

	return MIN(m, sizeof(txbuf));
}

static int tx_flush(void)
{
	while (txlen) {
		if (!conn) {
			txlen = 0;
			return -ENOTCONN;
		}
		int err = bt_nus_send(conn, txbuf, txlen);

		if (err == -ENOMEM || err == -EAGAIN || err == -ENOBUFS) {
			k_msleep(5); /* controller buffers full: back off */
			continue;
		}
		txlen = 0;
		return err;
	}
	return 0;
}

static int tx(const char *s, size_t n)
{
	while (n) {
		size_t room = payload_max() - txlen;
		size_t k = MIN(room, n);

		memcpy(txbuf + txlen, s, k);
		txlen += k;
		s += k;
		n -= k;
		if (txlen == payload_max()) {
			int err = tx_flush();

			if (err) {
				return err;
			}
		}
	}
	return 0;
}

static int txf(const char *fmt, ...)
{
	char line[96];
	va_list ap;

	va_start(ap, fmt);
	int n = vsnprintf(line, sizeof(line), fmt, ap);

	va_end(ap);
	return tx(line, MIN(n, (int)sizeof(line) - 1));
}

static void cmd_get(uint16_t run, uint32_t start)
{
	uint32_t n = runlog_length(run);

	if (start != 0) {
		txf("ERR resume unsupported\n");
		return;
	}
	if (!n) {
		txf(runlog_active() && run == runlog_current() ? "ERR busy\n" : "ERR no run\n");
		return;
	}
	txf("BEGIN %u %u\n", run, n);
	tx_flush();
	uint32_t crc = 0;
	uint16_t s[32];

	for (uint32_t i = 0; i < n;) {
		int got = runlog_read(run, i, s, MIN(ARRAY_SIZE(s), n - i));

		if (got <= 0) {
			txf("ERR read\n");
			return;
		}
		for (int k = 0; k < got; k++, i++) {
			char row[21];
			int len = rc_csv(row, i, s[k]);

			crc = crc32_ieee_update(crc, (uint8_t *)row, len);
			if (tx(row, len)) {
				LOG_WRN("transfer aborted at %u", i);
				return;
			}
		}
	}
	txf("END %08x\n", crc);
	LOG_INF("sent run %u, %u rows", run, n);
}

static void handle(char *line)
{
	char *arg = strchr(line, ' ');

	if (arg) {
		*arg++ = 0;
	}
	if (!strcmp(line, "GET") && arg) {
		char *end;
		unsigned long run = strtoul(arg, &end, 10);

		cmd_get((uint16_t)run, (uint32_t)strtoul(end, NULL, 10));
	} else if (!strcmp(line, "LIST")) {
		uint16_t ids[30];
		uint32_t counts[30];
		int k = runlog_list(ids, counts, ARRAY_SIZE(ids));

		for (int i = 0; i < k; i++) {
			txf("RUN %u %u\n", ids[i], counts[i]);
		}
		txf("OK\n");
	} else if (!strcmp(line, "STATUS")) {
		txf("STATUS rec=%d run=%u n=%u fix=%d mv=%d free=%d ok=%u bad=%u\n",
		    runlog_active(), runlog_current(), runlog_current_count(), gps_has_fix(),
		    battery_mv(), runlog_free_pages(), gps_frames_ok(), gps_frames_bad());
	} else if (!strcmp(line, "START")) {
		int err = app_record_start();

		err ? txf("ERR %d\n", err) : txf("OK %u\n", runlog_current());
	} else if (!strcmp(line, "STOP")) {
		int err = app_record_stop();

		err ? txf("ERR %d\n", err) : txf("OK\n");
	} else {
		txf("ERR unknown\n");
	}
	tx_flush();
}

static void ble_thread(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	char line[32];

	for (;;) {
		k_msgq_get(&cmd_q, line, K_FOREVER);
		handle(line);
	}
}

K_THREAD_DEFINE(ble_tid, 2048, ble_thread, NULL, NULL, NULL, 7, 0, 0);

static void received(struct bt_conn *c, const void *data, uint16_t len, void *ctx)
{
	ARG_UNUSED(c);
	ARG_UNUSED(ctx);
	static char acc[32];
	static size_t n;
	const char *p = data;

	for (uint16_t i = 0; i < len; i++) {
		if (p[i] == '\n') {
			acc[n] = 0;
			if (n && k_msgq_put(&cmd_q, acc, K_NO_WAIT)) {
				LOG_WRN("command dropped");
			}
			n = 0;
		} else if (p[i] != '\r' && n < sizeof(acc) - 1) {
			acc[n++] = p[i];
		}
	}
}

static struct bt_nus_cb nus_cb = {.received = received};

static void connected(struct bt_conn *c, uint8_t err)
{
	if (!err) {
		conn = bt_conn_ref(c);
		LOG_INF("connected");
	}
}

static void disconnected(struct bt_conn *c, uint8_t reason)
{
	ARG_UNUSED(c);
	if (conn) {
		bt_conn_unref(conn);
		conn = NULL;
	}
	LOG_INF("disconnected (0x%02x)", reason);
}

static void recycled(void)
{
	bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
}

BT_CONN_CB_DEFINE(conn_cb) = {
	.connected = connected,
	.disconnected = disconnected,
	.recycled = recycled,
};

int ble_init(void)
{
	int err = bt_nus_cb_register(&nus_cb, NULL);

	if (!err) {
		err = bt_enable(NULL);
	}
	if (!err) {
		err = bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
	}
	LOG_INF("BLE %s", err ? "failed" : "advertising as " CONFIG_BT_DEVICE_NAME);
	return err;
}
