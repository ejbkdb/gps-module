/* RC15 first power-up test: LED pulses once per second, the button lights it
 * solid, and a heartbeat prints on the USB serial port. GPS stays powered off. */
#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>

static const struct gpio_dt_spec led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);
static const struct gpio_dt_spec btn = GPIO_DT_SPEC_GET(DT_ALIAS(sw0), gpios);
static const struct gpio_dt_spec gps_on = GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), gps_on_gpios);

int main(void)
{
	gpio_pin_configure_dt(&gps_on, GPIO_OUTPUT_INACTIVE);
	gpio_pin_configure_dt(&led, GPIO_OUTPUT_INACTIVE);
	gpio_pin_configure_dt(&btn, GPIO_INPUT);
	for (uint32_t n = 0;; n++) {
		bool pressed = gpio_pin_get_dt(&btn) > 0;
		gpio_pin_set_dt(&led, 1);
		k_msleep(150);
		gpio_pin_set_dt(&led, pressed);
		k_msleep(850);
		printk("rc15 blinky %u button=%d\n", n, pressed);
	}
	return 0;
}
