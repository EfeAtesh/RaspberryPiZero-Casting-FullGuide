#include <stdint.h>
#include <stddef.h>

// RGB565 has room to blend the red and blue channels in parallel.
void blend565(uint16_t *out, const uint16_t *soft, const uint16_t *bright,
              size_t count, unsigned alpha) {
    for (size_t i = 0; i < count; ++i) {
        unsigned a = soft[i], b = bright[i];
        unsigned rb = ((a & 0xf81f) * (32-alpha) + (b & 0xf81f) * alpha) >> 5;
        unsigned g = ((a & 0x07e0) * (32-alpha) + (b & 0x07e0) * alpha) >> 5;
        out[i] = (rb & 0xf81f) | (g & 0x07e0);
    }
}
