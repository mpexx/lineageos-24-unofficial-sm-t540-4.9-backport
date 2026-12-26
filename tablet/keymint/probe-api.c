// SPDX-License-Identifier: Apache-2.0
// Diagnostic subset of QSEEComAPI for a single CWJ1 factory attempt.
// The only driver in this ramdisk has no invoke or listener registration.
#include "../qsee/transport/session.h"
#include <stdbool.h>
#include <dlfcn.h>

struct QSEECom_handle { unsigned char *ion_sbuffer; };
static struct QSEECom_handle handle;
static int client = -1, mem = -1;
static uint32_t sid;
static size_t mapped;
static const char *result = "nostart";
static bool attempted, sent, valid, voted;
enum { HALF = 0x19080 };  // CWJ1 aligned buffer stride

static int reject(int error) {
    errno = error;
    return -1;
}

static void release(void) {
    if (handle.ion_sbuffer) {
        for (size_t i = 0; i < mapped; ++i) ((volatile unsigned char *)handle.ion_sbuffer)[i] = 0;
        munmap(handle.ion_sbuffer, mapped);
        handle.ion_sbuffer = NULL;
    }
    if (mem >= 0) close(mem);
    if (client >= 0) close(client);
    mem = client = -1;
}

// Do not let the stock factory retry loading the TA 200 times. The probe
// process is disposable and never starts a service or accepts client requests.
_Noreturn void t540_probe_failed(void) {
    release();
    puts(result);
    fflush(stdout);
    _exit(1);
}

int QSEECom_start_app(struct QSEECom_handle **out, const char *path,
                      const char *name, uint32_t size) {
    if (attempted) t540_probe_failed();
    attempted = true;
    result = "badabi";
    if (!out || *out || !path || strcmp(path, "/vendor/firmware_mnt/image/") ||
        !name || strcmp(name, "skeymast") || size != 2 * HALF) return reject(EINVAL);

    result = "endpoints";
    int control = endpoint(1);
    client = endpoint(0);
    uint32_t loader;
    int err = ENODEV;
    if (control < 0 || client < 0) goto fail;
    result = "precheck";
    if (session(client, &sid) != -ENOENT) goto fail;
    result = "allocation";
    struct tee_ioctl_shm_alloc_data shm = {.size = size};
    mem = ioctl(client, TEE_IOC_SHM_ALLOC, &shm);
    if (mem < 0 || shm.size < size || shm.size > size + 65535) goto fail;
    mapped = shm.size;
    void *ptr = mmap(NULL, mapped, PROT_READ | PROT_WRITE, MAP_SHARED, mem, 0);
    if (ptr == MAP_FAILED) goto fail;
    handle.ion_sbuffer = ptr;
    memset(ptr, 0, mapped);
    int rc = session(control, &loader);
    if (rc) {
        result = rc == -ENODEV ? "factoryoffline" : "loadfail";
        err = -rc;
        goto fail;
    }
    result = "client";
    if (session(client, &sid)) goto fail;
    result = "release";
    if (finish(control, loader)) goto fail;
    close(control);
    *out = &handle;
    result = "unclosed";
    return 0;
fail:
    if (control >= 0) close(control);
    release();
    return reject(err);
}

int QSEECom_set_bandwidth(struct QSEECom_handle *h, bool high) {
    if (h != &handle || client < 0) return reject(EINVAL);
    voted |= high;
    return reject(EOPNOTSUPP);
}

int QSEECom_send_cmd(struct QSEECom_handle *h, void *req, uint32_t n,
                     void *rsp, uint32_t m) {
    // Only check buffer geometry. Never read or log payloads, never invoke.
    void *lib = dlopen("libkeymaster_helper.so", RTLD_NOW | RTLD_NOLOAD);
    void *(*input)(void) = lib ? dlsym(lib, "shared_mem_get_in_mem") : NULL;
    void *(*output)(void) = lib ? dlsym(lib, "shared_mem_get_out_mem") : NULL;
    uintptr_t a = (uintptr_t)req, b = (uintptr_t)rsp;
    valid = !sent && voted && h == &handle && client >= 0 &&
            n == HALF && m == HALF && a && b && !(a % 64) && !(b % 64) &&
            (a > b ? a - b : b - a) >= HALF &&
            input && output && req == input() && rsp == output();
    if (lib) dlclose(lib);
    sent = true;
    return reject(EOPNOTSUPP);
}

int QSEECom_shutdown_app(struct QSEECom_handle **out) {
    if (!out || *out != &handle || client < 0) return reject(EINVAL);
    *out = NULL;
    int rc = finish(client, sid);
    result = "closing";
    if (!rc) {
        result = "residual";
        rc = session(client, &sid) == -ENOENT ? 0 : -1;
        if (!rc) result = !sent ? "nosend" : valid ? "factoryblocked" : "layout";
    }
    release();
    return rc ? reject(EIO) : 0;
}
