/* Speed log in the "runlog" flash partition.
 *
 * Each 4 KiB page belongs to one run:
 *   0  u32 magic "R15L"   4 u16 run id   6 u16 page seq in run
 *   8  u16 rate (Hz)     10 u16 0
 *  12  u16 count         14 u16 CRC-16/CCITT of the data   <- commit word, written last
 *  16  u16 samples[2040]
 * Stored sample = cm/s + 1, 0 = gap (no valid fix), 0xFFFF = erased.
 * Samples are written in 32-sample chunks, so a power cut loses at most
 * 3.2 s; on boot an uncommitted page is recovered by scanning to the first
 * erased slot. Runs occupy consecutive pages; recording stops when full. */
#include <zephyr/kernel.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/crc.h>
#include <zephyr/logging/log.h>
#include <errno.h>
#include <string.h>
#include "rc15.h"
#include "app.h"

LOG_MODULE_REGISTER(runlog, LOG_LEVEL_INF);

#define PAGE 4096u
#define HDR 16u
#define PER_PAGE ((PAGE - HDR) / 2u)
#define MAGIC 0x4c353152u /* "R15L" */
#define CHUNK 32u
#define MAX_PAGES (PARTITION_SIZE(runlog_partition) / PAGE)

struct page_info {
	uint16_t run, seq, count; /* run 0 = free */
};

static const struct flash_area *fa;
static struct page_info pages[MAX_PAGES];
static K_MUTEX_DEFINE(lock);

static struct {
	bool active;
	uint16_t run, seq;
	int page;            /* page index being filled */
	uint32_t in_page;    /* samples written to flash in this page */
	uint32_t total;
	uint16_t chunk[CHUNK];
	uint32_t chunk_n;
	uint16_t crc;
} cur;

static uint16_t enc(uint16_t cms) { return cms == RC_GAP ? 0 : (cms >= 0xfffe ? 0xfffe : cms + 1); }
static uint16_t dec(uint16_t s) { return s == 0 ? RC_GAP : s - 1; }

static int scan_page(int i)
{
	uint32_t hdr[4];
	off_t base = (off_t)i * PAGE;

	pages[i] = (struct page_info){0};
	if (flash_area_read(fa, base, hdr, sizeof(hdr))) {
		return -EIO;
	}
	if (hdr[0] != MAGIC) {
		return 0;
	}
	pages[i].run = hdr[1] & 0xffff;
	pages[i].seq = hdr[1] >> 16;
	if (hdr[3] != 0xffffffffu) {
		pages[i].count = hdr[3] & 0xffff;
		return 0;
	}
	/* Uncommitted (power lost while recording): count written samples. */
	uint16_t s[64];
	uint32_t n = 0;

	for (off_t o = base + HDR; o < base + PAGE && n < PER_PAGE; o += sizeof(s)) {
		flash_area_read(fa, o, s, sizeof(s));
		for (size_t k = 0; k < ARRAY_SIZE(s) && n < PER_PAGE; k++, n++) {
			if (s[k] == 0xffff) {
				goto done;
			}
		}
	}
done:
	pages[i].count = n;
	LOG_WRN("recovered uncommitted page %d of run %u: %u samples", i, pages[i].run, n);
	return 0;
}

int runlog_init(void)
{
	int err = flash_area_open(PARTITION_ID(runlog_partition), &fa);

	if (err) {
		return err;
	}
	for (int i = 0; i < (int)MAX_PAGES; i++) {
		scan_page(i);
	}
	LOG_INF("runlog: %d of %d pages free", runlog_free_pages(), (int)MAX_PAGES);
	return 0;
}

static int next_free_page(int from)
{
	/* Pages are used in order; only the tail after the last used page is free. */
	int last = -1;

	for (int i = 0; i < (int)MAX_PAGES; i++) {
		if (pages[i].run) {
			last = i;
		}
	}
	int p = MAX(from, last + 1);

	return p < (int)MAX_PAGES ? p : -ENOSPC;
}

int runlog_free_pages(void)
{
	int p = next_free_page(0);

	return p < 0 ? 0 : (int)MAX_PAGES - p;
}

static int open_page(void)
{
	int p = next_free_page(cur.page + 1);

	if (p < 0) {
		return p;
	}
	uint32_t hdr[3] = {MAGIC, cur.run | ((uint32_t)cur.seq << 16), RC15_RATE_HZ};
	int err = flash_area_write(fa, (off_t)p * PAGE, hdr, sizeof(hdr));

	if (err) {
		return err;
	}
	cur.page = p;
	cur.in_page = 0;
	cur.crc = 0xffff;
	pages[p] = (struct page_info){.run = cur.run, .seq = cur.seq, .count = 0};
	return 0;
}

static int commit_page(void)
{
	uint32_t commit = cur.in_page | ((uint32_t)cur.crc << 16);
	int err = flash_area_write(fa, (off_t)cur.page * PAGE + 12, &commit, sizeof(commit));

	pages[cur.page].count = cur.in_page;
	cur.seq++;
	return err;
}

