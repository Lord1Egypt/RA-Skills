/* CRC64/XZ (ECMA-182 reflected, poly 0xC96C5795D7870F42, init/xorout all-ones)
 * Used by Alibaba OSS x-oss-hash-crc64ecma. Slice-by-8 whole-file implementation.
 * Build: gcc -O2 -shared -static-libgcc -o crc64_fast.dll crc64_fast.c
 */
#include <stdint.h>
#include <stdio.h>
#include <wchar.h>

static uint64_t T[8][256];
static int initialized = 0;

static void init_tables(void) {
    const uint64_t poly = 0xC96C5795D7870F42ULL;
    for (int i = 0; i < 256; i++) {
        uint64_t c = (uint64_t)i;
        for (int b = 0; b < 8; b++) {
            if (c & 1) c = (c >> 1) ^ poly;
            else c >>= 1;
        }
        T[0][i] = c;
    }
    for (int k = 1; k < 8; k++) {
        for (int i = 0; i < 256; i++) {
            uint64_t p = T[k - 1][i];
            T[k][i] = T[0][p & 0xff] ^ (p >> 8);
        }
    }
    initialized = 1;
}

__declspec(dllexport) int crc64_ecma_file(const wchar_t *path, uint64_t *out) {
    if (!path || !out) return -1;
    if (!initialized) init_tables();
    FILE *f = _wfopen(path, L"rb");
    if (!f) return -2;
    unsigned char buf[262144];
    uint64_t crc = 0xFFFFFFFFFFFFFFFFULL;
    size_t n;
    while ((n = fread(buf, 1, sizeof(buf), f)) > 0) {
        size_t i = 0;
        while (i + 8 <= n) {
            uint64_t v = ((uint64_t)buf[i]) | ((uint64_t)buf[i + 1] << 8) |
                         ((uint64_t)buf[i + 2] << 16) | ((uint64_t)buf[i + 3] << 24) |
                         ((uint64_t)buf[i + 4] << 32) | ((uint64_t)buf[i + 5] << 40) |
                         ((uint64_t)buf[i + 6] << 48) | ((uint64_t)buf[i + 7] << 56);
            crc ^= v;
            crc = T[7][crc & 0xff] ^ T[6][(crc >> 8) & 0xff] ^
                  T[5][(crc >> 16) & 0xff] ^ T[4][(crc >> 24) & 0xff] ^
                  T[3][(crc >> 32) & 0xff] ^ T[2][(crc >> 40) & 0xff] ^
                  T[1][(crc >> 48) & 0xff] ^ T[0][crc >> 56];
            i += 8;
        }
        while (i < n) {
            crc = T[0][(crc ^ buf[i]) & 0xff] ^ (crc >> 8);
            i++;
        }
    }
    int err = ferror(f);
    fclose(f);
    if (err) return -3;
    *out = crc ^ 0xFFFFFFFFFFFFFFFFULL;
    return 0;
}
