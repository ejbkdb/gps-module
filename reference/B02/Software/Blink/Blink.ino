// RC15 B02 | nRF52832 | Arduino nRF5, no SoftDevice. Bench test only.
#include <nrf.h>
const uint32_t runLed = 1UL << 7;  // P0.07 -> R5 -> D1
void setup() {
  NRF_GPIO->OUTCLR = runLed;
  NRF_GPIO->DIRSET = runLed;
}
void loop() {
  NRF_GPIO->OUTSET = runLed;
  delay(150);
  NRF_GPIO->OUTCLR = runLed;
  delay(850);
}
