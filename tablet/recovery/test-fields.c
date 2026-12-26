// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <string.h>
#include "fields.h"
#define CHECK(s, n) assert(field_status(s, sizeof(s)) == (n))
#define S "androidboot.vbmeta.size=42 "
#define H "androidboot.vbmeta.hash_alg=sha256 "
#define D "androidboot.vbmeta.digest=x "
int main(void)
{
    assert(field_status(NULL, -1) == 1);
    CHECK("", 1);
    CHECK("a\0b", 2);
    CHECK(S S, 3);
    CHECK("x" S, 4);
    CHECK(S, 5);
    CHECK(H, 6);
    CHECK(S H, 7);
    CHECK(D, 8);
    CHECK(D S, 9);
    CHECK(D H, 10);
    CHECK(H "\t" D S, 11);
}
