#ifndef RC15_H
#define RC15_H
#include <stdint.h>
#include <stddef.h>
#define RC_GAP UINT16_MAX
#ifdef __cplusplus
extern "C" {
#endif
/* Use non-null output pointers. 1 valid, 0 no usable speed, -1 malformed.
   Speed is cm/s. PVT timestamp is GPS week ms and accuracy is mm/s. */
int rc_pvt(const uint8_t *f,size_t len,uint32_t *tow,uint32_t *acc,uint16_t *cms);
int rc_rmc(const char *line,uint16_t *cms);
uint16_t rc_best5(const uint16_t *x,size_t n);
int rc_csv(char out[21],uint32_t i,uint16_t v);
#ifdef __cplusplus
}
#endif
#endif