static int flush_chunk(void)
{
	if (!cur.chunk_n) {
		return 0;
	}
	uint32_t n = cur.chunk_n;
	uint32_t bytes = ROUND_UP(n * 2, 4);

	if (n & 1) {
		cur.chunk[n] = 0xffff; /* pad to a word; count says where data ends */
	}
	off_t o = (off_t)cur.page * PAGE + HDR + cur.in_page * 2;
	int err = flash_area_write(fa, o, cur.chunk, bytes);

	cur.crc = crc16_ccitt(cur.crc, (uint8_t *)cur.chunk, n * 2);
	cur.in_page += n;
	cur.chunk_n = 0;
	pages[cur.page].count = cur.in_page;
	return err;
}

int runlog_start(uint16_t *run_id)
{
	int err = 0;

	k_mutex_lock(&lock, K_FOREVER);
	if (cur.active) {
		err = -EALREADY;
		goto out;
	}
	uint16_t max = 0;

	for (int i = 0; i < (int)MAX_PAGES; i++) {
		max = MAX(max, pages[i].run);
	}
	if (max == 0xffff) {
		err = -ENOSPC;
		goto out;
	}
	memset(&cur, 0, sizeof(cur));
	cur.run = max + 1;
	cur.page = -1;
	err = open_page();
	if (err) {
		goto out;
	}
	cur.active = true;
	*run_id = cur.run;
	LOG_INF("run %u started at page %d", cur.run, cur.page);
out:
	k_mutex_unlock(&lock);
	return err;
}

int runlog_append(uint16_t cms)
{
	int err = 0;

	k_mutex_lock(&lock, K_FOREVER);
	if (!cur.active) {
		err = -EINVAL;
		goto out;
	}
	cur.chunk[cur.chunk_n++] = enc(cms);
	cur.total++;
	if (cur.chunk_n == CHUNK || cur.in_page + cur.chunk_n == PER_PAGE) {
		err = flush_chunk();
		if (!err && cur.in_page == PER_PAGE) {
			err = commit_page();
			if (!err) {
				err = open_page();
			}
			if (err == -ENOSPC) {
				LOG_WRN("runlog full, stopping run %u", cur.run);
				cur.active = false;
			}
		}
	}
out:
	k_mutex_unlock(&lock);
	return err;
}

int runlog_stop(void)
{
	int err = 0;

	k_mutex_lock(&lock, K_FOREVER);
	if (cur.active) {
		err = flush_chunk();
		if (!err) {
			err = commit_page();
		}
		cur.active = false;
		LOG_INF("run %u stopped, %u samples", cur.run, cur.total);
	}
	k_mutex_unlock(&lock);
	return err;
}

bool runlog_active(void) { return cur.active; }
uint16_t runlog_current(void) { return cur.active ? cur.run : 0; }
uint32_t runlog_current_count(void) { return cur.active ? cur.total : 0; }

uint32_t runlog_length(uint16_t run)
{
	uint32_t n = 0;

	if (!run || (cur.active && run == cur.run)) {
		return 0;
	}
	for (int i = 0; i < (int)MAX_PAGES; i++) {
		if (pages[i].run == run) {
			n += pages[i].count;
		}
	}
	return n;
}

int runlog_list(uint16_t *ids, uint32_t *counts, int max)
{
	int k = 0;

	for (int i = 0; i < (int)MAX_PAGES && k < max; i++) {
		if (pages[i].run && pages[i].seq == 0 && !(cur.active && pages[i].run == cur.run)) {
			ids[k] = pages[i].run;
			counts[k] = runlog_length(pages[i].run);
			k++;
		}
	}
	return k;
}

int runlog_read(uint16_t run, uint32_t index, uint16_t *out, uint32_t n)
{
	uint32_t got = 0, base = 0;

	/* Pages of a run are consecutive and in seq order. */
	for (int i = 0; i < (int)MAX_PAGES && got < n; i++) {
		if (pages[i].run != run) {
			continue;
		}
		uint32_t cnt = pages[i].count;

		if (index + got < base + cnt) {
			uint32_t off = index + got - base;
			uint32_t take = MIN(cnt - off, n - got);

			if (flash_area_read(fa, (off_t)i * PAGE + HDR + off * 2, out + got, take * 2)) {
				return -EIO;
			}
			got += take;
		}
		base += cnt;
	}
	for (uint32_t k = 0; k < got; k++) {
		out[k] = dec(out[k]);
	}
	return got;
}

int runlog_erase_all(void)
{
	k_mutex_lock(&lock, K_FOREVER);
	int err = cur.active ? -EBUSY : flash_area_erase(fa, 0, fa->fa_size);

	if (!err) {
		memset(pages, 0, sizeof(pages));
		LOG_INF("runlog erased");
	}
	k_mutex_unlock(&lock);
	return err;
}
