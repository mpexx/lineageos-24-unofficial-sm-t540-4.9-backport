// SPDX-License-Identifier: Apache-2.0
#include "session.h"

int main(void) {
    int control = endpoint(1), client = endpoint(0);
    uint32_t loader = 0, first = 0, second = 0;
    const char *status = "endpoints";
    int ret;
    if (control < 0 || client < 0) goto out;
    status = "precheck";
    if (session(client, &first) != -ENOENT) goto out;
    ret = session(control, &loader);
    if (ret) {
        status = ret == -ENODEV ? "offline" : "loadfail";
        fprintf(stderr, "TEE loader returned %d\n", ret);
        goto out;
    }
    status = "client";
    if (session(client, &first)) goto out;
    status = "release";
    if (finish(control, loader)) goto out;
    status = "retain";
    if (session(client, &second) || first == second) goto out;
    status = "closing";
    if (finish(client, first) || finish(client, second)) goto out;
    status = session(client, &first) == -ENOENT ? "sessions" : "residual";
out:
    if (control >= 0) close(control);
    if (client >= 0) close(client);
    puts(status);
    return strcmp(status, "sessions") != 0;
}
