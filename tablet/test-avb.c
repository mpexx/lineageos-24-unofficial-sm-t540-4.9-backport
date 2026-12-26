// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include "avb-args.h"

#define META "androidboot.vbmeta.size=4096 androidboot.vbmeta.hash_alg=sha256 androidboot.vbmeta.digest="
#define HEX32 "abcdef1234567890abcdef1234567890"
#define VALID META HEX32 HEX32
#define BOOT "unused=token " VALID " extra=ignored"

int main(void)
{
    char out[512] = "fixed";
    assert(!append_avb(out, sizeof(out), NULL, 0));
    assert(!append_avb(out, sizeof(out), VALID, sizeof(VALID)-1));
    assert(!append_avb(out, sizeof(out), META HEX32, sizeof(META HEX32)));
    assert(!append_avb(out, 12, VALID, sizeof(VALID)));
    assert(!append_avb(out, sizeof(out), VALID " " VALID, sizeof(VALID " " VALID)));
    assert(!strcmp(out, "fixed"));
    assert(append_avb(out, sizeof(out), BOOT, sizeof(BOOT)));
    assert(!strcmp(out, "fixed " VALID));
}
