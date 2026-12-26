// SPDX-License-Identifier: GPL-2.0-only
// Forward only the three libfs_avb inputs from ABL. Never copy identifiers,
// unrelated boot options or incomplete sets. The kernel command line is fixed.
#include <string.h>
static int append_avb(char *dst, size_t capacity, const char *src, int len)
{
    static const char keys[][32] = {
        "androidboot.vbmeta.size=", "androidboot.vbmeta.hash_alg=",
        "androidboot.vbmeta.digest="
    };
    const char *values[3] = {0};
    size_t sizes[3] = {0};
    if (!src || len < 2 || len > 16384 || src[len-1] || memchr(src, 0, len-1))
        return 0;
    for (int i = 0; i < len-1;) {
        if (src[i] == ' ' || src[i] == '\t') { i++; continue; }
        int start = i;
        while (i < len-1 && src[i] != ' ' && src[i] != '\t') i++;
        for (int k = 0; k < 3; k++) {
            size_t n = strlen(keys[k]);
            if ((size_t)(i-start) < n || memcmp(src+start, keys[k], n)) continue;
            if (values[k]) return 0;
            values[k] = src+start+n;
            sizes[k] = i-start-n;
        }
    }
    if (!sizes[0] || sizes[0] > 6 || sizes[1] != 6 ||
        !((sizes[2] == 64 && !memcmp(values[1], "sha256", 6)) ||
          (sizes[2] == 128 && !memcmp(values[1], "sha512", 6)))) return 0;
    unsigned bytes = 0;
    for (size_t j = 0; j < sizes[0]; j++) {
        char c = values[0][j];
        if (c < '0' || c > '9') return 0;
        bytes = bytes*10 + c-'0';
    }
    if (bytes < 256 || bytes > 131072) return 0;
    for (size_t j = 0; j < sizes[2]; j++) {
        char c = values[2][j];
        if (!(c >= '0' && c <= '9') && !(c >= 'a' && c <= 'f') &&
            !(c >= 'A' && c <= 'F')) return 0;
    }
    size_t used = strnlen(dst, capacity), need = used + 1;
    for (int k = 0; k < 3; k++) need += 1 + strlen(keys[k]) + sizes[k];
    if (need > capacity) return 0;
    for (int k = 0; k < 3; k++) {
        dst[used++] = ' ';
        size_t n = strlen(keys[k]);
        memcpy(dst+used, keys[k], n);
        used += n;
        memcpy(dst+used, values[k], sizes[k]);
        used += sizes[k];
    }
    dst[used] = 0;
    return 1;
}
