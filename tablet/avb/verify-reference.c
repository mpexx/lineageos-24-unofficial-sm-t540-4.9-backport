// SPDX-License-Identifier: Apache-2.0
// Check the signature of the exact 4 KiB Wi-Fi S5e reference VBMETA.
// The signed OTA authenticates the files. This is not a full S5e slot test.
#include <libavb/libavb.h>
#include <stdio.h>
#include <string.h>

static bool read_exact(const char *path, uint8_t *buf, size_t size) {
    FILE *f = fopen(path, "rb");
    if (!f) return false;
    bool ok = fread(buf, 1, size, f) == size && fgetc(f) == EOF && !ferror(f);
    fclose(f);
    return ok;
}

int main(int argc, char **argv) {
    uint8_t image[4096], reference[1032];
    if (argc != 3 || !read_exact(argv[1], image, sizeof(image)) ||
        !read_exact(argv[2], reference, sizeof(reference))) return 2;
    const uint8_t *actual = NULL;
    size_t len = 0;
    if (avb_vbmeta_image_verify(image, sizeof(image), &actual, &len) !=
        AVB_VBMETA_VERIFY_RESULT_OK) return 3;
    if (!actual || len != sizeof(reference) || memcmp(reference, actual, len)) return 4;
    puts("PASS S5e reference VBMETA signature and public key");
    return 0;
}
