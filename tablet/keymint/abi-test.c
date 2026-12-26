// SPDX-License-Identifier: Apache-2.0
// VM-only unit fixture. No driver, firmware, SCM, response data or Binder service.
// Exercise CWJ1 serialization and the error path with anonymous memory.
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <linux/tee.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
#include <stdint.h>
#include "../qsee/transport/session.h"
#define session test_session
#define finish test_finish
#define endpoint test_endpoint
static int count;
static int endpoint(int privileged) {
    (void)privileged;
    return open("/dev/null", O_RDWR);
}
static int session(int fd, uint32_t *id) {
    (void)fd;
    *id = 1;
    return ++count == 1 || count == 4 ? -ENOENT : 0;
}
static int finish(int fd, uint32_t id) {
    (void)fd;
    return id == 1 ? 0 : -1;
}
static int allocate(int fd, unsigned long op, struct tee_ioctl_shm_alloc_data *data) {
    return op == TEE_IOC_SHM_ALLOC && data->size ? dup(fd) : -1;
}
static void *map_test(size_t len) {
    return mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
}
#define ioctl allocate
#define mmap(addr, len, prot, flags, fd, offset) map_test(len)
#include "probe-api.c"
