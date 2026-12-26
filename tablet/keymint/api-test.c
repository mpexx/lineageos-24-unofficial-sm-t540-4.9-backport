// SPDX-License-Identifier: Apache-2.0
// Host unit fixture for buffer transfer and error propagation. No firmware.
#include "../qsee/transport/session.h"
#include <assert.h>
#include <stdarg.h>
#define endpoint(...) fixture_endpoint(__VA_ARGS__)
#define session(...) fixture_session(__VA_ARGS__)
#define finish(...) fixture_finish(__VA_ARGS__)
static int endpoint(int privileged) {
    (void)privileged;
    return open("/dev/null", O_RDWR);
}
static int session(int fd, uint32_t *id) {
    (void)fd;
    *id = 17;
    return 0;
}
static int finish(int fd, uint32_t id) {
    (void)fd;
    return id == 17 ? 0 : -1;
}
static int fail_invoke;
static void *mapped;
static int fixture_ioctl(int fd, unsigned long op, void *data) {
    if (op == TEE_IOC_SHM_ALLOC) {
        struct tee_ioctl_shm_alloc_data *a = data;
        a->id = 4;
        return dup(fd);
    }
    assert(op == TEE_IOC_INVOKE);
    struct tee_ioctl_buf_data *buf = data;
    struct tee_ioctl_invoke_arg *a = (void *)(uintptr_t)buf->buf_ptr;
    assert(a->func == 0 && a->session == 17 && a->num_params == 2);
    assert(a->params[0].a == 0 && a->params[0].b == 0x19080 && a->params[0].c == 4);
    assert(a->params[1].a == 0x19080 && a->params[1].b == 0x19080 && a->params[1].c == 4);
    for (size_t i = 0; i < 0x19080; ++i) assert(((unsigned char *)mapped)[i] == 0x3c);
    if (fail_invoke) { errno = EBUSY; return -1; }
    memset((unsigned char *)mapped + 0x19080, 0xa5, 0x19080);
    return 0;
}
static void *fixture_mmap(size_t length) {
    mapped = mmap(NULL, length, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
    return mapped;
}
#define ioctl fixture_ioctl
#define mmap(addr, len, prot, flags, fd, offset) fixture_mmap(len)
#include "qsee-api.c"

int main(void) {
    struct QSEECom_handle *h = NULL;
    assert(QSEECom_start_app(&h, "/bad", "skeymast", 2*HALF) == -1 && errno == EINVAL);
    assert(QSEECom_start_app(&h, "/vendor/firmware_mnt/image/", "skeymast", 2*HALF) == 0);
    unsigned char *req = aligned_alloc(64, HALF), *rsp = aligned_alloc(64, HALF);
    assert(req && rsp);
    memset(req, 0x3c, HALF);
    memset(rsp, 0x77, HALF);
    assert(QSEECom_send_cmd(h, req, HALF-1, rsp, HALF) == -1 && errno == EINVAL);
    assert(QSEECom_send_cmd(h, req, HALF, req, HALF) == -1 && errno == EINVAL);
    assert(QSEECom_send_cmd(h, req, HALF, rsp, HALF) == 0);
    for (size_t i = 0; i < HALF; ++i) assert(rsp[i] == 0xa5);
    fail_invoke = 1;
    assert(QSEECom_send_cmd(h, req, HALF, rsp, HALF) == -1 && errno == EBUSY);
    for (size_t i = 0; i < HALF; ++i) assert(rsp[i] == 0);
    assert(QSEECom_set_bandwidth(h, true) == -1 && errno == EOPNOTSUPP);
    assert(QSEECom_shutdown_app(&h) == 0 && h == NULL);
    assert(QSEECom_shutdown_app(&h) == -1 && errno == EINVAL);
    free(req);
    free(rsp);
    puts("CWJ1 QSEEComAPI UNIT PASS. No firmware or cryptographic operation.");
}
