// SPDX-License-Identifier: Apache-2.0
// Read-only host adapter for Android 17 libavb normal and dedicated recovery tests.
// No device access, key enrollment, persistent state or writes to images.
#include <errno.h>
#include <fcntl.h>
#include <libavb/libavb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static uint8_t trusted[1032];  // avbtool RSA4096 public key
static uint64_t minimum;
#include "../avb-args.h"

static bool recovery, chain;
enum { RECOVERY_LOCATION = 6 };  // CWJ1 chain descriptor, host model only

static int open_image(const char *name) {
    if (chain && !strcmp(name, "recovery"))
        return open("recovery.img", O_RDONLY | O_NOFOLLOW);
    if (recovery && !chain)
        return !strcmp(name, "recovery") ? open("recovery.img", O_RDONLY | O_NOFOLLOW) : -1;
    if (!strcmp(name, "boot"))
        return open("boot.img", O_RDONLY | O_NOFOLLOW);
    if (!strcmp(name, "vbmeta"))
        return open("vbmeta.img", O_RDONLY | O_NOFOLLOW);
    return -1;
}

static AvbIOResult read_image(AvbOps *ops, const char *name, int64_t offset,
                              size_t count, void *buf, size_t *got) {
    struct stat s;
    int fd = open_image(name);
    if (fd < 0) return AVB_IO_RESULT_ERROR_NO_SUCH_PARTITION;
    *got = 0;
    AvbIOResult result = AVB_IO_RESULT_ERROR_IO;
    if (!fstat(fd, &s) && S_ISREG(s.st_mode)) {
        if (offset < 0) offset += s.st_size;
        if (offset < 0 || offset > s.st_size) {
            result = AVB_IO_RESULT_ERROR_RANGE_OUTSIDE_PARTITION;
        } else {
            ssize_t n = pread(fd, buf, count, offset);
            if (n >= 0) {
                *got = (size_t)n;
                result = AVB_IO_RESULT_OK;
            }
        }
    }
    close(fd);
    return result;
}

static AvbIOResult size_of(AvbOps *ops, const char *name, uint64_t *size) {
    struct stat s;
    int fd = open_image(name);
    if (fd < 0) return AVB_IO_RESULT_ERROR_NO_SUCH_PARTITION;
    int rc = fstat(fd, &s);
    close(fd);
    if (rc || !S_ISREG(s.st_mode)) return AVB_IO_RESULT_ERROR_IO;
    *size = s.st_size;
    return AVB_IO_RESULT_OK;
}

static AvbIOResult trust(AvbOps *ops, const uint8_t *key, size_t len,
                         const uint8_t *meta, size_t meta_len, bool *ok) {
    *ok = len == sizeof(trusted) && !memcmp(key, trusted, len);
    return AVB_IO_RESULT_OK;
}

static AvbIOResult trust_recovery(AvbOps *ops, const char *part, const uint8_t *key,
                                  size_t len, const uint8_t *meta, size_t meta_len,
                                  bool *ok, uint32_t *location) {
    if (!recovery || strcmp(part, "recovery")) return AVB_IO_RESULT_ERROR_IO;
    *location = RECOVERY_LOCATION;
    return trust(ops, key, len, meta, meta_len, ok);
}

static AvbIOResult rollback(AvbOps *ops, size_t location, uint64_t *value) {
    if (chain ? (location != 0 && location != RECOVERY_LOCATION) :
                location != (recovery ? RECOVERY_LOCATION : 0)) return AVB_IO_RESULT_ERROR_IO;
    *value = minimum;
    return AVB_IO_RESULT_OK;
}

static AvbIOResult locked_model(AvbOps *ops, bool *unlocked) {
    *unlocked = false;  // test model only; never forwarded to the guest
    return AVB_IO_RESULT_OK;
}

static AvbIOResult guid(AvbOps *ops, const char *name, char *out, size_t n) {
    // The host never exports this synthetic identifier to Android.
    static const char id[] = "f55c5280-f68d-4c33-aab7-ea58ea1ea105";
    if (strcmp(name, recovery && !chain ? "recovery" : "vbmeta") || n < sizeof(id))
        return AVB_IO_RESULT_ERROR_IO;
    memcpy(out, id, sizeof(id));
    return AVB_IO_RESULT_OK;
}

