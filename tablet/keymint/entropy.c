// SPDX-License-Identifier: Apache-2.0
// Exercise one standard CWJ1 Keymaster operation. No input over USB.
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/random.h>
#include "../qsee/transport/session.h"

extern int t540_transfer_result(void);
int main(void) {
    void *lib = dlopen("libkeymaster_helper.so", RTLD_NOW | RTLD_LOCAL);
    if (!lib) { fprintf(stderr, "%s\n", dlerror()); puts("linkfail"); return 1; }
    int (*start)(void) = dlsym(lib, "nwd_swd_open_connection");
    int (*stop)(void) = dlsym(lib, "nwd_swd_close_connection");
    int (*add)(const uint8_t *, uint32_t) = dlsym(lib, "nwd_add_rng_entropy");
    if (!start || !stop || !add) { puts("linkfail"); return 1; }
    int fd = endpoint(0);
    uint32_t id;
    if (fd < 0 || session(fd, &id) != -ENOENT) { puts("precheck"); return 1; }
    if (start()) {
        puts(t540_transfer_result() == -ENODEV ? "rngoffline" : "loadfail");
        return 1;
    }
    uint8_t buf[32];
    int ready = getrandom(buf, sizeof(buf), 0) == sizeof(buf);
    int rc = ready ? add(buf, sizeof(buf)) : -1;
    for (size_t i = 0; i < sizeof(buf); ++i) ((volatile uint8_t *)buf)[i] = 0;
    int xfer = t540_transfer_result();
    int closed = stop();
    int unloaded = session(fd, &id) == -ENOENT;
    close(fd);
    if (!unloaded) puts("residual");
    else if (!ready) puts("rngsource");
    else if (xfer) printf("rngtransport%d\n", -xfer);
    else if (rc) printf("rngresult%d\n", rc);
    else if (closed) puts("closing");
    else { puts("rngok"); return 0; }
    return 1;
}