int main(int argc, char **argv) {
    if (argc == 4 && (!strcmp(argv[3], "chain-boot") || !strcmp(argv[3], "chain-recovery"))) {
        chain = true;
        recovery = !strcmp(argv[3], "chain-recovery");
        argc--;
    } else if (argc == 4 && !strcmp(argv[3], "recovery")) {
        recovery = true;
        argc--;
    }
    if (argc != 3 || !*argv[2] || strspn(argv[2], "0123456789") != strlen(argv[2]))
        return 2;
    errno = 0;
    minimum = strtoull(argv[2], NULL, 10);
    if (errno) return 2;
    FILE *key = fopen(argv[1], "rb");
    if (!key || fread(trusted, 1, sizeof(trusted), key) != sizeof(trusted) ||
        fgetc(key) != EOF || ferror(key)) return 2;
    fclose(key);
    AvbOps ops = {
        .read_from_partition = read_image,
        .get_size_of_partition = size_of,
        .validate_vbmeta_public_key = trust,
        .validate_public_key_for_partition = trust_recovery,
        .read_rollback_index = rollback,
        .read_is_device_unlocked = locked_model,
        .get_unique_guid_for_partition = guid,
    };
    const char *requested[] = {recovery ? "recovery" : "boot", NULL};
    AvbSlotVerifyData *data = NULL;
    AvbSlotVerifyResult result = avb_slot_verify(
        &ops, requested, "", recovery && !chain ? AVB_SLOT_VERIFY_FLAGS_NO_VBMETA_PARTITION
                                      : AVB_SLOT_VERIFY_FLAGS_NONE,
        AVB_HASHTREE_ERROR_MODE_RESTART, &data);
    if (result != AVB_SLOT_VERIFY_RESULT_OK) {
        fprintf(stderr, "AVB result: %s\n", avb_slot_verify_result_to_string(result));
        return 1;
    }
    if (!data || data->num_vbmeta_images != (chain ? 2u : 1u) || data->num_loaded_partitions != 1 ||
        strcmp(data->vbmeta_images[0].partition_name, recovery && !chain ? "recovery" : "vbmeta") ||
        strcmp(data->loaded_partitions[0].partition_name, requested[0]) ||
        data->loaded_partitions[0].verify_result != AVB_SLOT_VERIFY_RESULT_OK) return 2;
    size_t total = data->vbmeta_images[0].vbmeta_size;
    if (chain) {
        if (strcmp(data->vbmeta_images[1].partition_name, "recovery") ||
            data->rollback_indexes[RECOVERY_LOCATION] != minimum ||
            data->rollback_indexes[0] != minimum) return 2;
        total += data->vbmeta_images[1].vbmeta_size;
    }
    uint8_t digest[32];
    avb_slot_verify_data_calculate_vbmeta_digest(data, AVB_DIGEST_TYPE_SHA256, digest);
    if (recovery || chain) {
        // Compare the actual Android libavb output with the r03 parser.
        // Never substitute host values for a missing bootloader handoff.
        char args[768] = "", expected[256];
        int n = snprintf(expected, sizeof(expected),
                         " androidboot.vbmeta.size=%zu androidboot.vbmeta.hash_alg=sha256"
                         " androidboot.vbmeta.digest=", total);
        if (n < 0 || (size_t)n + 2 * sizeof(digest) >= sizeof(expected)) return 2;
        for (size_t i = 0; i < sizeof(digest); i++)
            snprintf(expected + n + 2 * i, 3, "%02x", digest[i]);
        if (!data->cmdline || !append_avb(args, sizeof(args), data->cmdline,
                                          strlen(data->cmdline) + 1) || strcmp(args, expected)) {
            fprintf(stderr, "libavb handoff mismatch\n");
            avb_slot_verify_data_free(data);
            return 2;
        }
    }
    printf("%" PRIu64 " %zu ", data->rollback_indexes[recovery ? RECOVERY_LOCATION : 0],
           total);
    for (size_t i = 0; i < sizeof(digest); i++) printf("%02x", digest[i]);
    puts("");
    avb_slot_verify_data_free(data);
    return 0;
}
